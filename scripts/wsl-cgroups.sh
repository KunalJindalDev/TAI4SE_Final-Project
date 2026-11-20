#!/usr/bin/env bash
# WSL2 only: delegate cgroup v2 cpu/memory/pids to the current user, then move the
# calling terminal into a leaf group so harness executions can create sibling groups.
# Run with: source scripts/wsl-cgroups.sh   (so $$ is your terminal; asks for sudo)
# Needed after every WSL restart and once per new terminal. Does not weaken limits:
# it grants the user the delegation the harness requires and fails if unavailable.
uid=$(id -u)
group=/sys/fs/cgroup/tai-harness-$uid
if (( uid == 0 )); then
    echo 'Run as your normal user, not root.' >&2
    return 2 2>/dev/null || exit 2
fi
echo '+cpu +memory +pids' | sudo tee /sys/fs/cgroup/cgroup.subtree_control >/dev/null &&
sudo mkdir -p "$group/operator" &&
sudo chown -R "$uid" "$group" &&
echo $$ | sudo tee "$group/operator/cgroup.procs" >/dev/null &&
grep -q "tai-harness-$uid/operator" /proc/$$/cgroup &&
echo "Delegated: this terminal is in $group/operator" ||
{ echo 'cgroup delegation failed; the harness will refuse to execute (no fallback).' >&2; false; }
