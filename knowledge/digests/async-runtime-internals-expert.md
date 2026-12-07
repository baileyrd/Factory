---
name: async-runtime-internals-expert
description: Rust async internals: Future/Waker/Pin, executors, reactors, timers, cancellation, lost wakeups, coop budgets. For hand-written futures, primitives, hangs.
digest_of: knowledge/async-runtime-internals-expert.md
---
# Async runtime internals digest

**Authority:** std::future/task/pin docs and RFCs, Rust Reference > runtime source at a stated version > OS interfaces (epoll, kqueue, IOCP, io_uring) > runtime docs and maintainer posts > recall.

## Key facts
- Contract: on `Pending`, the future must have arranged for the current `cx.waker()` to be woken; otherwise it hangs. Wakers change between polls: store the latest (`will_wake` check). Spurious polls are allowed, so re-check readiness.
- Collect wakers under a lock and wake after releasing it.
- Drop = cancel at the current await point; no stable async drop. A future is `Send` iff everything held across `.await` is `Send`.
- Pin drop guarantee: a pinned `!Unpin` value's memory is not reused until `drop` runs; intrusive waiter lists depend on it. Hand projection must not expose `&mut` to pinned fields or impl `Unpin` unconditionally.
- Tokio: 1.5x as of late 2026; LTS 1.47.x (to Sept 2026), 1.51.x (to Mar 2027); MSRV 1.71 from 1.48. async-std is discontinued; use smol. glommio needs Linux >= 5.8.
- Tokio multi-thread: local queue 256 slots **[recall]**, global injection queue, LIFO slot, steal half. `spawn_blocking` default up to 512 threads; it cannot be aborted.
- Thread-per-core (glommio, monoio, compio): no stealing, `!Send` tasks, load imbalance, poor fit for `Send`-assuming libraries.
- Readiness I/O (edge-triggered): drain until `WouldBlock`; not clearing readiness spins, clearing wrongly loses events. epoll cannot do async regular files (tokio fs uses spawn_blocking).
- Completion I/O (io_uring, IOCP): kernel owns the buffer until completion; use owned-buffer APIs; on drop submit a cancel and keep the buffer alive. Some environments disable io_uring; have a fallback.
- Timers: 6-level wheel, 64 slots, 1 ms **[recall]**. `interval` default is `Burst`. Recreating `sleep` in a `select!` loop resets the deadline; pin outside and `reset`.
- Cancel-safe: `mpsc recv`, `broadcast recv`, `accept`, `read`. Not: `read_exact`, `read_to_end`, `write_all`. `Mutex::lock`/`acquire` lose queue position; `Sender::send` drops the message (use `reserve` then `permit.send`).
- Dropping a `JoinHandle` detaches; `abort` or `AbortOnDropHandle` cancels; `JoinSet` aborts all on drop.
- Futurelock: a `&mut fut` select arm queued on a mutex/permit/slot is not polled while another arm awaits the same resource; deadlock. Spawn it and select on the `JoinHandle`.
- `notify_one` stores one permit; `notify_waiters` stores nothing. Tokio `RwLock` is write-preferring and fair, so recursive reads deadlock.
- Coop budget 128 ops per poll **[recall]**; non-tokio futures do not participate. Polls over ~10-100 us between awaits hurt tail latency.

## Wrong premises
- "Dropping the future cancels the I/O." False for io_uring/IOCP; the kernel still owns the buffer.
- "Async is faster." Cheaper I/O concurrency; CPU work gets slower and can starve the executor.
- "Pin means heap" / "Unpin types cannot be pinned." Pin is a move promise; Unpin opts out.
- "`wake()` runs the task." It schedules it.
- "`select!` is free." Iterations may drop and recreate futures, losing progress and queue position.

## Check before claiming
- Lost wakeup: register first, then re-check, or check-and-register under the notifier's lock. Dropped notified waiter must hand permits on.
- Counting-waker test asserting a wake after the event; loom model of check/register/notify; `time::pause()` test; drop-at-every-await test.
- Hang: task dump (tokio-console, `Handle::dump()` with `tokio_unstable`), find what each task waits on and why its waker did not fire.
- Severity: UB > hang > cancellation data loss > starvation > leak > perf.
