"""Reviewed plugin inputs, design-preserving release transitions and file merges."""
import json
from pathlib import Path
import subprocess
import tempfile

from stark_manager import Error, digest, json_bytes, load_json

ABSENT = object()


def merge_value(base, local, new, path=''):
    if local == base or local == new:
        return new
    if new == base:
        return local
    if all(isinstance(v, dict) for v in (base, local, new)):
        result = {}
        for key in sorted(base.keys() | local.keys() | new.keys()):
            merged = merge_value(base.get(key, ABSENT), local.get(key, ABSENT),
                                 new.get(key, ABSENT), path + '/' + key)
            if merged is not ABSENT:
                result[key] = merged
        return result
    raise Error('Overlapping settings edits at ' + (path or '/'))


def merge_file(name, base, local, new):
    if local == base or new == local:
        return new
    if new == base:
        return local
    if None in (base, local, new):
        raise Error(f'Conflicting addition/deletion: {name}')
    if name.endswith('.json'):
        try:
            return json_bytes(merge_value(*(json.loads(data) for data in (base, local, new))))
        except (ValueError, UnicodeError) as error:
            raise Error(f'Invalid JSON in {name}') from error
    if any(b'\0' in data for data in (base, local, new)):
        raise Error(f'Binary file changed on both sides: {name}')
    # --merge-file is local, emits the candidate on stdout, and cannot change inputs.
    with tempfile.TemporaryDirectory() as temp:
        paths = [Path(temp) / key for key in ('local', 'base', 'incoming')]
        for p, data in zip(paths, (local, base, new)):
            p.write_bytes(data)
        result = subprocess.run(['git', 'merge-file', '-p', '--', *paths], capture_output=True)
        if result.returncode:
            raise Error(f'Overlapping edits in {name}. Both versions retained.')
        return result.stdout


def content_id(files):
    return digest(json.dumps(files, sort_keys=True, separators=(',', ':')).encode())


def component_files(component):
    return {key: record['sha256'] for key, record in component['files'].items()}


def tree_id(directory):
    if directory.is_file():
        return digest(directory.read_bytes())
    if not directory.is_dir():
        return 'missing'
    hashes = {}
    for p in sorted(directory.rglob('*')):
        if p.is_symlink():
            hashes[str(p.relative_to(directory))] = 'link:' + str(p.readlink())
        elif p.is_file():
            hashes[str(p.relative_to(directory))] = digest(p.read_bytes())
    return content_id(hashes)


def check_inputs(manager, name, catalog, cache):
    entry = catalog['components'].get(name)
    if not entry:
        raise Error(f'No reviewed compatibility record for {name}')
    component = manager.lock['components'][name]
    if entry['content'] != content_id(component_files(component)):
        raise Error(f'Unreviewed Stark output for {name}')
    for directory, expected in {**catalog.get('shared', {}), **entry['inputs']}.items():
        if directory not in cache:
            cache[directory] = tree_id(manager.omarchy / directory)
        if cache[directory] != expected:
            raise Error(f'Upstream inventory changed: {directory} (expected {expected}, found {cache[directory]})')
    return entry


def transition(entry, old, new):
    if old == new:
        return {}
    for review in entry.get('transitions', []):
        if (review.get('from') == old and review.get('to') == new and
                review.get('classification') == 'functional' and review.get('design_verified') is True and
                review.get('same_host_contract') is True and review.get('review')):
            return review
    raise Error('Release transition lacks a reviewed functional, design-preserving change with the same host contract')


def audit_source(manager):
    catalog = load_json(manager.repo / 'packaging/compatibility.json')
    cache = {}
    problems = []
    for name in manager.lock['components']:
        try:
            check_inputs(manager, name, catalog, cache)
        except Error as error:
            problems.append(f'{name}: {error}')
    if problems:
        raise Error('\n'.join(problems))
