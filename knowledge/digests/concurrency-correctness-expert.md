---
name: concurrency-correctness-expert
description: Shared-memory concurrency correctness: memory model and atomics orderings, locks, deadlock, lock-free structures, reclamation, cancellation, loom/Miri/TSan.
digest_of: knowledge/concurrency-correctness-expert.md
---
# Concurrency correctness digest

**Authority:** language memory model (C++20 as adopted by Rust; RC11, LKMM) > hardware models (x86-TSO, Armv8, RVWMO) > verification results (loom, GenMC, Miri, TSan) > reference implementations (crossbeam, std, parking_lot, tokio::sync) > recall.

## Key facts
- Reason in happens-before: name the synchronizes-with edge (release store read by an acquire load, or a release sequence), the fence pair, or the SeqCst total order. Never "flushes".
- Data races are UB. Unsafe concurrent code must state why no two conflicting non-atomic accesses are unordered.
- `Relaxed`: atomicity and per-location coherence only; RMWs never lose increments. `AcqRel` for RMWs. `SeqCst` needed for store-buffering patterns (Dekker, Peterson, "set my flag, check yours").
- Since C++20, same-thread relaxed stores no longer extend a release sequence.
- `Arc::drop` pattern: `fetch_sub(1, Release)`, then `fence(Acquire)` before freeing. `compiler_fence` constrains only the compiler.
- x86 only reorders store->load, so a missing acquire passes on x86 and fails on Arm (Apple Silicon, Graviton).
- Litmus: MP needs release/acquire on the flag; SB both-zero is allowed unless all four accesses are SeqCst; LB forbidden with acq/rel; IRIW forbidden only with SeqCst.
- Locks: never held across blocking I/O, `.await` (std mutex), user callbacks. Protect invariants via `Mutex<Inner>`. Global lock order. Prefer `Mutex` over `RwLock` unless reads dominate and sections are long (upgrade deadlocks, starvation). Condvar waits in a loop on a predicate. Decide on poisoning; no blanket `unwrap()` in libraries.
- Non-lock deadlocks: bounded channel cycles, pool exhaustion, recursive `OnceLock` init, re-entrant locking, futurelock. Livelock: randomized backoff.
- ABA fixes: tagged pointers/version counters or safe reclamation. EBR (`crossbeam-epoch`): one stalled pinned thread blocks all reclamation. Hazard pointers (`haphazard`): bounded garbage, per-access fence cost.
- Lock-free pitfalls: missing acquire on the load that discovers a node, reading fields after a failed CAS, torn reads, wrapping counters, false sharing.
- Rarely write your own lock-free structure; use crossbeam, flume, dashmap, arc-swap. Own lock-free code needs invariant, per-access ordering proof, reclamation and a model-checked test.
- Linearizability: name each op's linearization point; it composes, SC does not.
- Async cancellation: state mutated before an `.await` and finished after it is half-done on drop.
- TSan/MSan need nightly plus `-Zbuild-std` as of November 2026. Miri explores one schedule per run (`-Zmiri-many-seeds`). loom: keep to 2-3 threads, models SeqCst conservatively **[recall]**. shuttle is randomized, not sound, scales larger.
- Severity: data race/UAF > lost update/broken invariant > deadlock/lost wakeup > livelock/starvation > unneeded ordering cost.

## Wrong premises
- "`Relaxed` is fine for a counter": wrong once another thread uses its value to decide to read other data.
- "x86 is strongly ordered": the compiler reorders too, and code runs on Arm.
- "`SeqCst` everywhere is correct": does not fix logic races, ABA or use-after-free.
- "`volatile` gives thread safety": it is for MMIO.

## Check before claiming
- A loom test exploring the breaking interleaving; shuttle for larger components.
- A litmus test under `herd7` or on real Arm hardware.
- Miri for UB in unsafe parts; TSan on integration tests (fence-based sync can give false positives); stress on Arm with yield injection.
- For hangs: all-thread stack dumps and a wait-for graph.
