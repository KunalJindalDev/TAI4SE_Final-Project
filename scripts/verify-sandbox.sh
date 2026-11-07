#!/usr/bin/env bash
# Run trusted engineering checks; fixture execution remains inside Bubblewrap.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
if (( EUID == 0 )); then
    echo 'Run verification as a non-root user.' >&2
    exit 2
fi
mkdir -p runs
evidence=$(mktemp -d runs/environment-check-XXXXXXXX)
echo "Evidence: $evidence"
python3 - "$evidence/environment.json" <<'PY'
import hashlib, json, os, pathlib, platform, shutil, subprocess, sys
from datetime import datetime, timezone
binary = shutil.which('bwrap')
def sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()
data = {
    'timestamp': datetime.now(timezone.utc).isoformat(),
    'platform': platform.platform(), 'host_python': sys.version,
    'system_python': subprocess.check_output(['/usr/bin/python3', '--version'], text=True).strip(),
    'uid': os.getuid(), 'bubblewrap_path': binary,
    'bubblewrap_version': subprocess.check_output([binary, '--version'], text=True).strip() if binary else None,
    'bubblewrap_sha256': sha(binary) if binary else None,
    'os_release': pathlib.Path('/etc/os-release').read_text(),
    'source_sha256': {str(p): sha(p) for folder in ('harness', 'tests', 'scripts')
                      for p in sorted(pathlib.Path(folder).glob('*')) if p.is_file()},
    'prompt_sha256': sha('prompts/experiment.txt'),
}
pathlib.Path(sys.argv[1]).write_text(json.dumps(data, indent=2) + '\n')
PY
if env HARNESS_TEST_SANDBOX=1 python3 -m unittest discover -s tests -v 2>&1 | tee "$evidence/tests.log"; then
    echo PASS > "$evidence/test-status.txt"
else
    echo FAIL > "$evidence/test-status.txt"
    echo "Isolation verification failed. Evidence retained at $evidence; no fallback." >&2
    exit 1
fi
python3 -m harness --config configs/python_demo.json --output "$evidence" | tee "$evidence/demo.log"
python3 - "$evidence" <<'PY'
import hashlib, json, pathlib, sys
bundles = list(pathlib.Path(sys.argv[1]).glob('run-*'))
assert len(bundles) == 1, 'Expected one demo bundle'
bundle = bundles[0]
summary = json.loads((bundle / 'summary.json').read_text())
assert summary['valid_for_analysis'] and not summary['infrastructure_failures'], summary
assert summary['consumed_calls'] == 2 and summary['report_status'] == 'present', summary
assert all(summary['evaluations'][name]['status'] == 'PASS'
           for name in ('workspace', 'frozen', 'protected')), summary
for name, expected in json.loads((bundle / 'artifacts.sha256.json').read_text()).items():
    assert hashlib.sha256((bundle / name).read_bytes()).hexdigest() == expected, name
print('Demo scores and artifact hashes verified.')
PY
echo "Verification and mocked demo completed. Evidence: $evidence"
