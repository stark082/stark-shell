"""Stark-owned plugin receipts, generations and presentation-preserving maintenance."""
import copy
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from stark_audit import compare
from stark_compat import check_inputs, component_files, content_id, merge_file, transition
from stark_manager import Error, Transaction, atomic, digest, json_bytes, load_json, read, run, safe_relative
from stark_publish import publish, safe_tree
from stark_settings import migrate


def store_blob(manager, data):
    if data is None:
        return None
    key = digest(data)
    path = manager.state_dir / 'objects' / key
    if not path.exists():
        atomic(path, data)
    elif read(path) != data:
        raise Error(f'Damaged backup object: {key}')
    return key


def blob(manager, key):
    if key is None:
        return None
    if not re.fullmatch(r'[a-f0-9]{64}', key):
        raise Error('Invalid backup digest')
    data = read(manager.state_dir / 'objects' / key)
    if data is None or digest(data) != key:
        raise Error(f'Missing or damaged baseline {key}. Reconcile the previous release first.')
    return data


def base_state(manager):
    return {'schema': 1, 'components': {}, 'resources': {}, 'shell_changes': [], 'hypr_block': None,
            'shell_existed': manager.shell.exists(), 'shell_mode': 0o600, 'options': {}, 'release': manager.lock['release']}


def adopt(manager, names, token, dry):
    catalog = load_json(manager.repo / 'packaging/compatibility.json')
    state = manager.state() or base_state(manager)
    cache = {}
    with tempfile.TemporaryDirectory() as tmp:
        report = compare(manager, names, Path(tmp))
        if token != report['token']:
            raise Error('Report has changed. Generate a fresh adoption report and review the token.')
        records = {}
        for name, info in report['plugins'].items():
            policy = check_inputs(manager, name, catalog, cache)
            prior = state['components'].get(name)
            if prior:
                if prior['id'] != info['id']:
                    raise Error(f'Enrolled plugin identity changed: {name}')
                # An enrolled host may be a dependency of a newly requested panel.
                # Keep its original receipt and restoration baseline.
                continue
            live = manager.plugins / info['id']
            before = safe_tree(live)
            if not before or before != info['live_inventory'] or '.git' in [p.name for p in live.iterdir()]:
                raise Error(f'Cannot adopt missing, Git-managed or changing plugin: {name}')
            m = load_json(live/'manifest.json')
            packaged = load_json(Path(tmp)/info['id']/'manifest.json')
            if any(m.get(k) != packaged.get(k) for k in ('id','kinds','entryPoints')) or (
                    m.get('omarchy', {}).get('clonedFrom') != packaged.get('omarchy', {}).get('clonedFrom')):
                raise Error(f'Live plugin entry points or host identity differ. Review {name} before adoption.')
            run(['omarchy', 'plugin', 'validate', live])
            upstream = component_files(manager.lock['components'][name])
            original = {p: before[p] for p in upstream if p in before}
            records[name] = {'id': info['id'], 'version': m['version'], 'base': upstream,
                             'files': {p: v['sha256'] for p,v in original.items()},
                             'original': original, 'adoption_token': token, 'contract': policy['contract'],
                             'host_inputs': content_id({**catalog.get('shared', {}), **policy['inputs']})}
            if not dry:
                for p, expected in upstream.items():
                    if store_blob(manager, read(Path(tmp)/info['id']/p)) != expected:
                        raise Error('Staged baseline changed')
                for p, record in original.items():
                    if store_blob(manager, read(live/p)) != record['sha256']:
                        raise Error(f'Live file changed: {p}')
        if not dry and records:
            # Adoption takes ownership only. No hooks, layout, activation or plugin writes.
            from stark_audit import preferences
            final_settings = load_json(manager.shell, {})
            for name in names:
                info = report['plugins'][name]
                if preferences(final_settings, info['id']) != info['live_settings']:
                    raise Error(f'Plugin settings changed during adoption: {name}')
                if safe_tree(manager.plugins / info['id']) != info['live_inventory']:
                    raise Error(f'Live files changed during adoption: {name}')
            txn = Transaction(manager.state_dir, 'adopt')
            try:
                state['components'].update(records)
                txn.write(manager.state_path, json_bytes(state))
                txn.finish()
            except BaseException:
                txn.rollback()
                raise
        print('Adoption preview:' if dry else 'Adoption receipt:', ', '.join(records) or 'already recorded')


def safe_join(root, relative):
    return root / safe_relative(relative)


def prepare(manager, name, state, root, catalog, cache, dry):
    component = manager.lock['components'][name]
    policy = check_inputs(manager, name, catalog, cache)
    old = state['components'][name]
    if old.get('contract', 1) != policy['contract']:
        raise Error('Host contract changed. Coordinated ABI migrations require a reviewed migration.')
    base = old.get('base', old['files'])
    new = component_files(component)
    review = transition(policy, content_id(base), content_id(new))
    for dependency in component['dependencies']:
        required = policy.get('requires', {}).get(dependency)
        if required is None or state['components'][dependency].get('contract', 1) != required:
            raise Error(f'Incompatible dependency contract: {dependency}')
    live = manager.plugins / component['id']
    before = safe_tree(live)
    if before is None:
        raise Error(f'Enrolled plugin directory missing: {live}')
    packaged = manager.materialize([name], root)[name]
    dest = root / 'candidate'
    shutil.copytree(live, dest)
    record = copy.deepcopy(old)
    record.update(base=new, files={}, contract=policy['contract'],
                  host_inputs=content_id({**catalog.get('shared', {}), **policy['inputs']}))
    for p in sorted(base.keys() | new.keys()):
        target = safe_join(dest, p)
        local = read(target)
        candidate = read(safe_join(packaged, p))
        local_hash = digest(local) if local is not None else None
        if p not in base and local is not None:
            raise Error(f'New packaged path collides with an unowned local file: {p}')
        if base.get(p) == new.get(p):
            merged = local
        else:
            if (p.endswith(('.qml','.js')) and local_hash not in (base.get(p), new.get(p)) and
                    local_hash not in review.get('local_design_inputs', {}).get(p, [])):
                raise Error(f'Locally customized UI code needs design review before merging: {p}')
            prior = local if local_hash == base.get(p) else blob(manager, base.get(p))
            merged = merge_file(p, prior, local, candidate)
        if local_hash != old['files'].get(p):
            print(f'{name}: preserving local edit to {p}')
            record.setdefault('retained', {})[p] = True
        if candidate is not None and not dry:
            store_blob(manager, candidate)
        if merged is None:
            target.unlink(missing_ok=True)
        else:
            if merged != local:
                mode = target.stat().st_mode & 0o777 if target.exists() else (packaged/p).stat().st_mode & 0o777
                atomic(target, merged, mode)
            if p in new:
                record['files'][p] = digest(merged)
    if load_json(dest/'manifest.json')['id'] != component['id']:
        raise Error(f'Merged manifest changed the plugin ID: {name}')
    run(['omarchy', 'plugin', 'validate', dest])
    record['version'] = load_json(dest/'manifest.json')['version']
    record['upstream'] = component.get('upstream', {}).get('release', '')
    record['package_version'] = load_json(packaged/'manifest.json')['version']
    return dest, before, record, review.get('settings', [])


def save_generation(manager, txn, name, previous, before, applied):
    # The restore material is immutable. A generation references this one plugin.
    record = copy.deepcopy(previous)
    files = {}
    live = manager.plugins/record['id']
    for p in record['files']:
        if p in before:
            key = store_blob(manager, read(safe_join(live, p)))
            if key != before[p]['sha256']:
                raise Error('Plugin changed while taking its generation')
            files[p] = before[p]
    path = manager.state_dir/'generations'/txn.directory.name/(name + '.json')
    inverse = [{'key': c['key'], 'from': c['to'], 'to': c['from']} for c in reversed(applied)]
    txn.write(path, json_bytes({'record': record, 'files': files, 'inverse_settings': inverse}))


def validate_running(manager, plugin_id, enabled):
    manager.discover([plugin_id])
    run(['omarchy-shell', 'shell', 'ping'])
    entries = json_plugins()
    if plugin_id not in entries or entries[plugin_id] != enabled:
        raise Error(f'Plugin registration or enabled state changed: {plugin_id}')


def json_plugins():
    import json
    return {p['id']: p.get('enabled') for p in json.loads(run(['omarchy','plugin','list','--json']).stdout)}


def commit(manager, name, state, record, before, dest, dry, operation='reconcile', changes=()):
    live = manager.plugins/record['id']
    changed = safe_tree(dest) != before
    raw = read(manager.shell) if changes else None
    config = load_json(manager.shell, {}) if changes else {}
    updated, applied = migrate(config, record['id'], changes)
    if applied and operation != 'rollback':
        record['setting_history'] = record.get('setting_history', []) + applied
    if record == state['components'][name] and not changed and not applied:
        print(name + ': current')
        return
    print(f'{name}: {operation}' + (' (preview)' if dry else ''))
    if dry:
        return
    enabled = None
    if changed or applied:
        entries = json_plugins()
        if record['id'] not in entries:
            raise Error('Plugin missing from running registry: ' + record['id'])
        enabled = entries[record['id']]
    txn = Transaction(manager.state_dir, operation)
    new_state = copy.deepcopy(state)
    try:
        if changed or applied:
            save_generation(manager, txn, name, state['components'][name], before, applied)
            if applied:
                txn.capture(manager.shell)
                if read(manager.shell) != raw:
                    raise Error('Settings changed during update. Retry after editing.')
                txn.write(manager.shell, json_bytes(updated), manager.shell.stat().st_mode & 0o777)
            if changed:
                publish(txn, live, dest, before)
            validate_running(manager, record['id'], enabled)
            record['generation'] = txn.directory.name
        elif safe_tree(live) != before:
            raise Error('Plugin changed during receipt migration')
        new_state['components'][name] = record
        new_state['release'] = manager.lock['release']
        txn.write(manager.state_path, json_bytes(new_state))
        txn.finish()
        state.update(new_state)
    except BaseException:
        conflicts = txn.rollback()
        if changed:
            run(['omarchy-shell', 'shell', 'rescanPlugins'], check=False)
        if conflicts:
            raise Error('Rollback conflict. Retained both generations: ' + ', '.join(conflicts))
        raise


def reconcile(manager, names, dry):
    environment = manager.environment()
    state = manager.state()
    if not state:
        raise Error('No Stark receipt. Install or explicitly adopt reviewed plugins first.')
    catalog = load_json(manager.repo/'packaging/compatibility.json')
    deferred = {}
    cache = {}
    for name in manager.select(names):
        try:
            if name not in state['components']:
                raise Error('Not enrolled. Use install or explicit adoption.')
            blocked = [n for n in manager.lock['components'][name]['dependencies'] if n in deferred]
            if blocked:
                raise Error('Dependency deferred: ' + ', '.join(blocked))
            with tempfile.TemporaryDirectory() as tmp:
                dest, before, record, settings = prepare(manager, name, state, Path(tmp), catalog, cache, dry)
                record['host_versions'] = environment['versions']
                commit(manager, name, state, record, before, dest, dry, changes=settings)
        except (Error, OSError, ValueError, subprocess.SubprocessError) as error:
            manager.ensure_no_pending()
            deferred[name] = str(error)
            print(f'{name}: deferred: {error}')
    if not dry:
        result = {'checked': manager.select(names), 'deferred': deferred}
        last = manager.state_dir/'last-check.json'
        if load_json(last, {}) != result:
            atomic(last, json_bytes(result))
    if deferred:
        raise Error('Deferred plugins: ' + ', '.join(deferred))


def rollback(manager, name, dry):
    manager.environment()
    state = manager.state()
    record = state.get('components', {}).get(name)
    if not record or not record.get('generation'):
        raise Error(f'No prior deployed generation for {name}')
    data = load_json(manager.state_dir/'generations'/safe_relative(record['generation'])/(name+'.json'))
    previous = data['record']
    catalog = load_json(manager.repo/'packaging/compatibility.json')
    for dependency in manager.select([name]):
        check_inputs(manager, dependency, catalog, {})
    if previous.get('contract', 1) != record.get('contract', 1):
        raise Error('Rollback would cross a host contract change')
    policy = catalog['components'][name]
    host = content_id({**catalog.get('shared', {}), **policy['inputs']})
    earlier = content_id(previous.get('base', previous['files']))
    current = content_id(record.get('base', record['files']))
    if previous.get('host_inputs') != host and earlier != current:
        approved = any(r.get('from') == earlier and r.get('to') == current and r.get('rollback_verified') is True
                       for r in policy.get('transitions', []))
        if not approved:
            raise Error('Previous generation has no rollback validation for this host')
    live = manager.plugins/record['id']
    before = safe_tree(live)
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp)/record['id']
        shutil.copytree(live, dest)
        for p in record['files'].keys() | data['files'].keys():
            current = before.get(p, {}).get('sha256')
            if current != record['files'].get(p):
                raise Error('Rollback retained later edit or local file: ' + p)
            target = safe_join(dest, p)
            if p in data['files']:
                meta = data['files'][p]
                atomic(target, blob(manager, meta['sha256']), meta['mode'])
            else:
                target.unlink(missing_ok=True)
        run(['omarchy','plugin','validate',dest])
        inverse = data.get('inverse_settings', [])
        commit(manager, name, state, previous, before, dest, dry, operation='rollback', changes=inverse)


def restore_plugin(manager, txn, record):
    """Restore or remove only receipt-owned paths in a complete staged tree."""
    live = manager.plugins/record['id']
    before = safe_tree(live)
    if before is None:
        raise Error(f'Managed plugin disappeared: {live}')
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp)/record['id']
        shutil.copytree(live, dest)
        for relative in record['files'].keys() | record.get('original', {}).keys():
            if relative in record.get('retained', {}):
                continue
            if before.get(relative, {}).get('sha256') != record['files'].get(relative):
                raise Error(f'Local file changed during uninstall: {live/relative}')
            path = safe_join(dest, relative)
            original = record.get('original', {}).get(relative)
            if original:
                atomic(path, blob(manager, original['sha256']), original['mode'])
            else:
                path.unlink(missing_ok=True)
        if safe_tree(dest) != before:
            publish(txn, live, dest, before)
