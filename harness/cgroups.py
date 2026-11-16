"""Delegated cgroup v2 limits. No privileged helper or unenforced fallback."""
import os
from pathlib import Path
import time
import uuid


class Cgroup:
    def __init__(self, config):
        self.config = config
        self.path = None

    def __enter__(self):
        parent = Path('/sys/fs/cgroup') / f'tai-harness-{os.getuid()}'
        if parent.is_symlink():
            raise RuntimeError('Unsafe cgroup parent')
        parent.mkdir(exist_ok=True)
        available = set((parent / 'cgroup.controllers').read_text().split())
        if not {'cpu', 'memory', 'pids'} <= available:
            raise RuntimeError('Delegated cpu/memory/pids cgroup v2 controllers required')
        (parent / 'cgroup.subtree_control').write_text('+cpu +memory +pids')
        path = parent / ('execution-' + uuid.uuid4().hex)
        path.mkdir()
        self.path = path
        try:
            for name, value in {
                'memory.max': str(self.config.memory_mb * 1024**2),
                'memory.swap.max': '0', 'memory.oom.group': '1',
                'pids.max': '64', 'cpu.max': '100000 100000',
            }.items():
                (path / name).write_text(value)
                if (path / name).read_text().strip() != value:
                    raise RuntimeError('Cgroup limit did not stick: ' + name)
            if not (path / 'cgroup.kill').exists():
                raise RuntimeError('cgroup.kill support required')
        except Exception:
            path.rmdir()
            self.path = None
            raise
        return self

    def values(self, name):
        return {key: int(value) for key, value in
                (line.split() for line in (self.path / name).read_text().splitlines())}

    def cpu_exhausted(self):
        return self.values('cpu.stat')['usage_usec'] >= self.config.cpu_seconds * 1_000_000

    def kill(self):
        (self.path / 'cgroup.kill').write_text('1')

    def evidence(self):
        return {'cpu': self.values('cpu.stat'), 'memory_events': self.values('memory.events'),
                'pids_events': self.values('pids.events'),
                'limits': {name: (self.path / name).read_text().strip()
                           for name in ('memory.max', 'memory.swap.max', 'pids.max', 'cpu.max')},
                'cpu_budget_seconds': self.config.cpu_seconds}

    def __exit__(self, *_):
        if self.path is None:
            return
        self.kill()
        deadline = time.monotonic() + 3
        while self.values('cgroup.events')['populated']:
            if time.monotonic() >= deadline:
                raise RuntimeError('Cgroup cleanup did not finish; infrastructure failure')
            time.sleep(.01)
        self.path.rmdir()
