"""Linux directory exchange and recoverable, whole-plugin publication."""
import ctypes
import os
from pathlib import Path
import shutil
import tempfile

from stark_manager import Error, guard_destination
from stark_audit import inventory


def exchange(a, b):
    libc = ctypes.CDLL(None, use_errno=True)
    rename = libc.renameat2
    rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    if rename(-100, os.fsencode(a), -100, os.fsencode(b), 2):
        code = ctypes.get_errno()
        raise OSError(code, 'Atomic directory exchange unavailable: ' + os.strerror(code))


def syncdir(path):
    fd = os.open(path, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def signature(path):
    return inventory(path) if path.exists() else None


def safe_tree(path):
    guard_destination(path)
    if path.exists() and not path.is_dir():
        raise Error(f'Expected a plugin directory: {path}')
    files = signature(path)
    if files is not None and any('sha256' not in f for f in files.values()):
        raise Error(f'Plugin contains symbolic links or special files: {path}')
    return files


def publish(txn, target, source, expected):
    """Keep the prior directory intact until commit or rollback, including local-only files."""
    guard_destination(target)
    parent = target.parent
    parent.mkdir(parents=True, exist_ok=True)
    # Siblings of plugins/ are outside Omarchy's plugin scanner.
    work = parent.parent / '.stark-shell-staging'
    guard_destination(work)
    work.mkdir(mode=0o700, exist_ok=True)
    slot = Path(tempfile.mkdtemp(dir=work))
    candidate = slot / 'tree'
    entry = {'target': str(target), 'slot': str(slot), 'before': expected, 'after': safe_tree(source)}
    txn.journal.setdefault('trees', []).append(entry)
    txn.flush()
    shutil.copytree(source, candidate)
    for p in candidate.rglob('*'):
        if p.is_file():
            with p.open('rb') as stream:
                os.fsync(stream.fileno())
    for p in sorted(candidate.rglob('*'), reverse=True):
        if p.is_dir():
            syncdir(p)
    syncdir(candidate)
    syncdir(slot)
    syncdir(work)
    if safe_tree(candidate) != entry['after'] or safe_tree(target) != expected:
        raise Error(f'Files changed while staging {target}')
    if expected is None:
        candidate.rename(target)
    else:
        exchange(candidate, target)
    syncdir(parent)
    syncdir(slot)
    # A last-instant editor save in the displaced directory is still recoverable.
    if signature(candidate) != expected:
        raise Error(f'Concurrent edit during exchange of {target}. Retain both trees.')


def undo_trees(txn):
    conflicts = []
    for entry in reversed(txn.journal.get('trees', [])):
        target = Path(entry['target'])
        saved = Path(entry['slot']) / 'tree'
        current, before = safe_tree(target), entry['before']
        if current == before:
            continue
        if current != entry['after'] or signature(saved) != before:
            conflicts.append(str(target))
            continue
        if before is None:
            target.rename(saved)
        else:
            exchange(target, saved)
        syncdir(target.parent)
        syncdir(saved.parent)
    return conflicts


def cleanup(txn):
    for entry in txn.journal.get('trees', []):
        slot = Path(entry['slot'])
        if slot.is_dir():
            if txn.journal['status'] == 'complete' and signature(slot/'tree') != entry['before']:
                print(f'Concurrent edit in displaced directory. Preserved {slot}')
                continue
            shutil.rmtree(slot)

