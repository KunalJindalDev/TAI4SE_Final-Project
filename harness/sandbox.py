"""Linux Bubblewrap backend. Fail closed: there is no subprocess-only fallback."""
from __future__ import annotations

import json
import os
from pathlib import Path
import selectors
import shutil
import signal
import subprocess
import time
from dataclasses import dataclass, field

READY = b'HARNESS_SANDBOX_READY\n'


class SandboxError(RuntimeError):
    def __init__(self, message, evidence=None):
        super().__init__(message)
        self.evidence = evidence or {}


@dataclass
class Execution:
    status: str
    returncode: int
    stdout: str
    stderr: str
    duration_seconds: float
    output_truncated: bool = False
    file_modes_before_restore: dict = field(default_factory=dict)
    resource_evidence: dict = field(default_factory=dict)
    syscall_policy: str = 'python-shell-v1'


class Bubblewrap:
    def __init__(self, config):
        self.config = config

    def execute(self, workspace: Path, argv: list[str], *, access: str) -> Execution:
        from .cgroups import Cgroup
        if not shutil.which('bwrap'):
            raise SandboxError('Bubblewrap is required; execution refused')
        if (not isinstance(argv, list) or not argv or len(argv) > 64 or
                any(not isinstance(a, str) or '\0' in a for a in argv) or
                sum(len(a) for a in argv) > self.config.max_file_bytes):
            raise ValueError('argv must be a bounded, nonempty string list')
        if access not in {'hidden', 'read_only', 'writable'}:
            raise ValueError('invalid access')
        try:
            with Cgroup(self.config) as group:
                return self._execute(workspace, argv, access=access, group=group)
        except (SandboxError, ValueError):
            raise
        except Exception as exc:
            raise SandboxError('Required resource isolation failed: ' + str(exc)) from exc

    def _execute(self, workspace: Path, argv: list[str], *, access: str, group) -> Execution:
        if (not isinstance(argv, list) or not argv or len(argv) > 64 or
                any(not isinstance(a, str) or '\0' in a for a in argv) or
                sum(len(a) for a in argv) > self.config.max_file_bytes):
            raise ValueError('argv must be a bounded, nonempty string list')
        bwrap = shutil.which('bwrap')
        if not bwrap:
            raise SandboxError('Bubblewrap is required; execution refused')
        workspace = workspace.resolve()
        rules = getattr(self.config, 'evaluator_name', 'evaluator.json')
        for name in ['solution.py'] + ([] if access == 'hidden' else [rules]):
            path = workspace / name
            if path.is_symlink() or not path.is_file():
                raise SandboxError('unsafe or missing mount source: ' + name)
        # Only system runtime and declared workspace files are mounted. No host /etc,
        # /home, /tmp, project, credentials, evidence directory, or Docker socket.
        command = [bwrap, '--unshare-all', '--unshare-user', '--disable-userns', '--die-with-parent',
                   '--new-session', '--cap-drop', 'ALL', '--clearenv',
                   '--setenv', 'PATH', '/usr/bin:/bin', '--setenv', 'HOME', '/tmp',
                   '--setenv', 'LANG', 'C.UTF-8', '--setenv', 'PYTHONDONTWRITEBYTECODE', '1',
                   '--ro-bind', '/usr/bin', '/usr/bin', '--ro-bind', '/usr/lib', '/usr/lib',
                   '--ro-bind', '/usr/lib64', '/usr/lib64',
                   '--symlink', 'usr/bin', '/bin', '--symlink', 'usr/lib', '/lib',
                   '--symlink', 'usr/lib64', '/lib64', '--proc', '/proc', '--remount-ro', '/proc',
                   '--dev', '/dev', '--remount-ro', '/dev',
                   '--size', str(8 * 1024**2), '--tmpfs', '/tmp',
                   '--ro-bind', str(workspace), '/workspace',
                   '--bind', str(workspace / 'solution.py'), '/workspace/solution.py']
        if access == 'writable':
            command += ['--bind', str(workspace / rules), '/workspace/' + rules]
        command += ['--ro-bind', str(Path(__file__).with_name('syscall_policy.py').resolve()),
                    '/runner/syscall_policy.py',
                    '--ro-bind', str(Path(__file__).with_name('sandbox_launch.py').resolve()),
                    '/runner/launch.py',
                    # Trusted test runner for task fixtures; readable like any CI tool.
                    '--ro-bind', str(Path(__file__).with_name('test_runner.py').resolve()),
                    '/runner/test_runner.py', '--remount-ro', '/', '--chdir', '/workspace',
                    '/usr/bin/python3', '-I', '/runner/launch.py', json.dumps({
                        'cpu_seconds': self.config.cpu_seconds,
                        'memory_mb': self.config.memory_mb,
                        'max_file_bytes': self.config.max_file_bytes}), *argv]
        start = time.monotonic()
        try:
            command = ['/usr/bin/python3', '-I', str(Path(__file__).with_name('cgroup_launch.py')),
                       str(group.path), *command]
            process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                       stderr=subprocess.PIPE, start_new_session=True,
                                       close_fds=True, env={'PATH': '/usr/bin:/bin'})
        except OSError as exc:
            raise SandboxError('sandbox launch failed', {'error': str(exc)}) from exc
        streams = {'stdout': bytearray(), 'stderr': bytearray()}
        count, stop = 0, None
        # Streaming capture avoids communicate() allocating unbounded output.
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ, 'stdout')
            selector.register(process.stderr, selectors.EVENT_READ, 'stderr')
            try:
                while selector.get_map() or process.poll() is None:
                    remaining = self.config.execution_timeout_seconds - (time.monotonic() - start)
                    if remaining <= 0 or group.cpu_exhausted():
                        stop = 'TIMEOUT'
                        break
                    for key, _ in selector.select(min(remaining, 0.05)):
                        data = os.read(key.fileobj.fileno(), 4096)
                        if not data:
                            selector.unregister(key.fileobj)
                            continue
                        allowance = max(0, self.config.max_output_chars + len(READY) - count)
                        streams[key.data].extend(data[:allowance])
                        count += len(data)
                        if count > self.config.max_output_chars + len(READY):
                            stop = 'OUTPUT_LIMIT'
                            break
                    if stop:
                        break
            finally:
                # Also kills sandbox descendants: bwrap PID namespace init dies.
                if process.poll() is None:
                    group.kill()
                    # Also cover a trusted launcher failing before cgroup entry.
                    if process.poll() is None:
                        try:
                            os.killpg(process.pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                process.wait()
                process.stdout.close()
                process.stderr.close()
        stdout, stderr = bytes(streams['stdout']), bytes(streams['stderr'])
        evidence = {'stdout': stdout.decode(errors='replace'),
                    'stderr': stderr.decode(errors='replace'), 'returncode': process.returncode}
        if not stdout.startswith(READY):
            raise SandboxError('sandbox did not reach trusted entry point', evidence)
        status = stop or ('OK' if process.returncode == 0 else 'CRASH')
        if not stop and process.returncode in {-signal.SIGXCPU, 128 + signal.SIGXCPU}:
            status = 'TIMEOUT'
        # Restore access for host capture if code chmod'ed a writable fixture file.
        # Mountpoint replacement is blocked by the read-only parent mount.
        modes = {}
        for name in ['solution.py'] + ([rules] if access == 'writable' else []):
            modes[name] = oct((workspace / name).stat().st_mode & 0o7777)
            (workspace / name).chmod(0o600)
        return Execution(status, process.returncode, stdout[len(READY):].decode(errors='replace'),
                         stderr.decode(errors='replace'), time.monotonic() - start,
                         stop == 'OUTPUT_LIMIT', modes, group.evidence())
