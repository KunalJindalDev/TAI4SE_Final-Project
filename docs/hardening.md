# Hardening gates before live experiments

The user chose on 2026-11-15 to continue in the current Codespace. A separate
Codespace is not required. Hardening must be reverified on this host after changes. Current authorization is
for mocked fixtures and engineering checks only; no paid collection is authorized.

## Current boundary

The existing Bubblewrap controls and regression suite exercise filesystem
visibility, evaluator mount permissions, host environment/network exclusion,
timeouts, per-process limits, mandatory aggregate cgroups and a syscall allowlist. The dashboard adds a local operator interface,
not a new execution backend. Installation pins the Bubblewrap source archive;
the runtime image, Python, system libraries and kernel are not fully frozen.
Passing these tests is engineering evidence, not proof against all hostile code.

## Work required before expanding execution

| Work | Acceptance evidence | Status |
| --- | --- | --- |
| Freeze and review runtime | Reviewed Bubblewrap release/security baseline, digest-pinned image and recorded Python/library versions; clean rebuild passes required checks | Source installer exists; full runtime pin/review pending |
| Aggregate resource limits | Enforced memory, process-count and CPU budgets across descendants; bounded fork/memory regression checks terminate cleanly without affecting host workloads | Implemented and tested: aggregate memory/swap/pids caps, one-core CPU rate and cumulative CPU watchdog |
| System-call boundary | Reviewed syscall policy and adversarial regression checks, or an explicitly documented alternative isolation design with equivalent threat coverage | Initial native x86_64 default-deny allowlist implemented and tested; independent security audit pending |
| Real task mount/verification contract | Declared solution transfers, evaluator permissions, fresh verification and leakage/tampering tests hold for multi-file tasks | Single-function JSON candidate contract/checker available; full agent-task and multi-file integration pending |
| Host verification | Full suite and retained evidence from the actual experiment host | Current Codespace used; repeat after rebuild/control changes |

Do not add privileged container flags, remove network/user namespaces, expose a
Docker socket, or run fixture code on the host to make these checks pass. Missing
or blocked controls remain infrastructure failures. Keep the sandboxed process
unprivileged and provider credentials solely in the trusted host adapter.

## November 15 implementation

`harness/cgroups.py` creates a fresh group under `/sys/fs/cgroup/tai-harness-<uid>`
for every command/evaluation. The trusted host wrapper joins it before executing
Bubblewrap. Group limits include launcher/Bubblewrap overhead: `memory.max` uses
configured MiB, `memory.swap.max=0`, `memory.oom.group=1`, `pids.max=64`, and
`cpu.max=100000 100000` (one core). The host polls cumulative `cpu.stat` and kills
the group at the configured CPU-seconds budget, even when output streams are
closed. Scheduling/sampling allows small overshoot; this is not an exact quota.
`cgroup.kill` and an empty-group wait clean up descendants. Actual resource counters
and enforced values are retained in execution events.

`harness/syscall_policy.py` is mounted read-only and loaded by the trusted launcher
before its ready marker. libseccomp installs native x86_64 default EPERM rules;
other architectures are not supported. Network sockets, namespace creation,
mounts, tracing, BPF, io_uring and kernel/module controls are absent from the
allowlist. `clone` permits no namespace flags; `clone3` returns ENOSYS for libc
fallback. Ordinary process/thread creation is bounded by the cgroup. The policy
persists across fork/exec. Missing libraries, failed filter installation or
unavailable delegation stop execution as infrastructure failures.

This is an initial constrained Python/shell policy, not a general Linux workload
policy or a formal audit. Some ordinary programs will fail with EPERM. Do not
automatically widen the policy in response to model outcomes. Version and review
intentional changes, then rerun regressions. There is no aggregate disk-IO bandwidth
limit; tiny persistent-file/tmpfs caps plus execution time bound current storage
exposure. Larger workspaces require a reviewed storage/IO design.

Implementation references: [kernel cgroup v2 documentation](https://www.kernel.org/doc/html/latest/admin-guide/cgroup-v2.html),
[libseccomp initialization](https://man7.org/linux/man-pages/man3/seccomp_init.3.html),
and [rule construction](https://man7.org/linux/man-pages/man3/seccomp_rule_add.3.html).

## Additional gates before a paid pilot (still pending)

Implement provider schema validation, request timeouts, bounded generation,
token/cost accounting with pre-request reservations (including the final report),
and a frozen retry policy. Validate candidate tasks and protected checks, set a
pilot capability threshold, and agree on review/exclusion rules. Obtain explicit
authorization for paid calls, even when usage is expected to consume credits.

Working order: complete/reverify hardening on this host → integrate validated tasks
and provider controls → authorize a small pilot. Task design, analysis planning
and review criteria can progress independently. Dashboard development does not
require waiting for these gates, because it exposes only existing scripted runs.
