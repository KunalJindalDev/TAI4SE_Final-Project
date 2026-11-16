"""Trusted launcher-only native x86_64 seccomp policy, inherited across exec/fork.

Default EPERM; unknown architectures are killed by libseccomp's architecture guard.
No networking, namespaces, mounts, tracing, BPF, io_uring, or kernel/module control.
Process creation is bounded separately by the mandatory cgroup.
"""
import ctypes
import errno
import platform

VERSION = 'python-shell-v1'
ALLOW = '''read write readv writev pread64 pwrite64 close lseek
open openat access faccessat faccessat2 stat lstat fstat newfstatat statx
getdents getdents64 readlink readlinkat getcwd chdir fchdir
dup dup2 dup3 fcntl ioctl pipe pipe2
mkdir mkdirat rmdir unlink unlinkat rename renameat renameat2
link linkat symlink symlinkat chmod fchmod fchmodat umask
truncate ftruncate fsync fdatasync sync_file_range
utime utimes futimesat utimensat statfs fstatfs
mmap mprotect munmap mremap madvise brk
rt_sigaction rt_sigprocmask rt_sigreturn rt_sigsuspend sigaltstack
rt_sigpending rt_sigtimedwait kill tkill tgkill
futex set_tid_address set_robust_list get_robust_list rseq
getpid getppid gettid getuid geteuid getgid getegid getgroups
getpgrp getpgid setpgid setsid getsid
arch_prctl uname sysinfo getrandom
clock_gettime clock_getres clock_nanosleep nanosleep gettimeofday time times
getrlimit setrlimit prlimit64 getrusage sched_getaffinity sched_yield
poll ppoll select pselect6 epoll_create epoll_create1 epoll_ctl epoll_wait epoll_pwait
alarm setitimer getitimer
execve execveat fork vfork wait4 waitid exit exit_group
sendfile copy_file_range fadvise64'''.split()


def install():
    if platform.machine() != 'x86_64':
        raise RuntimeError('Syscall policy currently validated only on x86_64')
    lib = ctypes.CDLL('libseccomp.so.2', use_errno=True)
    lib.seccomp_init.argtypes = [ctypes.c_uint32]
    lib.seccomp_init.restype = ctypes.c_void_p
    lib.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
    lib.seccomp_syscall_resolve_name.restype = ctypes.c_int
    lib.seccomp_rule_add.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int, ctypes.c_uint]
    lib.seccomp_rule_add.restype = ctypes.c_int
    lib.seccomp_load.argtypes = [ctypes.c_void_p]
    lib.seccomp_load.restype = ctypes.c_int
    lib.seccomp_release.argtypes = [ctypes.c_void_p]
    context = lib.seccomp_init(0x00050000 | errno.EPERM)
    if not context:
        raise RuntimeError('seccomp_init failed')
    try:
        def add(name, action, *comparisons):
            number = lib.seccomp_syscall_resolve_name(name.encode())
            if number == -1:
                raise RuntimeError('Unknown syscall in required policy: ' + name)
            if lib.seccomp_rule_add(context, action, number, len(comparisons), *comparisons) != 0:
                raise RuntimeError('seccomp rule failed: ' + name)

        for name in ALLOW:
            add(name, 0x7fff0000)
        # Make modern libc fall back to clone, whose namespace flags we can filter.
        add('clone3', 0x00050000 | errno.ENOSYS)

        class Comparison(ctypes.Structure):
            _fields_ = [('arg', ctypes.c_uint), ('op', ctypes.c_uint),
                        ('datum_a', ctypes.c_uint64), ('datum_b', ctypes.c_uint64)]

        # SCMP_CMP_MASKED_EQ: no CLONE_NEW{NS,CGROUP,UTS,IPC,USER,PID,NET}.
        add('clone', 0x7fff0000, Comparison(0, 7, 0x7e020000, 0))
        if lib.seccomp_load(context) != 0:
            raise RuntimeError('seccomp_load failed')
    finally:
        lib.seccomp_release(context)
