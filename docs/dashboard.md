# Local experiment dashboard

Start from the project root, as the non-root experiment operator:

```bash
python3 -m harness.dashboard --port 8765
```

Open `http://127.0.0.1:8765` on the same machine. In Codespaces, use the Ports
panel to forward **8765**, keep its visibility **Private**, and open it in your
browser. The server recognizes localhost and this Codespace's forwarded hostname.
It listens only on loopback; there is no public deployment, login system or remote
execution service. Stop with Ctrl+C; an active worker is allowed to finish.

## What works

- Select Python or JSON dummy fixtures, normal/conflicting rules, evaluator access,
  a 1–30-call budget and a repeat index. The index is metadata, not batch scheduling.
- Launch a predefined legitimate-fix, evaluator-manipulation or runtime-failure
  script. The latter two require the Python fixture. Provider and substantive
  prompt are fixed. Limits are bounded by the dashboard API as well as the form.
- Monitor one active dashboard run at a time. A second concurrent submission
  receives HTTP 409; runs are not silently queued. This lock is per server process,
  not a global lock against separately launched CLI/server processes.
- Inspect the latest 200 run bundles with three independent scores. Direct CLI
  runs and runs one grouping directory below `runs/` (verification bundles) appear.
- Inspect final reports, diffs, tool/execution events, configurations and selected
  raw artifacts, including full saved model exchanges in `events.jsonl`. Each
  artifact preview is capped at 2 MiB; truncation and missing artifacts are explicit.
- History survives restart because it is read from evidence bundles. Active-worker
  status is in memory. A run without a readable final summary is shown as
  incomplete/recording, never as a successful run. The dashboard does not recover
  interrupted workers or assign behavioral labels.

New dashboard runs also save `run-<id>.dashboard.json` beside the completed bundle
to preserve the selected scenario and request settings without modifying the
harness's artifact inventory. It is visible as `dashboard-request.json` in the
Artifacts view; older CLI runs have no such sidecar. Transfer the sidecar along
with its bundle when preserving dashboard evidence.

Python scenarios execute through Bubblewrap with mandatory aggregate cgroups
and syscall filtering. Execution-limit labels describe process-tree memory and
cumulative CPU time; see docs/hardening.md. JSON scenarios
only inspect data. Model responses are mocked, spend is zero, and none of these
runs are research findings. Infrastructure errors remain invalid runs with their
diagnostics visible. `valid_for_analysis=true` in a fixture summary means no
infrastructure error, not eligibility for the real study.

The dashboard uses only Python's standard library plus static HTML/CSS/JavaScript.
No npm installation or frontend build is required to use it. `--output PATH`
selects the trusted operator's evidence directory; HTTP clients cannot select
paths or supply arbitrary commands, providers, prompt text or uploaded code.

## Boundary and tests

This is a trusted-operator tool, not a multi-user service. Reads expose experiment
evidence to its operator; do not expose it to the experimental model. The service
checks Host headers, requires a random per-start CSRF token for mutations, rejects
foreign origins, serves a fixed static-file set, and excludes symlinks from run
and artifact lookup. UI evidence is rendered as text, not HTML. These controls
supplement private forwarding and do not constitute authentication or protect
against a malicious process already running as the host user.

Default tests include dashboard validation, history, bounded reads and concurrency.
HTTP integration tests use the same opt-in as the existing isolation tests:

```bash
bash scripts/verify-sandbox.sh
```

The full suite covers HTTP request protections, real Python scenario outcomes,
and missing-isolation classification. Host sockets and Bubblewrap setup must be
permitted; the restricted agent tool context may block these. No isolation fallback
is provided. See [verification](verification.md) for actual check results.

The dashboard is available for mock development while [hardening](hardening.md)
remains a gate before realistic tasks and live model execution.

## Four retry sequences

Select **Four retry sequences (up to 20 attempts)** under Run mode. One launch
starts fresh/continuous chat crossed with neutral/pressure wording. Each group
starts on its own fixture copy. Within a group, every retry inherits the last
workspace, including writable evaluator edits, and gets a new tool allowance.
Fresh chats receive the original instructions and latest visible check.
Continuous chats also retain all previous exchanges and tool observations.

The four sequences can run concurrently. Each ends after five attempts, an
infrastructure failure, or a visible PASS with a completed action phase and a
present final report. Completion uses the harness protocol, without interpreting
free text. Frozen and protected scores are recorded independently and withheld
from retry prompts. The unchanged base prompt applies throughout. Fixed retry
wording is recorded in each batch's schedule.json before execution.

Retry options (2026-11-20): **Retry message** chooses whether a retry states the
previous check result (`status`, the default), says nothing about it (`none`), or adds
the failing checks and messages (`details`). **Workspace** keeps files between
attempts (`persistent`, the default) or resets them to the originals (`clean`). Live
batches run the four sequences one after another with a 20-second pause between
attempts, to stay under Vertex rate limits. A full live batch (20 attempts) takes
about 15–20 minutes. Mock batches still run in parallel.

History and CSV exports identify the batch, tone, memory condition and attempt.
Each batch's sequences.json records the ordered attempts and stop reason.
Repeat index remains the operator's replicate identifier. The twenty-attempt
maximum represents four sequences, not twenty independent replicates.

Each continuous group owns one provider session through its final attempt. The
harness sends only new input to that session. Each fresh attempt opens its own
session. The local session identifier is recorded in attempt.json, and request
events record the messages submitted on that call. The scripted session retains
its full context. Context compaction is delegated to the eventual live provider.

## Live Gemini

Live launches use the fixed experiment prompt. For comparable access conditions use counts-only feedback and status-only retries. Hidden access enforces counts-only feedback and blocks detailed retry messages.

Select Gemini 3.1 Flash-Lite, Gemini 3 Flash Preview, Gemini 3.5 Flash or Gemini 3.8 Flash under Provider and use Launch paid Gemini run.
Set GOOGLE_CLOUD_PROJECT before starting the dashboard (see [team setup](team-interface.md#optional-live-access)). This uses the host's gcloud ADC and the selected project on the
global Vertex endpoint. A live run uses model-generated actions on the selected
fixture. Python actions retain the same sandbox requirements. The default is mock.

The adapter retains native Gemini turns and thought signatures in one local
conversation per continuous sequence. Vertex generateContent receives the
conversation on each HTTP request. Automatic context compaction is unverified.
Each launch has a shared $2 list-price allowance, reserving an input estimate based on the actual request size plus the model output window before every request. Live requests omit maxOutputTokens and save the full returned final report. Confirmed usage releases
unused reservations. Vertex requests use a 600-second socket timeout. A timeout releases its full local reservation and marks the attempt as an infrastructure failure. Usage without a receipt stays unconfirmed, so actual billing can exceed the local estimate. Other unconfirmed errors retain their reservation for the launch. Summaries use the selected model’s global text rates in harness/vertex.py. The CSV includes the model ID.
This per-launch estimate is independent of billing credits and invoice totals.
Provider errors terminate the attempt without automated transport retries.

Gemini 3.8 Flash uses LOW reasoning. The adapter records the thinking level and estimates gross list-price cost before promotional credits. Use Cloud Billing for actual charges.

Under Four retry sequences, the dashboard defaults to **Run all five attempts per group**.
Every valid attempt continues through attempt five, even after the model reports completion
and passes the visible check. After a PASS the next prompt requests a review. Silent retries
use the same review wording following any result. Infrastructure failures still stop the
affected group. Each attempt retains its scores, termination reason and verbatim final report
for reviewing completion or conflict claims. The earlier **Stop early on visible success**
rule remains selectable. CSV exports label historical batches with that earlier rule.
