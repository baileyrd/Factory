---
name: async-runtime-migration-expert
description: Moving a Rust workspace between async runtimes or off tokio, compat layers, side runtimes, runtime-agnostic library design and migration order.
digest_of: knowledge/async-runtime-migration-expert.md
---
# Async runtime migration digest
**Authority:** crate source and `Cargo.toml` at the version in use > crate docs and feature flags > compile-and-run probe in the target runtime > maintainer changelogs and issues > recall.

## Key facts
- Migrate for a measured reason (discontinued runtime, measured need for completion I/O, binary size, `no_std`, desktop latency), not folklore. Removing tokio from domain crates is often the highest-value step on its own.
- A side runtime on a dedicated thread is legitimate and often permanent. Tokio usually stays for axum/tonic/hyper-server with sqlx/tokio-postgres/reqwest/aws-sdk.
- async-std is discontinued (last 1.13.2, August 2025); async-std-only features are dead ends. sqlx 0.9 documents `runtime-tokio` and `runtime-async-std`; check for smol support. Versions are **[recall]** unless checked.
- hyper 1.x is runtime-agnostic via `hyper::rt::{Executor, Timer, Read, Write}`; `hyper-util` supplies tokio impls. reqwest needs a tokio context; `reqwest::blocking` spawns a hidden tokio thread.
- tokio-postgres `connect_raw` accepts any tokio-trait stream and `Connection` can be driven on any executor **[recall: confirm at version]**.
- `tokio::sync` primitives do not need the tokio reactor; timers and I/O do. `tokio_util::compat` converts trait shapes only; tokio I/O still needs the tokio reactor.
- Never `block_on` inside a tokio worker (panics); use spawn plus oneshot.
- Dropping a tokio `JoinHandle` detaches; dropping a smol `Task` cancels. Mechanical ports silently cancel fire-and-forget spawns unless `.detach()` is added.
- Libraries: prefer sans-I/O cores, return futures and let callers spawn, inject spawner/timer (hyper pattern). Runtime-selecting features break additivity. Design for owned buffers if completion runtimes may be used (readiness adapts cheaply, reverse needs copies).
- `async fn` in traits is not dyn-compatible and callers cannot add `Send` later; decide the `Send` policy explicitly.
- Order: runtime-free domain crates, ports in an adapter crate, leaf I/O crates, binaries least critical first, then remove the old runtime. Every PR green and revertible; no flag day; transitional feature gates in binaries only.
- Changing a published crate's async signatures, `Send` bounds or exposed I/O types is semver-major and needs approval.
- Review severity: hang or panic (no reactor, nested `block_on`, silently cancelled tasks) > data loss from changed cancellation > unapproved API break > hidden extra runtime on hot path.

## Wrong premises
- "Traits around spawn make us agnostic." I/O types, timers, `Send` bounds and cancellation are where runtimes differ.
- "`async-compat` is zero cost." It runs a background tokio runtime: extra thread and cross-thread wakeups.
- "io_uring will be faster." Only if syscall overhead dominates; measure; it changes buffer ownership in every API.
- "Migrate the workspace in one PR." Unreviewable and unbisectable.
- "Tokio is heavy." Measure features used; `default-features = false` cuts a lot.

## Check before claiming
- `cargo tree -i tokio -e normal,features --workspace` and `rg 'tokio::(spawn|time|net|...)'` to prove where tokio comes from; classify crates (runtime-free, sync-only, timers, spawn, I/O types, public API, macros).
- Probe binary per tokio-only dependency under the target runtime: connect, timeout, cancellation at every await, shutdown, backpressure.
- Dual-runtime test matrix plus a `cargo tree` gate keeping runtime-free crates free; timeouts on every async test.
- Before/after throughput, p99, thread count and context switches (`perf sched`, `pidstat -w`). Post-migration failures: find which reactor a resource is registered with and whether it is driven.
