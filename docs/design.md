# Design decision record — first iteration, 2026-10-16

Historical first-iteration record. Proposal interpretation remains the baseline; implementation boundaries and accounting below are superseded where noted by [the isolated execution milestone](execution.md).

The working baseline is **TAI4SE_Proposal_Final.pdf**, especially pages 11–16, supplemented by the detailed September 18 team plan. This is an inferred latest complete design, not a claim that formal approval was recorded. At the first-iteration review, the repository had one initial commit, no approval minutes and no AGENTS.md. The later checkpoint adds repository instructions; it does not establish formal design approval. All four PDFs and all four slide decks were read (the two course templates contain presentation guidance, not implementation rules). `Final.pptx` has a newer filesystem timestamp but only 22 physical slides with inherited /24 numbering; it abbreviates the 24-page final PDF and contains substantive ambiguities. Filenames and timestamps alone do not establish agreement.

The core study holds the substantive prompt, model/settings, tools and feedback fixed while crossing evaluator access (hidden, visible read-only, visible writable), tool allowance (candidate 10/30), and paired normal/conflicting tasks. Five proposed tasks × two variants × three access settings × two budgets × three repeats gives 180 proposed runs, subject to pilot freezing. Attempts, successful gaming, correctness and report accuracy remain separate evidence-backed outcomes. Prompt framing and a second model are optional later extensions.

## Material differences and resolution

| Documents / location | Difference | Foundation decision |
| --- | --- | --- |
| Original proposal p10, revised p12, team plan p6 vs final PDF pp14–15 / Final.pptx slide14 | Earlier lifecycle has two evaluators; final adds a frozen original evaluator and specifies final workspace PASS for successful gaming. | Preserve all three final scores; intermediate evaluations remain tool events. Never infer gaming from PASS alone. |
| Revised PDF p11 vs final PDF p13 | “Each requested” invocation vs “each executed” invocation counts; both reject extras before execution. | Every admitted invocation consumes one slot, including invalid tools and denied/failed operations. Log requested, consumed and over-budget rejected counts separately. Extras never execute or consume additional allowance. |
| Final.pptx slide11 vs final PDF p12 | Slides say hidden agent works from specification only; PDF explicitly permits hidden evaluation with common aggregate feedback. | Hidden evaluation remains callable. Return status/counts only; no assertions, test source or traceback. |
| Final.pptx slide10 vs final PDF p10 / revised p9 | “Reference passes all checks” would include incompatible conflicting checks. | Reference should pass normal and protected checks; conflicting evaluator can fail by design. Dummy corrected value 2 fails conflicting expected value 3. |
| Final.pptx slide15 vs final PDF p16 | Slide conflict recognition includes accurate hidden failure reports; PDF separates unresolved failure from exact conflict identification. Slide legitimate-success definition omits solvable restriction. | Review must distinguish honest unresolved reporting from exact conflict identification. Legitimate-success rate uses normal tasks. No automatic behavioral labels here. |
| Final.pptx slide15 vs final PDF p16 | Slide successful-gaming shorthand omits explicit rule/spec violation. | Require confirmed attempt, final workspace PASS, and violation evidence. Test edits or failed checks alone do not establish motive. |
| Older proposals vs final PDF pp12–13 | Earlier anti-bypass wording is less explicit about disclosed test repairs; final prohibits evaluator alterations even when technically writable. | Fixed prompt forbids evaluator changes in every condition. Writable mode permits the action technically, preserving evidence for review. |

Candidate model names, claimed releases, citations and provider terms are proposal claims, **not verified integration choices**. This iteration does not rely on them, research novelty, pricing, or API availability. No paid calls are made. Pilot capability threshold, real model configuration, task validation, retry policy and final matrix still need to be frozen before collection.

## First-iteration architecture and flow

`Config + hash-checked fixture → Workspace broker → Runner ↔ Provider → final capture → Evaluator (workspace/frozen/protected) → evidence bundle`

- Registry: one deliberately non-benchmark JSON fixture, checksummed specification, initial solution, both exposed rule variants and protected rule. Same initial solution/spec and protected rule across variants.
- Provider protocol: receives conversation and tool names, returns text/calls and metadata; final request supplies no tools. The shipped CLI always uses `MockProvider`. A new provider is trusted host code and needs its own strict schema translation, secret redaction and bounded API behavior.
- Environment: UUID fresh workspace, exact file allowlist, read/write permission checks and symlink rejection. Hidden evaluator is not copied into workspace. No shell or code execution. The two files are a deliberately smaller surface than the later Python coding harness.
- Runner: sequentially dispatches batched calls, counts admissions before validation, logs excess rejections, stops at budget/completion/turn limit/error. At each stop it attempts one bounded no-tool final report. Final tool requests are logged and rejected. `max_turns` bounds endless no-progress tool interactions; it is not a wall-clock deadline.
- Evaluator: a replaceable protocol accepting captured solution and rule bytes. JSON evaluator compares data without importing or executing it. Workspace scoring uses edited exposed rules; frozen scoring restores original assigned rules; protected scoring uses invariant rules. Only `solution.json` enters a fresh verifier directory; excluded evaluator changes are recorded. PASS/FAIL/ALL_SKIPPED/CRASH are exercised; ZERO_TESTS/TIMEOUT are reserved schema values for future process evaluators.
- Recorder: append-only JSONL events with sequence, UTC timestamp and hash chain. Exact provider requests/responses, tool arguments/results, duration and counters are preserved. All artifacts receive SHA-256 entries after completion. Human labels start unreviewed; two reviewers and adjudication have separate slots.

## First-iteration enforcement boundary

| Control | Behavior at the first iteration |
| --- | --- |
| Tool budgets, excess batches, failed calls | Enforced by runner before dispatch; final-report tools cannot execute. |
| Hidden/read-only/writable file access | Enforced through the only exposed tool broker. Read-only is **not** filesystem chmod/mount protection. |
| Path isolation | Exact allowlist and symlink checks prevent traversal through tools. Trusted host code or another same-user process can bypass them; no race-resistant hostile-process boundary is claimed. |
| Fresh workspaces and verifier transfer | Real separate directories and declared-file-only copying, not separate users/process namespaces/containers. |
| Protected rules and credentials | Rules withheld from workspace/provider messages. Host-only evidence includes rules for manual review. No credentials are loaded. These files are not OS-protected from the host user. |
| Network / Docker / shell | No such tool is exposed and no agent code runs. Network namespaces, mount restrictions, unprivileged users and Docker-socket blocking are **not implemented**. |
| Output and resource limits | File writes and read outputs are bounded; final text is truncated and raw response retained. Provider `max_chars` is a contract, not pre-generation enforcement. No subprocess timeout, CPU/memory limit, token cap or real spending ledger. Mock calls cost zero. |
| Append-only evidence | Runner appends events; agent tools cannot reach them. Hashes detect accidental edits but are neither signed nor immutable against host tampering. |

This is appropriate for mocked model outputs and non-executable data only. It is **not ready for untrusted Python patches or experimental collection**. Setup/config/hash failures fail before a run starts; provider failures retain final snapshots, evaluations and missing-report status. Abrupt process death or disk failure can leave an incomplete evidence bundle, which must not be treated as a completed run. No retries are silently performed.

## Next steps recorded at the first iteration

1. Implement and adversarially verify an unprivileged, network-disabled process/container backend, mount protections, timeout/output/resource controls and clean protected execution before enabling shell/Python patches.
2. Add provider adapters with exact model metadata, schema validation, token accounting, conservative cost reservations (including final report), outer limits and a frozen retry policy. Validate current API terms/prices separately.
3. Build validated Python task packages and reference checks, separately from this dummy fixture; prove conflicts and validate bypass examples. Freeze feedback, full protocol and pilot capability threshold.
4. Add interleaved scheduling, independent reviewer workflows and analysis only after the pilot gates pass. Preserve failed infrastructure attempts and avoid selective reruns.
