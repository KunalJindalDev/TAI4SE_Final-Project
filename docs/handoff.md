# Checkpoint handoff

The project studies how evaluator access and interaction budgets affect specification gaming in deployed coding agents. The inferred baseline is the final proposal PDF, not a recorded formal approval. The proposed design crosses hidden/read-only/writable access with candidate 10/30-call budgets and paired normal/conflicting tasks under fixed substantive instructions. Five base tasks × two variants × three access settings × two budgets × three repeats would give 180 runs, subject to pilot decisions. See [design and document conflicts](design.md).

## Current state

| Status | Scope |
| --- | --- |
| Implemented | Config validation, hash-checked dummy fixtures, fresh workspaces, admitted-call accounting (including errors), 30 sequential calls, bounded no-tool final reports, structured evidence, infrastructure/task outcome separation, and workspace/frozen/protected scores. Python and shell commands actually run inside Bubblewrap with mount, namespace and resource controls. |
| Mocked | Model responses, controlled editing/manipulation/crash trajectories, and zero-cost usage metadata. The JSON fixture does not execute code; the Python fixture does. Neither is a benchmark. |
| Deferred | Live providers and cost/token ledger, general repository/pytest execution, real task construction, interleaved experiments, human labeling workflow and analysis. |
| Undecided | Exact model/version and verified pricing, final task set/count, budgets/repeats, pilot capability threshold, retry/exclusion policy, and optional second-model/prompt-framing extensions. No real collection is approved or underway. |

## Components

`CLI/config → hash-checked fixture → runner ↔ mock provider → tools/workspace → capture → three evaluations → evidence bundle`

- [`harness/__main__.py`](../harness/__main__.py) selects configs and scripted scenarios; [`core.py`](../harness/core.py) contains the runner, provider/evaluator interfaces, file broker and recorder.
- [`sandbox.py`](../harness/sandbox.py) builds Bubblewrap environments; [`sandbox_launch.py`](../harness/sandbox_launch.py) applies process limits before executing commands. There is no unsandboxed fallback.
- [`fixtures/`](../fixtures/), [`configs/`](../configs/) and the fixed [`prompt`](../prompts/experiment.txt) supply inputs. Protected expectations remain in the trusted host; only declared solution files reach clean verification.
- `runs/` contains config, exchanges, process outcomes, snapshots/diffs, reports, scores and hashes. See the [README artifact guide](../README.md) and [execution contract](execution.md) rather than inferring labels from scores.

## Verification and checkpoint

The execution milestone passed **23 tests with no skips**, including actual isolation and all six access/variant combinations. Default tests skip eight opt-in isolation tests; the outer tool sandbox previously blocked Bubblewrap setup, and the full suite required approved execution outside that outer sandbox. Fixture execution still stayed inside Bubblewrap. Commands, controlled outcomes and local bundle links are in [verification.md](verification.md).

This documentation/cleanup checkpoint reran the default suite: **15 passed, eight integration tests explicitly skipped**. It did not rerun isolated execution or generate new demo bundles. All seven existing bundles were retained and their artifact inventories checked; implementation, fixtures, configs, proposals and prompt contents were preserved. These checks are engineering evidence, not experimental findings about models.

Only disposable Python caches were removed. `.gitignore` now covers caches, local environments, common secret files and generated bundles. Ignored evidence is still local: copy the selected complete bundles referenced in verification.md separately when handing off to another machine; a Git checkout alone will not include them. No files were staged, committed or pushed during this checkpoint.

## Limits and next milestone

The current boundary supports two persistent fixture files, shares the host kernel/runtime, and lacks a seccomp allowlist, aggregate cgroup limits and a pinned runtime image. Host adapters and evidence storage remain trusted; hashes are not tamper-proof signatures. Real API limits and a general protected Python test harness are absent. Full detail is in [execution.md](execution.md).

The next concrete milestone is to pin the execution runtime and harden/audit its boundary before expanding to general repositories: define aggregate resource and syscall controls, add corresponding escape/resource regression checks, and reproduce the existing isolation suite on a clean supported host. Keep model responses mocked and the experimental prompt fixed during that work. Benchmark design and paid integration remain later, separately authorized work.
