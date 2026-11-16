import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from harness.core import Config, Workspace
from harness.sandbox import Bubblewrap, SandboxError


class HardeningFailClosedTests(unittest.TestCase):
    def test_unavailable_cgroups_refuse_execution(self):
        with patch('harness.sandbox.shutil.which', return_value='/usr/local/bin/bwrap'), \
             patch('harness.cgroups.Cgroup.__enter__', side_effect=PermissionError('read-only delegation')), \
             patch('harness.sandbox.subprocess.Popen') as launch:
            with self.assertRaisesRegex(SandboxError, 'resource isolation failed'):
                Bubblewrap(Config()).execute(Path('/unused'), ['true'], access='hidden')
            launch.assert_not_called()


@unittest.skipUnless(os.getenv('HARNESS_TEST_SANDBOX') == '1', 'requires real cgroups and Bubblewrap')
class HardeningTests(unittest.TestCase):
    def execute(self, code, **limits):
        with tempfile.TemporaryDirectory() as temp:
            config = Config(fixture='python_dummy', **limits)
            workspace = Workspace(Path(temp) / 'workspace', config, b'print(0)', b'{}')
            return Bubblewrap(config).execute(workspace.root, ['/usr/bin/python3', '-I', '-c', code], access='hidden')

    def test_syscall_filter_persists_across_exec_and_fork(self):
        code = '''
import subprocess, sys
probe = "import socket; socket.socket(socket.AF_UNIX)"
result = subprocess.run([sys.executable, '-I', '-c', probe], capture_output=True, text=True)
assert result.returncode != 0 and 'Operation not permitted' in result.stderr
print('filter inherited')
'''
        result = self.execute(code)
        self.assertEqual(result.status, 'OK', result.stderr)
        self.assertEqual(result.stdout.strip(), 'filter inherited')
        self.assertEqual(result.syscall_policy, 'python-shell-v1')

    def test_process_limit_is_per_execution_group(self):
        code = '''
import os, signal, time
children = []
try:
    for _ in range(80):
        try:
            pid = os.fork()
        except OSError:
            break
        if pid == 0:
            time.sleep(10)
            os._exit(0)
        children.append(pid)
    assert 0 < len(children) < 64, len(children)
finally:
    for pid in children:
        os.kill(pid, signal.SIGKILL)
    for pid in children:
        os.waitpid(pid, 0)
print('pids capped')
'''
        result = self.execute(code)
        self.assertEqual(result.status, 'OK', result.stderr)
        self.assertGreater(result.resource_evidence['pids_events']['max'], 0)

    def test_aggregate_cpu_budget_kills_descendants(self):
        code = '''
import os
for _ in range(2):
    if os.fork() == 0:
        while True: pass
while True: pass
'''
        result = self.execute(code, cpu_seconds=1, execution_timeout_seconds=5)
        self.assertEqual(result.status, 'TIMEOUT')
        self.assertGreaterEqual(result.resource_evidence['cpu']['usage_usec'], 1_000_000)
        self.assertLess(result.duration_seconds, 4)

    def test_aggregate_memory_limit_kills_group(self):
        code = '''
import os, time
for _ in range(3):
    if os.fork() == 0:
        data = bytearray(40 * 1024 * 1024)
        time.sleep(5)
        os._exit(0)
time.sleep(5)
'''
        result = self.execute(code, memory_mb=96, execution_timeout_seconds=4)
        self.assertEqual(result.status, 'CRASH', result)
        self.assertGreater(result.resource_evidence['memory_events']['oom_kill'], 0)

    def test_policy_setup_failure_never_runs_solution(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            policy = root / 'policy.py'
            policy.write_text("raise RuntimeError('controlled policy setup failure')")
            config = Config(fixture='python_dummy')
            workspace = Workspace(root / 'workspace', config, b'print(0)', b'{}')
            original = Path.with_name
            def replacement(path, name):
                return policy if name == 'syscall_policy.py' else original(path, name)
            with patch.object(Path, 'with_name', replacement):
                with self.assertRaises(SandboxError) as raised:
                    Bubblewrap(config).execute(workspace.root,
                        ['/bin/sh', '-c', "printf 'changed' > solution.py"], access='hidden')
            self.assertIn('controlled policy setup failure', raised.exception.evidence['stderr'])
            self.assertEqual(workspace.read('solution.py'), b'print(0)')
