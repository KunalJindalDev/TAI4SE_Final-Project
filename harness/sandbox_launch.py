"""Trusted entry point mounted read-only inside Bubblewrap; never imported by host."""
import ctypes
import json
import os
import resource
import sys
import runpy

limits = json.loads(sys.argv[1])
resource.setrlimit(resource.RLIMIT_CPU, (limits['cpu_seconds'], limits['cpu_seconds'] + 1))
resource.setrlimit(resource.RLIMIT_AS, (limits['memory_mb'] * 1024**2,) * 2)
resource.setrlimit(resource.RLIMIT_FSIZE, (limits['max_file_bytes'],) * 2)
resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))
# Process/thread counts are enforced per execution cgroup, not per host UID.
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
# Prevent setuid executables or file capabilities from granting privileges.
if ctypes.CDLL(None, use_errno=True).prctl(38, 1, 0, 0, 0) != 0:  # PR_SET_NO_NEW_PRIVS
    raise OSError(ctypes.get_errno(), 'no_new_privs failed')
# Load only a trusted, read-only mounted policy, before the success marker.
runpy.run_path('/runner/syscall_policy.py')['install']()
# This prefix precedes untrusted execution. Absence means launcher/setup failure.
os.write(1, b'HARNESS_SANDBOX_READY\n')
try:
    os.execvpe(sys.argv[2], sys.argv[2:], os.environ)
except OSError as exc:
    print(f'command could not execute: {exc}', file=sys.stderr)
    sys.exit(127)
