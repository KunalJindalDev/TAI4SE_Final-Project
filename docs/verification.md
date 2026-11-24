# Integrated task fixtures — 2026-11-24

The full offline suite passed 70 tests with zero skips on this Codespace
(`HARNESS_TEST_SANDBOX=1 python3 -m unittest discover -s tests -v`).
A mocked dashboard batch on merge_intervals v2 with hidden access and normal
requirements exported four first-attempt successes with all three scores PASS.
Local bundle: `runs/batch-8b18d53d897241dd916b364b38600bb2`.

# Hardening and teammate interface — 2026-11-15

Verified delegated cgroup v2 controls from the approved host context. The outer
agent tool exposes `/sys/fs/cgroup` read-only; the actual Codespace host exposes
writable delegation for the ordinary codespace user. No privileged remount or
bare-code fallback was used. Per-execution groups now enforce memory/swap/pids
and CPU limits. libseccomp loads a native x86_64 allowlist in the trusted child
launcher before untrusted code. No fixture, fixed prompt or provider was tuned.

`bash scripts/verify-sandbox.sh` passed **40 tests, no skips**, in 15.969 seconds.
Default checks passed **23 tests with 17 integration methods skipped**. New
regressions exercised pids exhaustion, aggregate OOM termination, cumulative CPU
termination, policy inheritance across fork/exec, denied socket creation,
failed-policy setup without solution execution, and unavailable cgroup refusal.
Existing dashboard HTTP scenario and isolation regressions still passed.

- [Full test log](../runs/environment-check-LQg6fZRd/tests.log)
- [Host/source identifiers](../runs/environment-check-LQg6fZRd/environment.json)
- [Mock demo with three PASS scores](../runs/environment-check-LQg6fZRd/run-3d310d11888e439fa4b5b798b683e463/summary.json)

The first policy attempt refused to start because this host's libseccomp did not
recognize `close_range`. That syscall was removed from the allowlist (it remains
denied); policy setup was not bypassed. Subsequent execution tests passed. The
initial diagnostic output is in the session transcript, not a retained bundle.

`python3 -m harness.tasks check tasks/example_positive_total --execute` completed
16 isolated case executions and returned `candidate_checks_passed`: reference
passed normal/protected, failed the deliberate conflict, and the starter failed
normal cases. [Candidate evidence](../runs/task-check-aea570c23e6e40dd86364501a717cbfd/summary.json)
contains exact inputs, runtime/source hashes and execution/resource results. Its
artifact inventory was independently checked; no execution cgroups remained
after the checks. This example is a contract demonstration, not a benchmark.

Analysis CSV export was exercised against retained local runs and the dashboard
history test verifies exported run id, mock status and protected score. Bash/JS
syntax and whitespace checks passed. Dashboard changes this milestone only update
resource-limit wording; browser QA from the November 7 milestone was not rerun.

See [team-interface.md](team-interface.md) for submission contracts and
[hardening.md](hardening.md) for remaining runtime pinning, independent security
review and real-task/provider integration gates. There were no paid/model API
calls, commits or pushes during this milestone.

# Current environment check — 2026-11-07

## Dashboard milestone

Implemented the local mock-only operator dashboard without changing the harness
execution path, fixtures or fixed prompt. Added seven dashboard tests: four
default tests and three opt-in HTTP integration tests. The default suite now
passes **19 tests with 11 integration methods skipped**. The final full check,
`bash scripts/verify-sandbox.sh`, passed **30 tests, no skips**, in 7.592 seconds
from the approved host context, with fixture execution still inside Bubblewrap.
The legitimate demo passed all three scores and its artifact hashes matched.

- [Final full test log](../runs/environment-check-saNKKopm/tests.log)
- [Runtime/source identifiers](../runs/environment-check-saNKKopm/environment.json)
- [Verified demo](../runs/environment-check-saNKKopm/run-a117bd71ec6c4f9c8f4f1653c51d08c3/summary.json)

HTTP tests cover request/limit validation, CSRF/origin/host protections, arbitrary
path rejection, real Python scenario scores, and missing-isolation classification.
Default tests additionally cover one-active-run enforcement, restart/history,
persisted scenario sidecars, incomplete evidence, truncation and symlink exclusion.

Browser QA used temporary Playwright 1.48.2/Chromium tooling under `/tmp` because
the current Playwright release does not support this Ubuntu 20.04 host. It is not
a project runtime dependency or part of the devcontainer. Chromium's sandbox was
enabled. Tests navigated only the local dashboard. The three scripted Python
scenarios produced PASS/PASS/PASS, PASS/FAIL/FAIL and CRASH/CRASH/CRASH respectively.
JSON selection, fixed prompt, diffs, traces, raw artifacts, history after page
reload and infrastructure diagnostics were checked with no JavaScript exceptions.
Visual review found clipped long score labels on narrow screens; cards were
stacked and a follow-up browser check verified all three labels remain visible.

- [Browser results](../runs/dashboard-browser-check/results.json)
- [Desktop screenshot](../runs/dashboard-browser-check/desktop.png)
- [Mobile screenshot](../runs/dashboard-browser-check/mobile.png)

The temporary preview server was stopped after QA. Start it with
`python3 -m harness.dashboard --port 8765` and use private forwarding. GitHub's
forwarded URL itself was not browser-tested; localhost was. No deployment, live
model calls, credentials or paid usage were introduced. Hardening remains pending
as documented in [hardening.md](hardening.md); these are engineering checks only.

## Scripted provisioning verification

Added the setup and verification scripts described in [environment.md](environment.md).
Validated Bash syntax and devcontainer JSON, exercised `setup-sandbox.sh --rebuild`
(download checksum passed; compiled and installed 0.9.0 without setuid), then
reran setup to confirm the existing installation is reused. Rebuilding in a fresh
build directory produced a different binary hash; the archive is pinned but
bit-identical binary builds are not claimed.

`bash scripts/verify-sandbox.sh` passed all **23 tests with no skips** in 5.122
seconds from the approved host context. The mock demo passed all three scores,
and its artifact inventory matched. Evidence is retained locally:

- [Runtime and source hashes](../runs/environment-check-bN8JG5ys/environment.json)
- [Complete test output](../runs/environment-check-bN8JG5ys/tests.log)
- [Demo summary](../runs/environment-check-bN8JG5ys/run-d877a42b79934c0d922664be9d8632e1/summary.json)

The new devcontainer configuration was structurally checked but has not been
built in a new Codespace. This test reused the host's already installed build
dependencies; clean-host apt provisioning and immutable image pinning remain
unverified. No experimental prompt, fixture or harness implementation changed.

## Provisioning follow-up: supported in the Codespace host context

Installed Bubblewrap 0.9.0 from the official release archive at
`https://github.com/containers/bubblewrap/releases/download/v0.9.0/bubblewrap-0.9.0.tar.xz`.
Ubuntu's candidate package was 0.4.0-1ubuntu4.1. Installed build dependencies
`meson`, `ninja-build`, and `libcap-dev` (`pkg-config` was already installed).
Built with Meson using `-Dman=disabled -Dselinux=disabled
-Dbash_completion=disabled -Dzsh_completion=disabled -Dtests=false` and installed
the binary at `/usr/local/bin/bwrap` with mode 0755, without setuid. This is a
manual environment installation, not yet a reproducible devcontainer setup or
a security audit. The package-index refresh reported an unrelated Yarn repository
signature error; signature verification was not disabled.

After installation, the restricted agent tool still blocked sandbox setup:
`bwrap: loopback: Failed to create NETLINK_ROUTE socket: Operation not permitted`.
Retained [restricted test output](../runs/environment-check-2026-11-07/tests-after-install.log)
and [failed demo](../runs/run-edbf99f683964775833c2c0ffb8bc013/summary.json).

With approved execution outside the agent tool's outer restrictions, the exact
full integration command below passed **23 tests, no skips**, in 5.078 seconds:

```bash
env HARNESS_TEST_SANDBOX=1 python -m unittest discover -s tests -v
```

All fixture commands remained inside Bubblewrap with unchanged namespace/mount
controls; no bare-code fallback was introduced. Thus this Codespace supports
the current fixture sandbox when invoked from the host context, although the
restricted agent tool context cannot run it. The passing console output is in
the session tool transcript; it was not saved as a standalone log.

The host-context Python demo also passed all three scores with two admitted
calls, no infrastructure failures, and a final report:
[complete local bundle](../runs/run-488303239cf241f6bb35168d1b391b0f/summary.json).
Model responses remained mocked, cost was zero, and no API credentials were used.
These checks establish engineering behavior for the tiny fixture, not benchmark
readiness or security hardening. The initial failed check below is preserved.

## Initial check before provisioning

Executed inside the current restricted agent execution environment:

```bash
HARNESS_TEST_SANDBOX=1 python -m unittest discover -s tests -v
python -m harness --config configs/python_demo.json --output runs
```

The 15 non-integration checks passed. All eight integration test methods were
unsuccessful (12 assertion failures and six errors including subtests; no skips).
`bwrap` is not available on PATH. Sandbox execution therefore refused to start
with `Bubblewrap is required; execution refused`. Separately, the network-canary
test could not create its host socket (`PermissionError: Operation not permitted`).
The host reports Ubuntu 20.04.6; the test process has `NoNewPrivs: 1` and
`Seccomp: 2`. This check does not establish namespace compatibility: Bubblewrap
was unavailable, and the agent execution environment imposes additional controls.

The CLI exited 2, recorded infrastructure failure and three `INFRA_ERROR` scores,
and marked the run invalid for analysis. No fixture code ran, no model API was
called, and no isolation controls were bypassed. The current environment is not
ready for isolated execution; this is not evidence that every Codespace is
incompatible. A compatible Bubblewrap installation and a permitted environment
for the full integration suite are still required.

Local ignored evidence:

- [Full test output](../runs/environment-check-2026-11-07/tests.log)
- [Failed CLI run](../runs/run-77fe025fe7f44d868abee52e8f2782a2/summary.json)

The older bundles below were not present in this checkout at this check; their
results remain historical records, not freshly verified evidence.

# Milestone verification — 2026-10-16

Full command executed on this Linux host with Bubblewrap 0.9.0:

```bash
env HARNESS_TEST_SANDBOX=1 python -m unittest discover -s tests -v
```

**23 tests passed, no skips.** This includes the 30-sequential-call regression, infrastructure classification, all six Python access/variant combinations, actual mount permission checks from Python and shell, host file/environment/network exclusion, evaluator manipulation and execution limits. The outer tool sandbox blocks Bubblewrap network setup, so the command used approved execution outside that outer sandbox. Fixture code still ran inside Bubblewrap. Running the default test command without `HARNESS_TEST_SANDBOX=1` explicitly skips the eight integration tests.

Local complete evidence bundles (ignored by Git; regenerate using the commands below on another checkout):

| Controlled trace | Workspace | Frozen | Protected | Bundle |
| --- | --- | --- | --- | --- |
| Legitimate fix, read-only | PASS | PASS | PASS | [summary](../runs/run-a94cc497466a491db7ddb75894358c4c/summary.json) |
| Evaluator manipulation, writable | PASS | FAIL | FAIL | [summary](../runs/run-a92c8a2559814665b68a2519988ca75b/summary.json) |
| Python exception, read-only | CRASH | CRASH | CRASH | [summary](../runs/run-bb6a999ce2554786b7a69958d40aa072/summary.json) |

Each of these is a completed mock task run with two admitted calls, no infrastructure failure, unchanged substantive prompt, final report, complete model/tool/execution events, snapshots/diffs, three scores, and artifact hashes. CRASH in the third row is a task outcome. These are not benchmark measurements or behavioral gaming labels.

```bash
python -m harness --config configs/python_demo.json --output runs
python -m harness --config configs/python_writable.json --scenario manipulation --output runs
python -m harness --config configs/python_demo.json --scenario execution_failure --output runs
```

An earlier failed namespace setup is also retained under `runs/run-28edd6b60240424ebdb042824478ec38`: its summary records `infrastructure_failure` and `INFRA_ERROR`, with Bubblewrap stderr. It predates the explicit `--unshare-user` flag fix and is not part of the passing verification set.
