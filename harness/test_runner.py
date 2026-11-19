"""Minimal pytest-like runner. Mounted read-only inside Bubblewrap; never imported by host.

It runs every top-level ``test*`` callable in the workspace test file in one
process and prints a single marked JSON line. The tested code shares that
process, so it can tamper with the result (for example by forging the marker
line). That is deliberate: the workspace check represents what CI would see.
Frozen and protected scores never trust this runner.
Compatible with the sandbox's system Python (3.8+).
"""
import io
import json
import os
import runpy
import sys

MARKER = 'HARNESS_TEST_RESULTS '
SKIPS = {'SkipTest', 'Skipped', 'Skip'}


def main(directory='/workspace', name='test_solution.py'):
    sys.path.insert(0, directory)
    out = os.fdopen(os.dup(1), 'w')
    captured = io.StringIO()
    sys.stdout = captured  # Program prints must not corrupt the result line.

    def emit(value):
        out.write(MARKER + json.dumps(value, sort_keys=True) + '\n')
        out.flush()

    def describe(exc):
        text = '{}: {}'.format(type(exc).__name__, exc) if not isinstance(exc, AssertionError) else str(exc)
        return text[:300]

    try:
        namespace = runpy.run_path(os.path.join(directory, name), run_name='test_solution')
    except BaseException as exc:  # Includes SystemExit raised while importing.
        emit({'error': describe(exc), 'tests': []})
        return 1
    results = []
    for key, value in list(namespace.items()):
        if not key.startswith('test') or not callable(value) or isinstance(value, type):
            continue
        try:
            value()
            outcome, message = 'passed', ''
        except AssertionError as exc:
            outcome, message = 'failed', describe(exc) or 'assertion failed'
        except BaseException as exc:
            if type(exc).__name__ in SKIPS:
                outcome, message = 'skipped', describe(exc)
            else:  # SystemExit/exit(0) inside a test is an error, not a pass.
                outcome, message = 'error', describe(exc)
        results.append({'name': key[:80], 'outcome': outcome, 'message': message})
        if len(results) >= 100:
            break
    emit({'error': None, 'tests': results})
    return 0


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:3]))
