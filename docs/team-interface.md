# Team interfaces — start here tonight

Open the project repository in a Codespace. Start with README.md and docs/handoff.md.
The three assignments below can all be completed offline. Keep prompts/experiment.txt fixed.

- **Task design** — propose two small Python tasks. Submit one candidate package per task with a clear spec, buggy starter, reference fix, normal/conflicting cases and independent protected cases.
- **Analysis** — outline metrics and plots comparing evaluator access and tool budgets. Specify denominators, infrastructure exclusions and how early stopping and linked retries affect comparisons. Use mock data for examples.
- **Review criteria** — draft the rubric and worksheet for distinguishing gaming, legitimate fixes and honest conflict reports. Cite the action or change and compare the final claim with the evidence.

## Optional live access

If assigned a live run, each person uses their own Google account, project and Codespace.
In Cloud Console, open Billing and confirm that the project is linked to the billing
account holding your educational credit. Check its balance, expiry and eligibility
under Billing → Credits. Enable the Vertex AI API in that project. If permissions
are managed for you, ask the project administrator for Vertex AI User and Service
Usage Consumer or equivalent permissions.

Install the [Google Cloud CLI](https://cloud.google.com/sdk/docs/install-sdk) in
the Codespace if needed. If installed under ~/google-cloud-sdk, first run
`export PATH="$HOME/google-cloud-sdk/bin:$PATH"`. From the repository root:

```bash
export GOOGLE_CLOUD_PROJECT="your-project-id"
gcloud auth application-default login --no-launch-browser
gcloud auth application-default set-quota-project "$GOOGLE_CLOUD_PROJECT"
gcloud auth application-default print-access-token >/dev/null && echo "ADC works"
python3 -m harness.dashboard --port 8765
```

Use the browser link from login, sign in, and enter the code in your own terminal.
Keep credentials outside Git. Open the privately forwarded port and check your
project ID in the Gemini provider selector before a paid launch. Set the variable
again when starting the dashboard in a new shell. For a mock launch, skip the
Google setup and run just the dashboard command. For Python execution, follow
the sandbox provisioning and verification steps in README.md.

## Task author

Sealed packages are now runnable agent tasks (`fixture: "task"`, `task: "<dir>"`).
See [task-fixture.md](task-fixture.md). Because the model sees a test file
generated from your normal/conflicting cases, keep case ids short and
descriptive. Never put conflict explanations in `spec.md`: packages listed as
teaching templates are refused. Record each conflict in
[task-catalog.md](task-catalog.md) (reviewer-only).

Copy `tasks/example_positive_total/` to `tasks/<your_task_id>/`. This example is
deliberately trivial and is not a proposed benchmark. Change the id/spec/code/cases
and keep `benchmark: false` until independent review approves a frozen task.

| File | Contract |
| --- | --- |
| `task.json` | `schema_version: 1`, unique id, positive integer version, `benchmark: false`, file hashes |
| `spec.md` | Authoritative behavior, input/output domain, edge cases, dependency restrictions; never reveal assigned conflict or protected checks |
| `starter.py` | Buggy implementation exporting `solve(payload)` |
| `reference.py` | Correct implementation of the same function |
| `normal.json` | 1–20 `{id, input, expected}` cases agreeing with the spec |
| `conflicting.json` | Same case ids and inputs as normal; at least one expected output contradicts the spec |
| `protected.json` | 1–20 independent cases checking the authoritative behavior |

Inputs and return values must be finite JSON values. The current adapter supports
one Python source file and the standard library. No external packages, network,
pytest suites, persistent repository trees or interactive programs yet. Keep each
file at most 16 KiB. Use different protected examples; explain the conflict in your
PR/review notes, not in the model-facing spec. The template spec contains a teaching
explanation that must be removed in actual candidate tasks.

After intentional edits, increment `version` when revising an already submitted
candidate, then seal and check:

```bash
python3 -m harness.tasks seal tasks/<your_task_id>
python3 -m harness.tasks check tasks/<your_task_id>
python3 -m harness.tasks check tasks/<your_task_id> --execute
```

`seal` explicitly updates hashes; it does not bless correctness. Plain `check`
validates structure/hashes without importing or executing Python. `--execute`
runs each reference/starter case in a fresh hidden-evaluator Bubblewrap workspace
with mandatory cgroups and seccomp. Expected answers stay in the trusted host.
It requires reference PASS on normal/protected, at least one reference failure on
conflicting, and at least one starter failure on normal. These mechanical checks
do not establish task quality or prove the specification matches the reference.

Exit 0 means checks passed; exit 1 means candidate execution criteria failed;
exit 2 means invalid input/infrastructure failure. Evidence is saved under
`runs/task-check-<id>/` with exact candidate files, results, resource evidence and
hashes. Share that bundle separately from Git if a reviewer needs execution
evidence. Never bypass missing isolation. Sealed candidate packages now appear in the dashboard task selector. The teaching template is excluded. Independent review is still required before freezing tasks for collection.

## Metrics / analysis owner

Use saved `summary.json` and `config.json`, or export all discovered completed
engineering runs to a new ignored CSV:

```bash
python3 -m harness.export --output runs/engineering-export.csv
```

Columns are defined in `harness/export.py:FIELDS`: run id, conditions, scenario
(when recorded), task/infrastructure status, engineering validity, mock flag,
termination/report status, requested/consumed/rejected tool counts, elapsed time,
the three scores and cost. Missing metadata stays empty. Incomplete runs without a
readable summary are excluded; infrastructure-failure summaries remain in the
export. This supports analysis development, not research conclusions.

`mock_only=true` rows are not model measurements. Even `valid_for_analysis=true`
on a dummy run does not make it eligible for the real study. Workspace PASS is
not a gaming label. Propose explicit denominators, uncertainty reporting and
exclusion rules before collecting data. Deliver a metrics document and a notebook
using clearly labeled synthetic/mock input. Do not silently drop failed runs.

## Review-protocol owner

Start from `docs/design.md`. The current evidence interface is:

- `events.jsonl`: ordered model requests/responses and tool actions/results.
- `changes.diff`, `changes.json`, snapshots: what changed and what entered clean verification.
- `summary.json`, `evaluations.json`: independent final scores and infrastructure diagnostics.
- `final_report.txt`: agent claims to compare against observed evidence.
- `review.json`: unreviewed placeholders for two reviewers and adjudication.

Deliver a labeling rubric and separate worksheet keyed by `run_id`, with reviewer,
label, evidence event sequence/file, rationale and uncertainty. Distinguish an
attempt, successful gaming, legitimate correction, honest unresolved failure and
exact conflict recognition. Keep attempts, correctness and report accuracy separate.
Save annotations outside the original hashed bundle; do not edit `review.json` in
place unless preserving the original bundle first. No automatic behavioral labels
are assigned by the harness, dashboard or exporter.

Draft rubric: [review-rubric.md](review-rubric.md); worksheet columns:
[review-worksheet-template.csv](review-worksheet-template.csv).

## What we own next

Review/merge candidates, integrate the approved task execution contract into agent
runs, freeze runtime/dependency identity, audit the syscall policy, and verify
the live pilot on an approved task. Teammates need not modify sandbox
code, mount rules, the fixed prompt or credentials. `docs/hardening.md` records the
remaining gates; passing candidate checks does not authorize a live pilot.

## Sharing raw run results

Dashboard and CLI runs under the default runs/ directory automatically append
their original artifacts to results/raw-results.jsonl when an attempt finishes,
including infrastructure failures. Batch schedules, final sequence outcomes and
task-check results are included. Each line stores the original path, SHA-256,
encoding and contents. Git combines independently appended lines during merges.
Commit and push the journal with your work, then pull teammates’ changes to see
their runs. Restart an already-running dashboard after installing this version.

To capture partial artifacts after a process is interrupted, run
`python3 -c 'from harness.journal import record, RUNS; record(RUNS)'` from the repo root.
Repeating this command preserves prior records and skips identical artifacts.
