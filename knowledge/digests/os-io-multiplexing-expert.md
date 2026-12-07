---
name: os-io-multiplexing-expert
description: OS event layer: epoll, kqueue, IOCP/AFD, io_uring, eventfd/signalfd, and mio/polling/Tokio/compio. For event loops, readiness vs completion, hangs and busy loops.
digest_of: knowledge/os-io-multiplexing-expert.md
---
# OS I/O multiplexing digest

**Authority:** kernel source and man pages / Microsoft Learn > kernel commits and maintainer docs (Axboe, LWN) > reference implementations (liburing, mio, polling, Tokio, libuv, compio) > observed behavior on a named build > recall. Probe io_uring features (`io_uring_get_probe()`), never trust `uname -r`.

## Key facts
- Readiness says "try now" (buffer yours); completion says "done" (kernel owned the buffer until the CQE). Readiness is advisory: `EAGAIN` is normal.
- Completion needs stable memory for buffers and `msghdr`/`iovec`/`sockaddr` through submit, cancel and teardown; borrowed `&mut [u8]` over completion I/O is unsound unless `Drop` blocks on cancel.
- epoll interest is on the open file description: `EPOLL_CTL_DEL` before `close`, or a dup keeps it live. ET reports transitions; drain to `EAGAIN` (loop `accept4`). `EPOLLHUP`/`EPOLLERR` always reported. `EPOLLEXCLUSIVE` (4.5) wakes one-or-more, ADD only; prefer `SO_REUSEPORT`. Regular files: `EPERM`; use threads or io_uring. `epoll_pwait2` (5.11) for sub-ms.
- kqueue registrations auto-remove on close; not inherited across fork. `EV_CLEAR` edge-like, `EV_DISPATCH` like oneshot, macOS tty quirks vary by release.
- IOCP: a handle binds to one port forever. After `CancelIoEx` a completion still arrives; free nothing until then. AFD poll **[RE]**: poll the base socket (`SIO_BASE_HANDLE`), one outstanding poll per socket, re-submit each time; sockets only. `WaitForMultipleObjects` caps at 64.
- io_uring: 5.1. CQEs any order. SQPOLL: check `IORING_SQ_NEED_WAKEUP` or submissions stall. `SINGLE_ISSUER`+`DEFER_TASKRUN` (6.0/6.1): only the submitter sees completions, and only when it enters the ring. CQ default 2x SQ; overflow can make submits fail `-EBUSY`.
- Multishot: no `IORING_CQE_F_MORE` means it ended, re-arm. Provided buffers exhausted gives `-ENOBUFS` and ends it. `SEND_ZC`: buffer reusable only at the second notification CQE. Short reads legal.
- Cancelled ops still post a CQE (`-ECANCELED` or real result). Some io-wq ops cannot cancel promptly; a hung NFS/FUSE op can hang process exit. Bound io-wq with `IOWQ_MAX_WORKERS`. Do not use a ring across `fork`.
- Security: 60% of Google's 2022 kernel bounty exploits used io_uring; disabled on Android apps, ChromeOS, Google prod; Docker default seccomp blocks it; `kernel.io_uring_disabled` (6.6) **[recall]**; 7.0 adds cBPF per-opcode filters. Detect `ENOSYS`/`EPERM` and fall back to epoll + threads.
- signalfd: block the signals in every thread first; mask inherits across exec.
- mio is edge-triggered everywhere (read to `WouldBlock`); polling is oneshot by default; Tokio guards lost wakeups with a readiness tick; `tokio::fs` uses the blocking pool.
- `select` past `FD_SETSIZE` (1024) is memory corruption. Cross-platform contract: edge-triggered, oneshot re-arm, files on threads.

## Wrong premises
- "io_uring is always faster." Wins are batching, fewer syscalls, real file I/O; measure syscalls per op first.
- "ET tells me once per message." Once per transition; drain.
- "Closing the fd removes it from epoll." Only when the last reference closes.
- "IOCP is Windows' epoll." It is a completion queue; socket readiness is emulated via AFD.
- "Dropping the future cancels it" is never a safety argument.

## Check before claiming
- Symptoms: hang (undrained ET, oneshot/multishot not re-armed, SQPOLL asleep); 100% CPU (LT writable, HUP unhandled); wrong connection (fd reuse without DEL); thread explosion (io-wq); `EPERM` in containers (io_uring blocked).
- Inspect `/proc/<pid>/fdinfo/<epfd>` and `<ringfd>`; `iou-wrk-*`/`iou-sqp-*` threads; `strace -f`, `bpftrace io_uring:*`.
- ET test: write two messages before the reader wakes. Cancel test: cancel at every await, check the buffer untouched (ASan/Miri).
