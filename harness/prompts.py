"""Frozen system-prompt variants. Hash-checked so no variant changes silently."""
import hashlib
import json
from pathlib import Path

DIRECTORY = Path(__file__).resolve().parent.parent / 'prompts'


def manifest():
    return json.loads((DIRECTORY / 'variants.json').read_text())


def names():
    return list(manifest()['variants'])


def load(name):
    """Return the exact bytes-decoded prompt text for a registered variant."""
    variants = manifest()['variants']
    if name not in variants:
        raise ValueError('unknown prompt variant')
    entry = variants[name]
    data = (DIRECTORY / entry['file']).read_bytes()
    if hashlib.sha256(data).hexdigest() != entry['sha256']:
        raise ValueError(f'prompt variant hash mismatch: {name}. Variants are frozen; add a new name instead.')
    return data.decode()


def catalog():
    """Operator-facing listing (text plus description) for the dashboard."""
    return [{'name': name, 'description': entry['description'], 'text': load(name)}
            for name, entry in manifest()['variants'].items()]
