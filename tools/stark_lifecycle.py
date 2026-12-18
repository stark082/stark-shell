"""Opt-in Omarchy lifecycle. No daemon, package transactions or network fetches."""
from contextlib import contextmanager
import argparse
import fcntl
import json
import os
from pathlib import Path
import subprocess
import tempfile
import uuid

from stark_audit import compare, render
from stark_manager import Error, Transaction, digest, guard_destination, json_bytes, load_json, read
from stark_maintenance import adopt, reconcile, rollback, store_blob
from stark_publish import safe_tree


def hook_path(m):
    return m.config/'omarchy/hooks/post-update.d/stark-shell-post-update'


def hook(m, enable, dry):
    state = m.state()
    if not state or not state['components']:
        raise Error('Install or adopt plugins before enrolling the hook')
    path = hook_path(m)
    owned = state['resources'].get(str(path))
    actual = read(path)
    if owned and (actual is None or digest(actual) != owned['sha256']):
        raise Error(f'Hook ownership conflict: {path}')
    if not owned and actual is not None:
        raise Error(f'Existing unowned hook: {path}')
    desired = read(m.repo/'packaging/stark-shell-post-update') if enable else None
    if desired == actual:
        print('Hook already in requested state')
        return
    print(('Enroll' if enable else 'Remove') + ' ' + str(path))
    if dry:
        return
    events = m.state_dir/'events'
    guard_destination(events)
    events.mkdir(exist_ok=True, mode=0o700)
    txn = Transaction(m.state_dir, 'hook')
    try:
        txn.write(path, desired, 0o700)
        if enable:
            state['resources'][str(path)] = {'sha256': digest(desired)}
        else:
            state['resources'].pop(str(path))
        txn.write(m.state_path, json_bytes(state))
        txn.finish()
    except BaseException:
        txn.rollback()
        raise


def checkpoint(m, state, txn):
    paths = [m.state_path, m.shell, *(Path(p) for p in state['resources'])]
    if state.get('hypr_block'):
        paths.append(Path(state['hypr_block']['path']))
    for c in state['components'].values():
        root = m.plugins/c['id']
        for rel in safe_tree(root) or {}:
            paths.append(root/rel)
    result = {}
    for path in paths:
        data = read(path)
        result[str(path)] = None if data is None else {'sha256': store_blob(m, data),
                                                       'mode': path.stat().st_mode & 0o777}
    for name, meta in result.items():
        data = read(Path(name))
        if (digest(data) if data is not None else None) != (meta['sha256'] if meta else None):
            raise Error(f'File changed while checkpointing: {name}. Retry before running Omarchy.')
    txn.write(txn.directory/'checkpoint.json', json_bytes(result))


@contextmanager
def system_guard():
    # Share Omarchy's lock inode. Its updater requires an exclusive flock.
    path = Path(os.environ.get('XDG_RUNTIME_DIR', '/tmp'))/'omarchy-update.lock'
    guard_destination(path)
    with path.open('a') as stream:
        try:
            fcntl.flock(stream, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise Error('An official Omarchy update is still running.') from exc
        yield


def event_dirs(m):
    root = m.state_dir/'events'
    guard_destination(root)
    return sorted(p for p in root.glob('*') if p.is_dir() and not p.is_symlink())


def integrated(m, names, dry):
    state = m.state()
    owned = state.get('resources', {}).get(str(hook_path(m)), {})
    data = read(hook_path(m))
    if not data or owned.get('sha256') != digest(data):
        raise Error('Enroll the unmodified post-update hook before using --with-omarchy')
    if dry:
        print('Would checkpoint enrolled files, run omarchy update, then check the matching hook and exit status.')
        return
    token = uuid.uuid4().hex
    receipt = m.state_dir/'system-run.json'
    txn = Transaction(m.state_dir,'pre-omarchy')
    try:
        with system_guard():
            checkpoint(m, state, txn)
        txn.write(receipt, json_bytes({'run': token, 'status': 'unconfirmed', 'backup': txn.directory.name}))
        txn.finish()
    except BaseException:
        txn.rollback()
        raise
    # An exclusive Stark lock spans the invocation. The tiny hook never takes it.
    result = subprocess.run(['omarchy','update'], env={**os.environ, 'STARK_OMARCHY_RUN': token})
    if result.returncode or (m.state_dir/'events'/token) not in event_dirs(m):
        raise Error('Official completion unconfirmed. Check Omarchy output; Stark plugins were not updated.')
    with system_guard():
        ack(m, 'official-exit-and-hook')
        reconcile(m, names, False)


def ack(m, reason):
    from stark_manager import atomic
    # Clear only markers observed before the acknowledgement.
    for event in event_dirs(m):
        event.rmdir()
    receipt = m.state_dir/'system-run.json'
    prior = load_json(receipt, {})
    atomic(receipt, json_bytes({**prior, 'status': reason}))


def pending(m):
    return event_dirs(m) or load_json(m.state_dir/'system-run.json', {}).get('status') == 'unconfirmed'


def cli(m, argv):
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group()
    for flag in ('adoption-report','status','enroll-hook','remove-hook','with-omarchy','confirm-system','reconcile'):
        group.add_argument('--'+flag, action='store_true')
    group.add_argument('--adopt', metavar='REVIEW_TOKEN')
    group.add_argument('--rollback', metavar='COMPONENT')
    p.add_argument('--components', help='Comma-separated enrolled component names')
    p.add_argument('--dry-run', action='store_true')
    p.add_argument('--no-reload', action='store_true', help='Keep the existing shell process; reconciliation only rescans plugins')
    p.add_argument('--json', action='store_true', help='Machine-readable adoption report')
    a = p.parse_args(argv)
    state = m.state()
    if a.components:
        names = m.select(a.components.split(','))
    elif a.adopt or a.adoption_report:
        names = m.select([name for name, spec in m.lock['components'].items()
                          if not spec.get('opt_in') or (m.plugins/spec['id']).is_dir()])
    else:
        names = m.select(list(state.get('components', {})))
    if a.adoption_report:
        with tempfile.TemporaryDirectory() as tmp:
            report = compare(m, names, Path(tmp))
            print(json.dumps(report, indent=2) if a.json else render(report))
        return
    if a.status:
        print(json.dumps({'enrolled': {n: {k: c[k] for k in ('id','version','package_version','upstream','generation') if k in c}
                                        for n,c in state.get('components',{}).items()},
                          'last_check': load_json(m.state_dir/'last-check.json', {}),
                          'hook_owned': str(hook_path(m)) in state.get('resources', {}),
                          'pending': bool(pending(m)), 'system_run': load_json(m.state_dir/'system-run.json', {})}, indent=2))
        return
    if not state and not a.adopt:
        raise Error('No Stark-managed installation. Run the adoption report or install first.')
    if os.geteuid() == 0:
        raise Error('Run Stark as your desktop user')
    def operate():
        m.ensure_no_pending()
        if a.enroll_hook or a.remove_hook:
            return hook(m, a.enroll_hook, a.dry_run)
        if a.adopt:
            m.environment()
            return adopt(m, names, a.adopt, a.dry_run)
        if a.with_omarchy:
            return integrated(m, names, a.dry_run)
        if pending(m) and not a.confirm_system and not a.dry_run:
            raise Error('System update unconfirmed. Verify Omarchy completed, then use --confirm-system, or rerun --with-omarchy.')
        if a.confirm_system and not a.dry_run:
            ack(m, 'operator-confirmed')
        if a.rollback:
            if a.rollback not in m.lock['components']:
                raise Error('Unknown component')
            return rollback(m, a.rollback, a.dry_run)
        return reconcile(m, names, a.dry_run)
    if a.dry_run:
        return operate()
    guard_destination(m.state_dir/'.lock')
    m.state_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (m.state_dir/'.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise Error('Another Stark operation is running') from exc
        if a.with_omarchy:
            return operate()
        with system_guard():
            return operate()
