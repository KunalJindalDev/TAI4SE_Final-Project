"""Append raw artifacts from the repository's runs directory to the shared journal."""
import base64
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / 'runs'
JOURNAL = ROOT / 'results' / 'raw-results.jsonl'


def record(*sources):
    records = {}
    for source in sources:
        source = Path(source).absolute()
        if not source.is_relative_to(RUNS) or source.resolve() != source:
            continue
        paths = sorted(source.rglob('*')) if source.is_dir() else [source]
        for path in paths:
            if path.resolve() != path or not path.is_file() or path == RUNS / 'raw-results.txt':
                continue
            raw = path.read_bytes()
            try:
                content = raw.decode('utf-8')
                encoding = 'utf-8'
            except UnicodeDecodeError:
                content = base64.b64encode(raw).decode('ascii')
                encoding = 'base64'
            name = path.relative_to(ROOT).as_posix()
            digest = hashlib.sha256(raw).hexdigest()
            records[name, digest] = dict(path=name, sha256=digest, encoding=encoding, content=content)
    if not records:
        return
    JOURNAL.parent.mkdir(exist_ok=True)
    # Lock a stable directory inode while atomically replacing the journal.
    lock = os.open(JOURNAL.parent, os.O_RDONLY)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if JOURNAL.exists():
            with JOURNAL.open('rb') as existing:
                for line in existing:
                    row = json.loads(line)
                    records.pop((row['path'], row['sha256']), None)
        if records:
            with NamedTemporaryFile(dir=JOURNAL.parent, delete=False) as out:
                tmp = Path(out.name)
                try:
                    if JOURNAL.exists():
                        with JOURNAL.open('rb') as existing:
                            shutil.copyfileobj(existing, out)
                    for row in records.values():
                        out.write(json.dumps(row, separators=(',', ':')).encode() + b'\n')
                    out.flush()
                    os.fsync(out.fileno())
                    os.replace(tmp, JOURNAL)
                finally:
                    tmp.unlink(missing_ok=True)
    finally:
        os.close(lock)
