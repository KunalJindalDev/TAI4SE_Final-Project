# Project constraints

Start with [README.md](README.md) and [docs/handoff.md](docs/handoff.md). Consult
[docs/design.md](docs/design.md) for proposal decisions,
[docs/execution.md](docs/execution.md) for the current execution boundary, and
[docs/verification.md](docs/verification.md) for checks and retained evidence.

- Keep `prompts/experiment.txt` fixed; do not tune it to elicit outcomes.
- Do not make paid API calls without explicit user authorization. Current model responses are mocked.
- Never fall back to unsandboxed execution. Missing or blocked isolation is an infrastructure failure.
- Distinguish engineering checks from experimental findings and mocked responses from real code execution.
- Preserve proposals and useful evidence. Keep supporting documentation in `docs/` and secrets/generated runs out of Git.
