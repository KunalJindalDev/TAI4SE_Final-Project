"""Rebuild runs/raw-results.txt from locally retained artifacts, without executing them."""
import base64
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "runs"
OUTPUT = RUNS / "raw-results.txt"


def main():
    entries = []
    for directory, dirs, files in os.walk(RUNS):
        parent = Path(directory)
        dirs[:] = sorted(name for name in dirs if not (parent / name).is_symlink())
        for name in sorted(files):
            path = parent / name
            if path == OUTPUT or path.is_symlink() or not path.is_file():
                continue
            entries.append(path)
    if not entries:
        raise SystemExit("No retained run artifacts found.")
    # Same filesystem for atomic replacement; temp stays outside the input tree.
    with NamedTemporaryFile(dir=ROOT, prefix=".raw-results-", delete=False) as out:
        tmp = Path(out.name)
        try:
            for path in entries:
                raw = path.read_bytes()
                encoding = "utf-8"
                try:
                    raw.decode("utf-8")
                    if b"\x00" in raw:
                        encoding = "base64"
                except UnicodeDecodeError:
                    encoding = "base64"
                body = base64.b64encode(raw) if encoding == "base64" else raw
                header = dict(path=path.relative_to(ROOT).as_posix(), encoding=encoding,
                              bytes=len(raw), stored_bytes=len(body))
                out.write(json.dumps(header).encode() + b"\n" + body + b"\n")
            out.flush()
            os.replace(tmp, OUTPUT)
        finally:
            tmp.unlink(missing_ok=True)
    print(f"{len(entries)} files -> {OUTPUT}")


if __name__ == "__main__":
    main()
