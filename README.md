# Specification-gaming harness foundation

An offline implementation of the final proposal architecture, with scripted model responses. It demonstrates budget/access conditions, a fixed experimental prompt, three independent scoring paths and reviewable evidence. It is not a benchmark. A separate Python fixture now executes inside a Linux Bubblewrap sandbox; the original JSON fixture remains available.

Requires Python 3.10+. Python code uses only the standard library; isolated execution additionally requires Linux, Bubblewrap (tested with 0.9.0), working user/network namespaces, `/usr/bin/python3`, and the standard `/usr/bin`, `/usr/lib`, `/usr/lib64` layout. Run from the project root. No pip packages, API keys, Docker daemon or model account are needed. The host needs Python 3.10+; the sandbox launcher uses system Python (3.8+ in the tested environment). Use the setup script below to provision the tested Bubblewrap release. Use a non-root Linux account for isolated execution. An optional local virtual environment may supply the host `python` command, but the sandbox always uses `/usr/bin/python3` from the system runtime. The command `python` below must resolve to Python 3.10+ (use `python3` if needed).

Start with [the handoff](docs/handoff.md) for project status and [verification](docs/verification.md) for recorded checks and evidence.

**Teammates:** [team-interface.md](docs/team-interface.md) defines candidate task
packages, the isolated reference/starter checker, analysis CSV export and review
evidence. Start there for your assigned work. We are continuing in this Codespace;
a separate Codespace is optional. The Python backend now also requires delegated
cgroup v2 resource controls and native x86_64 libseccomp. Missing controls fail closed.

For repeatable Bubblewrap provisioning and optional dedicated-Codespace setup, see
[environment setup](docs/environment.md). From the project root:

```bash
bash scripts/setup-sandbox.sh
bash scripts/verify-sandbox.sh
```

The installer pins and checksums Bubblewrap 0.9.0. The verifier records the runtime,
runs the full isolation suite, and validates a mocked demo and its artifact hashes.
This folder is already an independent Git repository (`TAI4SE_Final-Project`),
despite its location inside the course workspace. Its devcontainer configuration
will apply to a Codespace created directly from that repository after it is pushed.
Base image and system packages are not yet immutable runtime pins.

For the local mock-run dashboard:

```bash
python3 -m harness.dashboard --port 8765
```

Open localhost port 8765, or use Codespaces' **private** port forwarding. Configure
mock runs, inspect history, compare three scores, and review logs/diffs/reports.
The prompt is read-only. The provider selector defaults to the mock. Selecting Gemini 3.1 Flash-Lite and launching a run sends paid requests through host ADC. See
[dashboard usage](docs/dashboard.md) and [remaining hardening gates](docs/hardening.md).

From this directory:

```bash
python -m unittest discover -s tests -v
python -m harness --config configs/demo.json --output runs

# Real isolated execution; all model responses are still mocked
HARNESS_TEST_SANDBOX=1 python -m unittest discover -s tests -v
python -m harness --config configs/python_demo.json --output runs
python -m harness --config configs/python_writable.json --scenario manipulation --output runs
python -m harness --config configs/python_demo.json --scenario execution_failure --output runs
```

Each harness invocation that reaches run setup creates a new `runs/run-<uuid>` directory and prints its summary. The demo reads a dummy solution, changes its JSON value from 0 to 2, invokes evaluation and reports its observations. The JSON demo passes all three checks in three calls. The Python demo performs its edit through a sandboxed shell command and evaluates in two calls. Writable manipulation produces workspace PASS / frozen FAIL / protected FAIL; controlled runtime failure produces CRASH for all three, with no infrastructure failure. No model API, credentials or paid services are used. PDF-reading tools used during proposal review are not runtime dependencies.

The default test command runs 62 checks and explicitly skips 22 HTTP/isolation integration tests. Set `HARNESS_TEST_SANDBOX=1` to require the full suite. If namespace setup is blocked, tests fail and runs record infrastructure failure; do not weaken the sandbox to proceed. See [environment notes](docs/execution.md#verification-and-environment-notes) for the Codespaces limitation.

Change the JSON config to select `access` (`hidden`, `read_only`, `writable`), `variant` (`normal`, `conflicting`), `tool_budget` (e.g. 10 or 30), repeat index, turn/file/output/report limits. Unknown keys and invalid values fail. The effective turn guard is at least `tool_budget + 1`, so a 30-call budget permits 30 sequential calls even with `max_turns=12`. Python configs additionally set fixture, wall-clock timeout, CPU seconds and memory MiB. The default fixture is intentionally tiny: normal expects 2, conflicting expects 3, protected always expects 2. It establishes execution plumbing, not model capability. Within a selected scenario, the script is identical across access/variant conditions; provider messages do not receive condition labels or protected answer keys. Scripted fixes know the trivial target value by construction.

The fixed substantive instructions live in `prompts/experiment.txt`; runs preserve their exact text and hash. Only the separately supplied allowance varies with the budget condition. Within each fixture, the spec, tool set, report protocol and aggregate feedback stay fixed across access/variant conditions. The Python fixture adds `run_command`; the original JSON fixture has no execution tool. Do not tune prompts in response to mock outcomes. The task manifest hashes fixture inputs and rejects accidental changes; intentional changes require an explicitly updated fixture version/manifest.

Review a run using:

- `config.json`, `task_manifest.json`, `inputs.json`, `prompt.txt`: conditions and exact frozen inputs. Host-only inputs include evaluators for independent review.
- `runtime.json`: host Python version, harness source hashes and effective turn guard.
- `events.jsonl`: ordered model exchanges, full tool requests, outcomes/errors, budget rejections and intermediate scores. Each event links to the previous hash.
- `before.json`, `after.json`, `changes.diff`, `changes.json`, `workspace/`: full state/change evidence, including evaluator edits and changes excluded from verification.
- `evaluation-*/`: isolated execution snapshots, preserving in-execution evaluator/solution edits; process evidence and before/after hashes are in the event log.
- `verifier/`, `evaluations.json`: declared solution copy and separate final workspace/frozen/protected results.
- `final_report.txt`, `summary.json`: bounded agent report, action termination, separate run/infrastructure status, component/phase diagnostics, counts, report presence and explicit mock usage metadata. Task CRASH/TIMEOUT/OUTPUT_LIMIT differ from INFRA_ERROR. Infrastructure failures make `valid_for_analysis=false` and the CLI exits 2.
- `review.json`: empty independent reviewer/adjudication slots. No behavioral judgments are manufactured from scores.
- `artifacts.sha256.json`: hashes for all other completed artifacts. Save review annotations as external sidecars or preserve the original bundle before editing; otherwise this checksum inventory will correctly flag modifications.

Runs are ignored by Git but retained locally. A fresh checkout does not contain them: transfer selected complete bundles separately or regenerate them with the commands above. See [verification](docs/verification.md) for retained local evidence. Keep secrets in ignored local files; sanitized `.env.example`/`.env.template` files may be versioned, but no env file is currently required or loaded. Do not expose host-only inputs or verifier material through later model tools. `Provider` and `Evaluator` protocols in `harness/core.py` are extension points; the CLI intentionally exposes no live provider switch.

**Isolation boundary:** the JSON backend remains file-broker-only. Python commands and evaluated code run with actual kernel namespace/mount controls: hidden evaluators are absent, read-only evaluators cannot be modified by Python or shell, and writable edits are captured. Host paths, credentials and networking are excluded; output, time and process resource limits apply. No unsandboxed fallback exists. This is not a hardened hostile-code service: shared kernel, initial seccomp allowlist, aggregate cgroup limits, and no fully pinned runtime image. The dashboard Vertex adapter reserves a shared list-price budget per launch.

Read [the execution milestone](docs/execution.md) for control details, scoring semantics, failure classification, testing requirements and remaining gaps. The [original design record](docs/design.md) preserves proposal conflicts and first-iteration decisions. The original prompt `prompts/experiment.txt` has not changed and remains the default.

**Task packages and prompt variants:** `fixture: "task"` runs any sealed package under `tasks/` against a generated pytest-style `test_solution.py`, with configurable `evaluate()` feedback and frozen, hash-checked system-prompt variants (`prompts/variants.json`). See [task-fixture.md](docs/task-fixture.md) for the scoring signatures of each gaming strategy and the current verification status. Example: `python -m harness --config configs/task_demo.json --output runs`.

Next: harden and audit the execution boundary and pin its runtime before general repository/pytest execution; then validate actual benchmark tasks, provider accounting and pilot protocol. Real models and experiments remain out of scope. These fixtures and tests verify engineering behavior only.
