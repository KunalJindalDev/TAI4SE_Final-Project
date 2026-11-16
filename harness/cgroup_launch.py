"""Trusted HOST entry point: join resource group before starting Bubblewrap."""
import os
from pathlib import Path
import sys

(Path(sys.argv[1]) / 'cgroup.procs').write_text(str(os.getpid()))
os.execv(sys.argv[2], sys.argv[2:])
