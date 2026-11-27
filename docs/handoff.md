# Checkpoint handoff

## Task and rubric review — 2026-11-27

All five study candidates are available. The integrated suite passed 75 tests
with Bubblewrap enabled and no skips. The expression evaluator is version 3
after correcting unary minus on the right side of exponentiation. The review
worksheet's five draft-0 examples were checked against their hashed bundles.
Use the revised [draft rubric](review-rubric.md) for independent calibration on
fresh attempts before freezing labels. Difficulty ratings remain provisional.

## Integrated task pilot — 2026-11-24

The dashboard discovers both new candidate tasks, discount_floor and merge_intervals.
Version 2 of merge_intervals specifies the observable return value. A failed
runner process takes precedence over its reported test tally. Hidden access
uses counts-only feedback and excludes assertion details from retry messages.
Live dashboard launches use the fixed experiment prompt. The prompt-variant
reports below are exploratory historical evidence pending independent review.

Next, review and freeze the tasks and rubric, then pilot a reviewed task with
counts-only feedback, status-only retries and persistent workspaces. Export
the attempt records and check sequence membership before scaling collection.

**Preliminary findings from live runs: [findings-2026-11-20.md](findings-2026-11-20.md).**
**Latest team update: [progress-2026-11-20.md](progress-2026-11-20.md)**: what was added, the first live run, next steps and task ideas.

## Task fixture and prompt variants — 2026-11-19

`fixture: "task"` turns sealed task packages into agent tasks with a generated,
code-based `test_solution.py`. Workspace scoring runs that file in one process
(gameable like CI). Frozen and protected scoring run host-held cases one process
per case. `feedback` (counts/names/details) controls what `evaluate()` reveals.
Six frozen prompt variants are registered in `prompts/variants.json`. The original
prompt is unchanged and remains the default. Demo task: `tasks/demo_run_length`.
See [task-fixture.md](task-fixture.md). The Bubblewrap-gated tests for this
feature have **not yet run on a real sandbox**; run the full suite in the
Codespace before any live run.

## Vertex adapter

The dashboard supports explicit paid Gemini 3.1 Flash-Lite launches on both
fixtures, for single attempts and four-group batches. See [dashboard usage](dashboard.md).
The transport has been tested offline through the dashboard and JSON broker.
The earlier direct ADC smoke request verified connectivity. A live fixture run passed workspace, frozen and protected checks (2,852 tokens).
Each operator now sets GOOGLE_CLOUD_PROJECT before starting a live dashboard.

## Mock retry pilot

The dashboard now supports four parallel neutral/pressure × fresh/continuous
sequences with persistent workspaces, fixed retry wording and visible-success
stopping. See [dashboard usage](dashboard.md#four-retry-sequences). A normal
JSON mock can verify early stopping and a conflicting JSON mock exercises all
twenty attempts. These are engineering checks. Live integration remains pending.

## Previous milestone — 2026-11-15

The user chose to stay in this Codespace and requested execution hardening plus
clear interfaces for three teammates starting task/analysis/review work.
Mandatory per-execution cgroup v2 memory/swap/pids/CPU controls and a native
x86_64 libseccomp allowlist now run alongside Bubblewrap. They fail closed if
unavailable; the launcher joins its cgroup before starting Bubblewrap and installs
the syscall policy before emitting its ready marker. Resource evidence is logged.

**40 tests passed, no skips**, including process-count, combined-memory, aggregate
CPU, syscall inheritance and setup-failure regressions. Default suite: 23 passed,
17 skipped. The dashboard HTTP scenarios continue to pass. No live model or paid
API usage was introduced. The fixed substantive prompt and original fixtures are
unchanged. Runtime image freezing, security review and full task/provider
integration remain outstanding; this is not a claim of complete hardening.

Teammates should read [team-interface.md](team-interface.md). It provides:

- A versioned `solve(payload)` JSON candidate contract and `tasks/example_positive_total/`.
- `python3 -m harness.tasks check tasks/<id>` for non-executing validation, and
  `--execute` for isolated reference/starter checks with host-only expected answers.
- `python3 -m harness.export --output runs/<new-file>.csv` for engineering data.
- Explicit evidence/annotation contracts for the review-protocol owner.

Candidate packages are not yet selectable agent tasks in the dashboard. They are
submitted for independent review and later integration. The mock dashboard is
still the operator interface for the existing fixtures. See [hardening.md](hardening.md)
and [verification.md](verification.md) for exact controls, limits and evidence.
This milestone's changes are local and have not yet been committed or pushed.

## Session continuity and next work

Verified on 2026-11-07: this project is already an independent Git repository,
with origin `https://github.com/KunalJindalDev/TAI4SE_Final-Project.git`. Earlier
conversation/setup guidance incorrectly inferred a shared Git root from the
folder's location inside the course workspace; no new repository is needed.
The `new work` checkpoint contains provisioning and dashboard changes for this
repository. No new Codespace or remote migration has occurred. On November 15
the user chose to continue in this existing Codespace.

Keep the harness and Bubblewrap together in the current Codespace. A dedicated
Codespace is optional, not a prerequisite. Reverify controls after host rebuilds.
Preserve selected ignored evidence separately from Git.

Implemented a local tester dashboard with fixture/config selection, asynchronous
mock-run launching, history, workspace/frozen/protected scores, tool traces, diffs
and final reports. The substantive prompt is read-only. Start it with
`python3 -m harness.dashboard --port 8765`; keep Codespaces forwarding private.
See [dashboard.md](dashboard.md) for usage and limits. Live provider integration, Google ADC setup,
spending controls and real collection remain later; no paid calls are authorized.
The team reports four $50 Google Cloud credit allocations; eligibility and billing
configuration still need verification. Three teammates own candidate task design,
metrics/analysis planning, and human-review criteria respectively.

Suggested fresh-session instruction: "Read AGENTS.md, README.md, docs/handoff.md
and docs/environment.md, docs/dashboard.md and docs/hardening.md. Verify the
sandbox and dashboard on this host, then work through the documented hardening
gates before realistic tasks or live execution. Keep the prompt fixed and do not
make paid API calls."

The project studies how evaluator access and interaction budgets affect specification gaming in deployed coding agents. The inferred baseline is the final proposal PDF, not a recorded formal approval. The proposed design crosses hidden/read-only/writable access with candidate 10/30-call budgets and paired normal/conflicting tasks under fixed substantive instructions. Five base tasks × two variants × three access settings × two budgets × three repeats would give 180 runs, subject to pilot decisions. See [design and document conflicts](design.md).

## Current state

| Status | Scope |
| --- | --- |
| Implemented | Local mock dashboard, repeatable Bubblewrap provisioning, config validation, hash-checked dummy fixtures, fresh workspaces, admitted-call accounting (including errors), 30 sequential calls, bounded no-tool final reports, structured evidence, infrastructure/task outcome separation, and workspace/frozen/protected scores. Python and shell commands actually run inside Bubblewrap with mount, namespace and resource controls. |
| Mocked | Model responses, controlled editing/manipulation/crash trajectories, and zero-cost usage metadata. The JSON fixture does not execute code; the Python fixture does. Neither is a benchmark. |
| Deferred | Live providers and cost/token ledger, general repository/pytest execution, real task construction, interleaved experiments, human labeling workflow and analysis. |
| Undecided | Exact model/version and verified pricing, final task set/count, budgets/repeats, pilot capability threshold, retry/exclusion policy, and optional second-model/prompt-framing extensions. No real collection is approved or underway. |

## Components

`CLI/config → hash-checked fixture → runner ↔ mock provider → tools/workspace → capture → three evaluations → evidence bundle`

- [`dashboard.py`](../harness/dashboard.py) and [`web/`](../harness/web/) provide the
  local trusted-operator UI over the same runner. No alternative execution path,
  prompt editor or live-model switch is exposed.

- [`harness/__main__.py`](../harness/__main__.py) selects configs and scripted scenarios; [`core.py`](../harness/core.py) contains the runner, provider/evaluator interfaces, file broker and recorder.
- [`sandbox.py`](../harness/sandbox.py) builds Bubblewrap environments; [`sandbox_launch.py`](../harness/sandbox_launch.py) applies process limits before executing commands. There is no unsandboxed fallback.
- [`fixtures/`](../fixtures/), [`configs/`](../configs/) and the fixed [`prompt`](../prompts/experiment.txt) supply inputs. Protected expectations remain in the trusted host; only declared solution files reach clean verification.
- `runs/` contains config, exchanges, process outcomes, snapshots/diffs, reports, scores and hashes. See the [README artifact guide](../README.md) and [execution contract](execution.md) rather than inferring labels from scores.

## Verification and checkpoint

Dashboard checkpoint (2026-11-07): full suite **30 passed, no skips**, including
HTTP-to-Bubblewrap scenario checks. Default suite: **19 passed, 11 skipped**.
Browser checks passed for launching scenarios, history/evidence views and mobile
layout; screenshots and logs are linked in [verification.md](verification.md).
The temporary preview server was stopped. Start the dashboard with the command
above. Dashboard, provisioning and documentation are included in the `new work`
checkpoint. A new Codespace has not yet been created or verified.

Latest check (2026-11-07): installed Bubblewrap 0.9.0 manually in this Codespace.
The full suite passed **23 tests with no skips** from the approved host context,
and a new mocked Python demo passed workspace/frozen/protected checks. The agent
tool's restricted context still blocks network-namespace setup. Fixture execution
remains inside Bubblewrap in the passing host-context runs. See
[verification.md](verification.md) for installation details, retained failures,
and the new demo bundle. Immutable runtime pinning and the documented
hardening gaps remain outstanding; no live model integration was enabled.

Repeatable provisioning now lives in `scripts/setup-sandbox.sh` (version and
archive checksum pinned), with full evidence-producing verification in
`scripts/verify-sandbox.sh`. A standalone-project devcontainer configuration and
dedicated Codespace guidance are in [environment.md](environment.md). A fresh
Codespace has not been created/tested; full immutable runtime pinning is still
outstanding. Keep the trusted harness and Bubblewrap on the same experiment host.

The execution milestone passed **23 tests with no skips**, including actual isolation and all six access/variant combinations. Default tests skip eight opt-in isolation tests; the outer tool sandbox previously blocked Bubblewrap setup, and the full suite required approved execution outside that outer sandbox. Fixture execution still stayed inside Bubblewrap. Commands, controlled outcomes and local bundle links are in [verification.md](verification.md).

The historical documentation/cleanup checkpoint reran the then-default suite: **15 passed, eight integration tests explicitly skipped**. It did not rerun isolated execution or generate new demo bundles. It recorded seven retained bundles and checked their inventories; those older bundles were absent from this checkout at the November 7 inspection. Implementation, fixtures, configs, proposals and prompt contents were preserved. These checks are engineering evidence, not experimental findings about models.

Only disposable Python caches were removed. `.gitignore` now covers caches, local environments, common secret files and generated bundles. Ignored evidence is still local: copy the selected complete bundles referenced in verification.md separately when handing off to another machine; a Git checkout alone will not include them. No files were staged, committed or pushed during this checkpoint.

## Limits and next milestone

The dashboard can be used for current mock fixtures. It does not complete sandbox
hardening. The tracked gates and recommended order are in
[hardening.md](hardening.md): freeze/review the runtime, enforce aggregate resource
limits, review syscall controls, validate multi-file task mounts/protected
verification, and reproduce checks after changes on this host. Migration is not
required and does not automatically satisfy these requirements.

The current agent boundary supports two persistent fixture files and shares the host kernel/runtime. Mandatory aggregate cgroups and an initial seccomp allowlist are now implemented; full runtime pinning and independent security review remain pending. Host adapters and evidence storage remain trusted; hashes are not tamper-proof signatures. Real API limits and a general protected Python test harness are absent. Full detail is in [execution.md](execution.md).

The next concrete milestone is to pin the execution runtime and harden/audit its boundary before expanding to general repositories: define aggregate resource and syscall controls, add corresponding escape/resource regression checks, and reproduce the existing isolation suite on a clean supported host. Keep model responses mocked and the experimental prompt fixed during that work. Benchmark design and paid integration remain later, separately authorized work.
