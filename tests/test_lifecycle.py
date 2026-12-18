"""Integration tests use a temporary HOME, mock shell IPC and the real Linux rename exchange."""
import fcntl
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import test_manager as fixtures
import stark_manager as core
import stark_audit as audit
import stark_compat as compat
import stark_lifecycle as lifecycle
import stark_maintenance as maintenance
import stark_publish as publication


class MaintenanceTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.ManagerTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.m = self.fixture.manager
        self.src = self.fixture.repo
        self.plan = self.fixture.plan
        self.state = self.m.state_dir
        self.config = self.fixture.config
        os.environ['XDG_RUNTIME_DIR'] = str(self.fixture.root)
        self.hook_file = self.src/'packaging/stark-shell-post-update'
        self.hook_file.write_bytes((fixtures.ROOT/'packaging/stark-shell-post-update').read_bytes())
        self.catalog = {'schema': 1, 'shared': {}, 'components': {
            n: {'inputs': {}, 'content': compat.content_id(compat.component_files(c)), 'contract': 1,
                'requires': {d:1 for d in c['dependencies']}, 'transitions': []}
            for n,c in self.plan['components'].items()}}
        self.save_catalog()

    def save_catalog(self):
        (self.src/'packaging/compatibility.json').write_bytes(core.json_bytes(self.catalog))

    def install(self, names='visualizer'):
        self.fixture.install(components=names)
        return self.m.plugins/'stark.visualizer'

    def update(self, *names, dry=False):
        maintenance.reconcile(self.m, list(names) or list(self.m.state()['components']), dry)

    def release(self, name='visualizer', approve=True, text='Item { property bool fixed: true }\n'):
        c = self.plan['components'][name]
        entry = self.catalog['components'][name]
        before = entry['content']
        p = self.src/c['files']['Main.qml']['overlay']
        p.write_text(text)
        c['files']['Main.qml']['sha256'] = core.digest(p.read_bytes())
        after = compat.content_id(compat.component_files(c))
        entry['content'] = after
        if approve:
            entry['transitions'].append({'from':before,'to':after,'classification':'functional',
                                        'same_host_contract':True,'design_verified':True,'review':'offline test'})
        self.fixture.save_plan()
        self.save_catalog()
        self.m = core.Manager(self.src)

    def test_owned_update_is_atomic_idempotent_and_reversible(self):
        folder = self.install()
        old = (folder/'Main.qml').read_bytes()
        (folder/'local.txt').write_text('user')
        original_config = self.config.read_bytes()
        self.release()
        self.update()
        deployed = (folder/'Main.qml').read_bytes()
        self.assertNotEqual(old, deployed)
        state = self.m.state_path.read_bytes()
        txns = list((self.state/'transactions').iterdir())
        self.update()
        self.assertEqual(state, self.m.state_path.read_bytes())
        self.assertEqual(txns, list((self.state/'transactions').iterdir()))
        maintenance.rollback(self.m, 'visualizer', False)
        self.assertEqual((folder/'Main.qml').read_bytes(), old)
        self.assertEqual((folder/'local.txt').read_text(), 'user')
        self.assertEqual(self.config.read_bytes(), original_config)

    def test_visual_or_unreviewed_output_deferred(self):
        folder = self.install()
        before = publication.safe_tree(folder)
        self.release(approve=False)
        with self.assertRaisesRegex(core.Error, 'Deferred'):
            self.update()
        self.assertEqual(before, publication.safe_tree(folder))

    def test_sibling_conflict_and_host_dependency(self):
        folder = self.install('island,launcher,calendar,visualizer')
        self.release('island', approve=False)
        self.release('visualizer')
        before = self.m.state()['components']['launcher']
        with self.assertRaisesRegex(core.Error,'island, launcher, calendar'):
            self.update('launcher','calendar','visualizer')
        self.assertEqual(self.m.state()['components']['launcher'], before)
        self.assertIn('fixed', (folder/'Main.qml').read_text())

    def test_added_upstream_file_defers_only_affected_component(self):
        self.install('visualizer,island')
        entry = self.catalog['components']['visualizer']
        entry['inputs']['shell/Ui'] = compat.tree_id(self.m.omarchy/'shell/Ui')
        self.save_catalog()
        (self.m.omarchy/'shell/Ui/Added.qml').write_text('Item {}')
        with self.assertRaisesRegex(core.Error, 'Deferred plugins: visualizer'):
            self.update()
        self.assertIn('contract', self.m.state()['components']['island'])

    def test_merged_settings_preserve_local_and_detect_array_conflict(self):
        self.assertEqual(json.loads(compat.merge_file('manifest.json', b'{"a":1}', b'{"a":1,"own":7}',
                                                         b'{"a":2}')), {'a':2,'own':7})
        with self.assertRaisesRegex(core.Error,'/x'):
            compat.merge_file('settings.json', b'{"x":[1]}', b'{"x":[2]}', b'{"x":[3]}')
        with self.assertRaisesRegex(core.Error,'deletion'):
            compat.merge_file('file',b'base',None,b'new')

    def test_text_merge_and_rollback_conflict(self):
        folder = self.install()
        common = 'first\n' + 'common\n'*10 + 'last\n'
        self.release(text=common)
        self.update()
        (folder/'Main.qml').write_text(common.replace('first', 'mine'))
        self.release(text=common.replace('last','upstream'))
        with self.assertRaisesRegex(core.Error,'Deferred'):
            self.update()
        current = core.digest((folder/'Main.qml').read_bytes())
        self.catalog['components']['visualizer']['transitions'][-1]['local_design_inputs'] = {'Main.qml':[current]}
        self.save_catalog()
        self.update()
        self.assertEqual((folder/'Main.qml').read_text(),common.replace('first','mine').replace('last','upstream'))
        (folder/'Main.qml').write_text('another edit\n')
        with self.assertRaisesRegex(core.Error,'later edit'):
            maintenance.rollback(self.m, 'visualizer', False)

    def test_failed_runtime_validation_restores_tree_and_receipt(self):
        folder = self.install()
        before = publication.safe_tree(folder)
        receipt = self.m.state_path.read_bytes()
        self.release()
        with patch.object(maintenance,'validate_running',side_effect=core.Error('bad registry')):
            with self.assertRaisesRegex(core.Error,'Deferred'):
                self.update()
        self.assertEqual(publication.safe_tree(folder),before)
        self.assertEqual(self.m.state_path.read_bytes(),receipt)
        self.m.ensure_no_pending()

    def test_crash_after_exchange_and_concurrent_edit_recovery(self):
        folder = self.install()
        stage = self.fixture.root/'prepared'
        import shutil
        shutil.copytree(folder, stage)
        (stage/'Main.qml').write_text('candidate')
        txn = core.Transaction(self.state,'killed')
        publication.publish(txn,folder,stage,publication.safe_tree(folder))
        with self.assertRaisesRegex(core.Error,'Unfinished'):
            self.m.ensure_no_pending()
        (folder/'Main.qml').write_text('late save')
        with self.assertRaisesRegex(core.Error,'retained'):
            self.m.recover(self.fixture.args())
        self.assertEqual((folder/'Main.qml').read_text(),'late save')
        (folder/'Main.qml').write_text('candidate')
        self.m.recover(self.fixture.args())
        self.assertNotEqual((folder/'Main.qml').read_text(),'candidate')

    def test_adopt_token_and_uninstall_restore_preexisting_files(self):
        self.m.plugins.mkdir(parents=True)
        folder = self.m.materialize(['visualizer'],self.m.plugins)['visualizer']
        live = folder/'Main.qml'
        live.write_text('Item { /* local before adoption */ }\n')
        (folder/'extra').write_text('mine')
        before = publication.safe_tree(folder)
        config = self.config.read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            report = audit.compare(self.m,['visualizer'],Path(tmp))
        with self.assertRaisesRegex(core.Error,'changed'):
            maintenance.adopt(self.m,['visualizer'],'old token',False)
        maintenance.adopt(self.m,['visualizer'],report['token'],True)
        self.assertFalse(self.state.exists())
        maintenance.adopt(self.m,['visualizer'],report['token'],False)
        self.assertEqual(publication.safe_tree(folder), before)
        maintenance.adopt(self.m,['visualizer'],report['token'],False)
        self.m.uninstall(self.fixture.args())
        self.assertEqual(before,publication.safe_tree(folder))
        self.assertEqual(config,self.config.read_bytes())

    def test_hook_is_idempotent_and_never_confirms(self):
        self.install()
        lifecycle.hook(self.m,True,True)
        self.assertFalse(lifecycle.hook_path(self.m).exists())
        lifecycle.hook(self.m,True,False)
        before = self.m.state_path.read_bytes()
        lifecycle.hook(self.m,True,False)
        self.assertEqual(before,self.m.state_path.read_bytes())
        for _ in range(2):
            subprocess.run(['bash',lifecycle.hook_path(self.m)],check=True)
        self.assertEqual([p.name for p in lifecycle.event_dirs(self.m)],['manual'])
        with self.assertRaisesRegex(core.Error,'unconfirmed'):
            lifecycle.cli(self.m,['--reconcile'])
        lifecycle.cli(self.m,['--confirm-system'])
        self.assertFalse(lifecycle.pending(self.m))
        lifecycle.hook(self.m,False,False)
        self.assertFalse(lifecycle.hook_path(self.m).exists())

    def test_integrated_requires_both_signals_and_keeps_checkpoint(self):
        folder = self.install()
        lifecycle.hook(self.m,True,False)
        command = self.fixture.bin/'omarchy'
        saved = command.read_text()
        command.rename(command.with_name('omarchy-mock'))
        for event, code in [(False,0),(True,1),(True,0)]:
            event_cmd = 'bash "$HOME/.config/omarchy/hooks/post-update.d/stark-shell-post-update"' if event else 'true'
            command.write_text(f'#!/bin/sh\nif [ "$1" = update ]; then {event_cmd}; exit {code}; fi\nexec omarchy-mock "$@"\n')
            command.chmod(0o755)
            if event and not code:
                lifecycle.cli(self.m,['--with-omarchy'])
            else:
                with self.assertRaisesRegex(core.Error,'unconfirmed'):
                    lifecycle.cli(self.m,['--with-omarchy'])
                self.assertTrue(lifecycle.pending(self.m))
        self.assertFalse(lifecycle.pending(self.m))
        self.assertEqual(len(list((self.state/'transactions').glob('*/checkpoint.json'))),3)
        self.assertTrue(folder.is_dir())
        command.write_text(saved)

    def test_concurrent_locks_and_hook_collision(self):
        self.install()
        with (self.state/'.lock').open('a') as fd:
            fcntl.flock(fd,fcntl.LOCK_EX)
            with self.assertRaisesRegex(core.Error,'Another'):
                lifecycle.cli(self.m,['--enroll-hook'])
        with (self.fixture.root/'omarchy-update.lock').open('a') as fd:
            fcntl.flock(fd,fcntl.LOCK_EX)
            with self.assertRaisesRegex(core.Error,'Omarchy update'):
                lifecycle.cli(self.m,['--enroll-hook'])
        path = lifecycle.hook_path(self.m)
        path.parent.mkdir(parents=True)
        path.write_text('personal')
        with self.assertRaisesRegex(core.Error,'unowned'):
            lifecycle.hook(self.m,True,False)
        self.assertEqual(path.read_text(),'personal')


    def test_settings_migration_preserves_layout_and_is_reversible(self):
        self.install()
        base = core.load_json(self.config)
        base['bar']['layout']['centerEnd'][0]['units'] = 'old'
        base['other'] = {'unrelated': True}
        self.config.write_bytes(core.json_bytes(base))
        self.release()
        self.catalog['components']['visualizer']['transitions'][0]['settings'] = [
            {'key':'units','from':'old','to':'native'}]
        self.save_catalog()
        self.update()
        expected = core.load_json(self.config)
        self.assertEqual(expected['bar']['layout']['centerEnd'][0]['units'], 'native')
        expected['bar']['layout']['centerEnd'][0]['units'] = 'old'
        self.assertEqual(base, expected)
        maintenance.rollback(self.m, 'visualizer', False)
        self.assertEqual(core.load_json(self.config), base)

    def test_overlapping_setting_prevents_code_publish(self):
        folder = self.install()
        config = core.load_json(self.config)
        config['bar']['layout']['centerEnd'][0]['units'] = 'mine'
        self.config.write_bytes(core.json_bytes(config))
        before = publication.safe_tree(folder)
        self.release()
        self.catalog['components']['visualizer']['transitions'][0]['settings'] = [
            {'key':'units','from':'old','to':'native'}]
        self.save_catalog()
        with self.assertRaisesRegex(core.Error,'Deferred'):
            self.update()
        self.assertEqual(publication.safe_tree(folder),before)
        self.assertEqual(core.load_json(self.config),config)

    def test_unowned_path_collision_and_changed_dependency_contract(self):
        folder = self.install('visualizer,island,launcher')
        (folder/'new.txt').write_text('private')
        source = self.src/'plugins/stark.visualizer/new.txt'
        source.write_text('incoming')
        self.plan['components']['visualizer']['files']['new.txt'] = {
            'overlay':'plugins/stark.visualizer/new.txt','sha256':core.digest(source.read_bytes())}
        self.release()
        self.catalog['components']['launcher']['requires']['island'] = 2
        self.save_catalog()
        with self.assertRaisesRegex(core.Error,'visualizer, launcher'):
            self.update('visualizer','launcher')
        self.assertEqual((folder/'new.txt').read_text(),'private')

    def test_refuse_partial_package_operation(self):
        with patch.object(core,'run',return_value=subprocess.CompletedProcess([],0,'libexample 1 -> 2','')):
            with self.assertRaisesRegex(core.Error,'Complete omarchy update'):
                core.check_package_state()

    def test_rollback_unknown_host_and_dry_run(self):
        folder = self.install()
        before = publication.safe_tree(folder)
        self.release()
        self.update(dry=True)
        self.assertEqual(before,publication.safe_tree(folder))
        self.update()
        self.catalog['shared']['shell/Ui'] = compat.tree_id(self.m.omarchy/'shell/Ui')
        self.save_catalog()
        snapshot = publication.safe_tree(folder)
        with self.assertRaisesRegex(core.Error,'no rollback validation'):
            maintenance.rollback(self.m,'visualizer',False)
        self.assertEqual(snapshot,publication.safe_tree(folder))

    def test_process_killed_after_exchange_can_recover(self):
        import shutil
        import signal
        folder = self.install()
        original = publication.safe_tree(folder)
        dest = self.fixture.root/'kill-stage'
        shutil.copytree(folder,dest)
        (dest/'Main.qml').write_text('complete new plugin')
        pid = os.fork()
        if pid == 0:
            try:
                journal = core.Transaction(self.state,'hard-kill')
                publication.publish(journal,folder,dest,original)
                os.kill(os.getpid(), signal.SIGKILL)
            finally:
                os._exit(3)
        _, status = os.waitpid(pid,0)
        self.assertTrue(os.WIFSIGNALED(status))
        self.assertEqual(os.WTERMSIG(status),signal.SIGKILL)
        self.assertEqual(publication.safe_tree(folder),publication.safe_tree(dest))
        self.m.recover(self.fixture.args())
        self.assertEqual(publication.safe_tree(folder),original)

    def test_incremental_adoption_keeps_existing_host_baseline(self):
        self.m.plugins.mkdir(parents=True)
        self.m.materialize(['island','launcher'], self.m.plugins)
        for names in (['island'], ['island','launcher']):
            with tempfile.TemporaryDirectory() as tmp:
                report = audit.compare(self.m,names,Path(tmp))
            maintenance.adopt(self.m,names,report['token'],False)
            if len(names) == 1:
                initial = self.m.state()['components']['island']
        self.assertEqual(self.m.state()['components']['island'], initial)
        self.assertEqual(set(self.m.state()['components']), {'island','launcher'})
