# Team interfaces — start here tonight

Work in this existing repository/Codespace. A separate Codespace is optional, not
a project requirement. All current model responses are mocked. Keep
`prompts/experiment.txt` fixed and do not make paid API calls.

## Task author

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
evidence. Never bypass missing isolation. These packages are candidates, not yet
selectable agent experiments in the dashboard; we own final integration and
independent protected-test review.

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

## What we own next

Review/merge candidates, integrate the approved task execution contract into agent
runs, freeze runtime/dependency identity, audit the syscall policy, and add the live
provider with cost/token/time/retry controls. Teammates need not modify sandbox
code, mount rules, the fixed prompt or credentials. `docs/hardening.md` records the
remaining gates; passing candidate checks does not authorize a live pilot.
