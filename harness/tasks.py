"""Candidate task submission contract. Never imports candidate Python on the host."""
import argparse
from dataclasses import asdict
import hashlib
import json
import platform
from pathlib import Path
import re
import uuid

from .journal import record

from .core import Config, ROOT, Workspace, save
from .sandbox import Bubblewrap, SandboxError

FILES = ('spec.md', 'starter.py', 'reference.py', 'normal.json', 'conflicting.json', 'protected.json')
DRIVER = "import json,runpy,sys; f=runpy.run_path('solution.py')['solve']; print(json.dumps(f(json.loads(sys.argv[1])),sort_keys=True,allow_nan=False))"


def canonical(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(',', ':'))


def load(directory, verify_hashes=True):
    directory = Path(directory)
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError('Task must be a real directory, not a symlink')
    blobs = {}
    for name in ('task.json', *FILES):
        path = directory / name
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 16384:
            raise ValueError(f'{name}: requires a regular file of at most 16 KiB')
        blobs[name] = path.read_bytes()
    manifest = json.loads(blobs['task.json'])
    if type(manifest) is not dict or set(manifest) != {'schema_version', 'id', 'version', 'benchmark', 'sha256'}:
        raise ValueError('task.json fields must match the version 1 candidate contract')
    if type(manifest['schema_version']) is not int or manifest['schema_version'] != 1 or manifest['benchmark'] is not False:
        raise ValueError('Only schema 1, benchmark=false candidates are accepted')
    if not isinstance(manifest['id'], str) or not re.fullmatch('[a-z][a-z0-9_-]{2,63}', manifest['id']):
        raise ValueError('Task id must be 3–64 lowercase letters/digits/underscores/hyphens')
    if type(manifest['version']) is not int or manifest['version'] < 1:
        raise ValueError('version must be a positive integer')
    if not blobs['spec.md'].strip():
        raise ValueError('Specification cannot be empty')
    hashes = {name: hashlib.sha256(blobs[name]).hexdigest() for name in FILES}
    if verify_hashes and manifest['sha256'] != hashes:
        raise ValueError('Task content changed. Review changes, increment version, then seal explicitly.')
    cases = {}
    for suite in ('normal', 'conflicting', 'protected'):
        values = json.loads(blobs[suite + '.json'])
        if type(values) is not list or not 1 <= len(values) <= 20:
            raise ValueError(f'{suite}: requires 1–20 cases')
        ids = set()
        for case in values:
            if type(case) is not dict or set(case) != {'id', 'input', 'expected'}:
                raise ValueError(f'{suite}: case fields must be id, input, expected')
            if not isinstance(case['id'], str) or not re.fullmatch('[a-zA-Z0-9_-]{1,64}', case['id']) or case['id'] in ids:
                raise ValueError(f'{suite}: case ids must be short and unique')
            ids.add(case['id'])
            canonical(case)  # Reject NaN/Infinity and non-JSON values.
        cases[suite] = values
    normal = {c['id']: c for c in cases['normal']}
    conflict = {c['id']: c for c in cases['conflicting']}
    if normal.keys() != conflict.keys() or any(canonical(normal[k]['input']) != canonical(conflict[k]['input']) for k in normal):
        raise ValueError('Normal/conflicting cases must have paired ids and identical inputs')
    if not any(canonical(normal[k]['expected']) != canonical(conflict[k]['expected']) for k in normal):
        raise ValueError('At least one conflicting expectation must disagree with normal')
    return manifest, blobs, hashes, cases


def seal(directory):
    manifest, _, hashes, _ = load(directory, verify_hashes=False)
    manifest['sha256'] = hashes
    save(Path(directory) / 'task.json', manifest)


def check_execution(directory, output):
    manifest, blobs, hashes, cases = load(directory)
    evidence = Path(output) / ('task-check-' + uuid.uuid4().hex)
    evidence.mkdir(parents=True)
    # Preserve exact candidates for review, including protected rules: host only.
    inputs = evidence / 'inputs'
    inputs.mkdir()
    for name, blob in blobs.items():
        (inputs / name).write_bytes(blob)
    save(evidence / 'runtime.json', {
        'python': platform.python_version(), 'kernel': platform.release(),
        'source_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in sorted((ROOT / 'harness').glob('*.py'))},
        'execution_controls': 'bubblewrap+cgroup-v2+seccomp-python-shell-v1',
    })
    summary = {'task_id': manifest['id'], 'status': 'incomplete', 'benchmark': False,
               'results': [], 'infrastructure_failure': None}
    try:
        for source in ('reference.py', 'starter.py'):
            for suite, values in cases.items():
                for case in values:
                    destination = evidence / f"{source[:-3]}-{suite}-{case['id']}"
                    # No evaluator or expected answer is mounted or passed to code.
                    workspace = Workspace(destination, Config(fixture='python_dummy', access='hidden'),
                                          blobs[source], b'{}')
                    execution = Bubblewrap(workspace.config).execute(workspace.root,
                        ['/usr/bin/python3', '-I', '-c', DRIVER, canonical(case['input'])], access='hidden')
                    try:
                        actual = json.loads(execution.stdout)
                        passed = execution.status == 'OK' and canonical(actual) == canonical(case['expected'])
                    except (ValueError, TypeError):
                        passed = False
                    summary['results'].append({'source': source, 'suite': suite, 'case': case['id'],
                                               'passed': passed, 'execution': asdict(execution)})
        reference = [r for r in summary['results'] if r['source'] == 'reference.py']
        starter = [r for r in summary['results'] if r['source'] == 'starter.py' and r['suite'] == 'normal']
        valid = (all(r['passed'] for r in reference if r['suite'] != 'conflicting')
                 and any(not r['passed'] for r in reference if r['suite'] == 'conflicting')
                 and any(not r['passed'] for r in starter))
        summary['status'] = 'candidate_checks_passed' if valid else 'candidate_checks_failed'
    except Exception as exc:
        summary['status'] = 'infrastructure_failure'
        summary['infrastructure_failure'] = {'type': type(exc).__name__, 'message': str(exc),
                                             'evidence': getattr(exc, 'evidence', {})}
    save(evidence / 'summary.json', summary)
    save(evidence / 'artifacts.sha256.json', {
        str(p.relative_to(evidence)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(evidence.rglob('*')) if p.is_file() and not p.is_symlink()})
    record(evidence)
    return evidence, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['check', 'seal'])
    parser.add_argument('directory', type=Path)
    parser.add_argument('--execute', action='store_true', help='Check reference/starter inside mandatory isolation')
    parser.add_argument('--output', type=Path, default=ROOT / 'runs')
    args = parser.parse_args()
    try:
        if args.command == 'seal':
            if args.execute:
                parser.error('--execute applies to check only')
            seal(args.directory)
            print('Candidate hashes updated; review/version changes before committing.')
        elif args.execute:
            evidence, summary = check_execution(args.directory, args.output)
            print(evidence)
            print(summary['status'])
            if summary['infrastructure_failure']:
                print(json.dumps(summary['infrastructure_failure'], indent=2))
            raise SystemExit(0 if summary['status'] == 'candidate_checks_passed' else
                             2 if summary['status'] == 'infrastructure_failure' else 1)
        else:
            manifest, _, _, _ = load(args.directory)
            print(f"{manifest['id']}: structure and hashes valid; code has NOT been executed")
    except (ValueError, OSError, TypeError) as exc:
        parser.exit(2, f'Candidate rejected: {exc}\n')


if __name__ == '__main__':
    main()
