"""Compare upstream checkouts as data. Run Stark code only, never code from a candidate."""
import argparse
import json
from pathlib import Path

from stark_compat import audit_source
from stark_manager import Error, Manager, digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--omarchy', type=Path)
    parser.add_argument('--vyntaris', type=Path)
    parser.add_argument('--system-monitor', type=Path)
    args = parser.parse_args()
    m = Manager()
    if args.omarchy:
        m.omarchy = args.omarchy
    errors = []
    try:
        audit_source(m)
    except Error as exc:
        errors.append(str(exc))
    if args.vyntaris:
        provenance = json.loads((m.repo/'packaging/vyntaris-provenance.json').read_bytes())
        for path, record in provenance['files'].items():
            p = args.vyntaris/path
            if not p.is_file() or digest(p.read_bytes()) != record['sha256']:
                errors.append('Vyntaris design/media source requires review: ' + path)
    if args.system_monitor:
        info = json.loads((args.system_monitor/'manifest.json').read_bytes())
        expected = m.lock['components']['system-monitor']['upstream']['release']
        watch = json.loads((m.repo/'packaging/system-monitor-watch.json').read_bytes())
        observed = {str(p.relative_to(args.system_monitor)): digest(p.read_bytes())
                    for p in args.system_monitor.rglob('*') if p.is_file()
                    and p.suffix in {'.qml','.js','.sh','.json'}
                    and p.relative_to(args.system_monitor).parts[0] not in {'.git','.github','docs','tests'}}
        if observed != watch['files']:
            for key in sorted(observed.keys() | watch['files'].keys()):
                if observed.get(key) != watch['files'].get(key):
                    errors.append('System monitor functional or visual source requires review: ' + key)
        if info['version'] != expected:
            errors.append('System monitor upstream version changed: ' + info['version'])
    if errors:
        raise SystemExit('\n'.join(errors))
    print('All checked upstream inventories match the reviewed release.')


if __name__ == '__main__':
    main()

