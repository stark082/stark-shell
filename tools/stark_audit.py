"""Read-only adoption inventory. The report is private and never goes to Git."""
import difflib
import json
from pathlib import Path
import stat

from stark_manager import Error, digest, json_bytes, load_json, safe_relative


def inventory(root):
    # Never descend into symbolic links or read devices, sockets, or FIFOs.
    found = {}
    def visit(directory):
        for p in sorted(directory.iterdir()):
            mode = p.lstat().st_mode
            name = str(p.relative_to(root))
            if stat.S_ISLNK(mode):
                found[name] = {'link': str(p.readlink())}
            elif stat.S_ISDIR(mode):
                visit(p)
            elif stat.S_ISREG(mode):
                data = p.read_bytes()
                found[name] = {'sha256': digest(data), 'mode': stat.S_IMODE(mode), 'bytes': len(data)}
            else:
                found[name] = {'special': mode}
    if root.is_symlink():
        return {'.': {'link': str(root.readlink())}}
    if root.is_dir():
        visit(root)
    return found


def preferences(config, plugin_id):
    result = {}
    bar = config.get('bar', {})
    if bar.get('id') == plugin_id:
        result['bar'] = {k: v for k, v in bar.items() if k != 'layout'}
    for section, entries in bar.get('layout', {}).items():
        for index, entry in enumerate(entries):
            if (entry.get('id') if isinstance(entry, dict) else entry) == plugin_id:
                result[f'bar/layout/{section}/{index}'] = entry
    for key in ('plugins', 'disabledPlugins', 'cloneSourceRestores'):
        for index, entry in enumerate(config.get(key, [])):
            if (entry.get('id') if isinstance(entry, dict) else entry) == plugin_id:
                result[f'{key}/{index}'] = entry
    return result


def compare(manager, names, directory):
    live_config = load_json(manager.shell, {})
    defaults = load_json(manager.omarchy / 'config/omarchy/shell.json', {})
    if not isinstance(live_config, dict) or not isinstance(defaults, dict):
        raise Error('Live and native shell settings must be JSON objects for adoption')
    plugins = {}
    for name, stage in manager.materialize(names, directory).items():
        component = manager.lock['components'][name]
        plugin_id = component['id']
        live = manager.plugins / safe_relative(plugin_id)
        baseline, actual = inventory(stage), inventory(live)
        differences = {}
        for relative in sorted(baseline.keys() | actual.keys()):
            old, new = baseline.get(relative), actual.get(relative)
            if old == new:
                continue
            row = {'status': 'changed' if old and new else 'local-only' if new else 'package-only',
                   'package': old, 'live': new}
            if (old is None or 'sha256' in old) and (new is None or 'sha256' in new) and (
                    old is None or new is None or old['sha256'] != new['sha256']):
                try:
                    a = (stage / relative).read_text().splitlines(keepends=True) if old else []
                    b = (live / relative).read_text().splitlines(keepends=True) if new else []
                    row['diff'] = ''.join(difflib.unified_diff(a, b, 'packaged/' + relative if old else '/dev/null',
                                                                'live/' + relative if new else '/dev/null'))
                except UnicodeDecodeError:
                    pass
            differences[relative] = row
        manifest = load_json(stage / 'manifest.json')
        native = manifest.get('omarchy', {}).get('clonedFrom', plugin_id)
        plugins[name] = {'id': plugin_id, 'packaged_version': manifest['version'],
                         'live_inventory': actual, 'package_inventory': baseline, 'differences': differences,
                         'live_settings': preferences(live_config, plugin_id),
                         'native_default_settings': preferences(defaults, native)}
    # Bind approval to the selection, canonical content, live content AND preferences.
    token = digest(json_bytes(plugins))
    return {'format': 1, 'token': token, 'release': manager.lock['release'], 'plugins': plugins}


def render(report):
    lines = ['# Stark Shell adoption report', '', 'Private local comparison. Diff direction is packaged → live. '
             'Placement indices start at zero. Native defaults are comparison context, not migration targets.',
             '', 'Review token: ' + report['token'], '', 'Excluded from enrollment: stark.dock.', '']
    for info in report['plugins'].values():
        lines += ['## ' + info['id'], '', f"{len(info['live_inventory'])} live files. "
                  f"{len(info['differences'])} file differences.", '',
                  'Live settings and positions', '', '~~~~json', json.dumps(info['live_settings'], indent=2),
                  '~~~~', '', 'Native default settings and positions', '', '~~~~json',
                  json.dumps(info['native_default_settings'], indent=2), '~~~~', '']
        for relative, row in info['differences'].items():
            lines += [f"### {relative} ({row['status']})", '',
                      'Package: ' + json.dumps(row['package']), 'Live: ' + json.dumps(row['live']), '']
            if 'diff' in row:
                lines += ['~~~~diff', row['diff'].rstrip(), '~~~~', '']
    return '\n'.join(lines)


if __name__ == '__main__':
    import argparse
    import tempfile
    from stark_manager import Manager
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--components')
    args = parser.parse_args()
    manager = Manager()
    names = manager.select(args.components.split(',') if args.components else list(manager.lock['components']))
    with tempfile.TemporaryDirectory() as temp:
        result = compare(manager, names, Path(temp))
    print(json.dumps(result, indent=2) if args.json else render(result))
