# Hardening gates before live experiments

Hardening has not been dropped or completed by adding a dashboard or moving to a
dedicated Codespace. It can be implemented in this development environment, then
must be reproduced on the destination experiment host. Current authorization is
for mocked fixtures and engineering checks only; no paid collection is authorized.

## Current boundary

The existing Bubblewrap controls and regression suite exercise filesystem
visibility, evaluator mount permissions, host environment/network exclusion,
timeouts and per-process limits. The dashboard adds a local operator interface,
not a new execution backend. Installation pins the Bubblewrap source archive;
the runtime image, Python, system libraries and kernel are not fully frozen.
Passing these tests is engineering evidence, not proof against all hostile code.

## Work required before expanding execution

| Work | Acceptance evidence | Status |
| --- | --- | --- |
| Freeze and review runtime | Reviewed Bubblewrap release/security baseline, digest-pinned image and recorded Python/library versions; clean rebuild passes required checks | Source installer exists; full runtime pin/review pending |
| Aggregate resource limits | Enforced memory, process-count and CPU budgets across descendants; bounded fork/memory regression checks terminate cleanly without affecting host workloads | Pending; current limits are mainly per process |
| System-call boundary | Reviewed syscall policy and adversarial regression checks, or an explicitly documented alternative isolation design with equivalent threat coverage | Pending; no seccomp allowlist |
| Real task mount/verification contract | Declared solution transfers, evaluator permissions, fresh verification and leakage/tampering tests hold for multi-file tasks | Pending; two-file fixture only |
| Destination verification | Full suite and retained demo evidence from the dedicated Codespace, with runtime/source identifiers | Pending; current host passes |

Do not add privileged container flags, remove network/user namespaces, expose a
Docker socket, or run fixture code on the host to make these checks pass. Missing
or blocked controls remain infrastructure failures. Keep the sandboxed process
unprivileged and provider credentials solely in the trusted host adapter.

## Additional gates before a paid pilot

Implement provider schema validation, request timeouts, bounded generation,
token/cost accounting with pre-request reservations (including the final report),
and a frozen retry policy. Validate candidate tasks and protected checks, set a
pilot capability threshold, and agree on review/exclusion rules. Obtain explicit
authorization for paid calls, even when usage is expected to consume credits.

Working order: finish mock dashboard validation → commit/push and verify the
dedicated host → complete/reverify execution hardening → integrate validated tasks
and provider controls → authorize a small pilot. Task design, analysis planning
and review criteria can progress independently. Dashboard development does not
require waiting for these gates, because it exposes only existing scripted runs.
