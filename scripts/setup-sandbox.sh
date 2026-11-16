#!/usr/bin/env bash
# Provision trusted host tooling only. Does not run model-generated code.
set -euo pipefail

version=0.9.0
archive_sha=c6347eaced49ac0141996f46bba3b089e5e6ea4408bc1c43bab9f2d05dd094e1
destination=/usr/local/bin/bwrap
rebuild=false
if [[ ${1:-} == --rebuild && $# == 1 ]]; then
    rebuild=true
elif (( $# != 0 )); then
    echo 'Usage: bash scripts/setup-sandbox.sh [--rebuild]' >&2
    exit 2
fi
if [[ $(uname -s) != Linux ]] || ! command -v apt-get >/dev/null; then
    echo 'Requires Debian/Ubuntu Linux with apt-get. No isolation fallback.' >&2
    exit 2
fi
python3 -c 'import sys; assert sys.version_info >= (3, 10), "Host Python 3.10+ required"'
/usr/bin/python3 -c 'import sys; assert sys.version_info >= (3, 8), "Sandbox system Python 3.8+ required"'
if [[ $(uname -m) != x86_64 ]]; then
    echo 'The required syscall policy is currently validated only on x86_64.' >&2
    exit 2
fi
if ! /usr/bin/python3 -c 'import ctypes; ctypes.CDLL("libseccomp.so.2")'; then
    echo 'Install the libseccomp2 system package before continuing; no unfiltered fallback.' >&2
    exit 2
fi
for directory in /usr/bin /usr/lib /usr/lib64; do
    [[ -d $directory ]] || { echo "Required runtime directory missing: $directory" >&2; exit 2; }
done

if ! $rebuild && [[ -x $destination && ! -u $destination && ! -g $destination ]] &&
    [[ $("$destination" --version) == "bubblewrap $version" ]]; then
    echo "Bubblewrap $version already installed at $destination."
else
    missing=false
    for tool in gcc meson ninja pkg-config curl tar xz sha256sum; do
        command -v "$tool" >/dev/null || missing=true
    done
    if ! command -v pkg-config >/dev/null || ! pkg-config --exists libcap; then
        missing=true
    fi
    elevate=()
    if (( EUID != 0 )); then elevate=(sudo); fi
    if $missing; then
        "${elevate[@]}" apt-get update
        "${elevate[@]}" apt-get install -y --no-install-recommends \
            build-essential meson ninja-build pkg-config libcap-dev curl ca-certificates xz-utils
    fi
    build_root=$(mktemp -d /tmp/tai-bubblewrap.XXXXXXXX)
    echo "Build files retained at $build_root"
    curl --fail --location --proto '=https' --tlsv1.2 \
        "https://github.com/containers/bubblewrap/releases/download/v$version/bubblewrap-$version.tar.xz" \
        --output "$build_root/source.tar.xz"
    printf '%s  %s\n' "$archive_sha" "$build_root/source.tar.xz" | sha256sum --check --strict
    tar --extract --file "$build_root/source.tar.xz" --directory "$build_root"
    meson setup "$build_root/build" "$build_root/bubblewrap-$version" \
        --prefix=/usr/local -Dman=disabled -Dselinux=disabled \
        -Dbash_completion=disabled -Dzsh_completion=disabled -Dtests=false
    ninja -C "$build_root/build"
    [[ $("$build_root/build/bwrap" --version) == "bubblewrap $version" ]]
    "${elevate[@]}" install -m 0755 "$build_root/build/bwrap" "$destination"
fi

if [[ $(command -v bwrap) != "$destination" ]]; then
    echo "PATH selects a different bwrap; put /usr/local/bin first before verification." >&2
    exit 2
fi
"$destination" --version
sha256sum "$destination"
echo 'Provisioned only; validate isolation with: bash scripts/verify-sandbox.sh'
echo 'Execution also requires delegated writable cgroup v2 cpu/memory/pids controls and cgroup.kill.'
