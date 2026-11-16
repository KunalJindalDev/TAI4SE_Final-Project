# Repeatable experiment host setup

Continue in the current Codespace (user decision, 2026-11-15), with the trusted
harness and Bubblewrap together. A separate Codespace is optional. Keep unrelated projects and credentials out
of this host. A separate Codespace reduces exposure to the development workspace;
it does not prevent leakage from incorrectly constructed messages or mounts.
Model size and tool/spending budgets are not isolation guarantees.

The trusted harness needs task packages and protected evaluators. The model gets
only the specification, allowed tools and feedback; each Bubblewrap invocation
gets only the declared runtime and fixture mounts. Hidden/protected rules, run
bundles and credentials must remain outside those mounts and provider messages.
Current mock fixtures meet a tiny stdout contract, not a general repository test
contract. A separate remote execution service is not implemented or required.

The hardened backend requires native x86_64 `libseccomp.so.2` (Ubuntu package
`libseccomp2`) and delegated writable cgroup v2 cpu/memory/pids controllers with
`cgroup.kill`. This host exposes delegation to the ordinary codespace user;
the outer agent tool presents it read-only. Execute checks from the approved host
context/ordinary terminal. Other hosts must provide delegation through their
administrator; the harness does not remount system cgroups, run as root or disable
limits. See [hardening details](hardening.md).

## Existing Codespace or compatible Ubuntu host

From this project's root, as a non-root user:

```bash
bash scripts/setup-sandbox.sh
bash scripts/verify-sandbox.sh
```

Setup needs network access and sudo to install host packages/binaries. It pins
Bubblewrap to 0.9.0 and verifies the official archive's SHA-256 before extracting
or building it. This checksum was recorded from the previously tested download;
it is a content pin, not an independent signature verification or security audit.
The version reproduces the existing engineering baseline, not a claim that it is
the latest or appropriate for unrestricted hostile code.

Existing matching non-setuid/non-setgid `/usr/local/bin/bwrap` installations are
reused. To rebuild from the checked archive, use:

```bash
bash scripts/setup-sandbox.sh --rebuild
```

Build files are retained under a fresh `/tmp/tai-bubblewrap.*` directory. Missing
build dependencies are installed through apt; apt/signature/network failures
stop setup. Do not disable signature verification to handle repository errors.
The current course image has previously had an unrelated Yarn signing error;
an administrator must repair that source if it blocks dependency installation.

Verification saves host/runtime identifiers, binary and source hashes, full test
output and status in a fresh ignored `runs/environment-check-*` directory. Only
after the full opt-in suite succeeds does it generate a mocked Python demo bundle.
No real model credentials or API calls are needed. Preserve these directories
separately when transferring evidence; Git does not include them.

Blocked namespace setup is infrastructure failure. Never remove namespace flags
or run fixture code directly to make a check pass. In this session the agent tool's
outer restrictions block network socket setup, whereas approved host-context
execution passes with all fixture commands still inside Bubblewrap. Run from the
ordinary Codespace terminal, or an explicitly approved host context; do not run
the verification suite as root.

## Optional dedicated Codespace configuration

The included `.devcontainer/devcontainer.json` automatically provisions and
verifies the environment on creation. It deliberately requests no privileged
mode, Docker socket, extra repository access or project secrets.

**Verified repository layout:** this folder has its own `.git` directory and its
Git root is `Trustworthy AI/Final Project`. Its origin is
`https://github.com/KunalJindalDev/TAI4SE_Final-Project.git`. It is an independent
repository despite being located inside the course workspace. No additional
repository or file migration is needed. Commit and push the setup changes to
this existing origin, then create a Codespace directly from that repository and
branch. Its root `.devcontainer/devcontainer.json` will be discovered there.
The currently running course Codespace uses the outer course configuration.
Do not transfer `runs/`, local environments or credentials through Git.

Before creating the dedicated Codespace, review repository-scoped Codespaces
secrets and dotfiles so unrelated credentials are not automatically reintroduced.
No repository was created/pushed and no new Codespace was provisioned by adding
these files. Authenticate a future provider only on the trusted host after its
integration and spending controls are ready.

GitHub documents [Codespaces isolation](https://docs.github.com/en/codespaces/reference/security-in-github-codespaces)
and [configuration discovery](https://docs.github.com/en/codespaces/setting-up-your-project-for-codespaces/adding-a-dev-container-configuration/introduction-to-dev-containers).

## What is and is not pinned

The Bubblewrap source/version and build options are fixed. The base image uses
the same `universal:2` tag as the tested course environment, and apt dependencies
follow the host repositories. Neither is immutable: compiler, Python, runtime
libraries, kernel and image can change. This provides repeatable provisioning and
recorded verification, **not a fully pinned runtime image or bit-identical build**.
Test a newly created Codespace before use; existing-host success does not prove
every rebuilt image supports the required namespaces. Freezing an image digest
and runtime dependencies remains a separate milestone before real collection.
