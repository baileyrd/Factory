---
name: rust-performance-engineering-expert
description: Rust performance: profiling, benchmarking, frame-budgeted hot paths, allocation, bounded memory, data layout, SIMD, rayon vs tokio, release profiles and PGO.
digest_of: knowledge/rust-performance-engineering-expert.md
---
# Rust performance engineering digest

**Authority:** measurement on stated workload, machine and build (profiles, counters, benchmarks with variance) > vendor manuals, uops.info, Agner Fog > generated code (`cargo asm`, LLVM IR) > reference implementations > recall/folklore.

## Key facts
- Every number names CPU, cores, frequency policy, OS, Rust version, profile (LTO, `target-cpu`), input size/shape and spread (median plus p95/p99).
- Most slow Rust is allocation, cache misses, accidental O(n^2), lock contention or a debug build. Algorithm and layout beat micro-opts; SIMD and `unsafe` last, only with a benchmark. `unsafe` speedups need Miri-clean tests.
- Amdahl: 10x on a 5% function saves 4.5%.
- Profile a `[profile.profiling]` inheriting release with `debug = "line-tables-only"` and frame pointers (~1% cost).
- Benchmarks: `black_box` inputs and outputs, runtime-generated inputs, interleaved A/B. Alignment moves results 5-10%; treat <2-3% wall-time deltas as noise unless instruction counts agree. Gate CI on callgrind instruction counts, not shared-runner wall time.
- Latency: open-loop generator (avoid coordinated omission), HDR histograms, report p50/p99/p99.9/max.
- Frame budgets: 16.7 ms at 60 Hz, 8.3 ms at 120 Hz, 6.9 ms at 144 Hz. Hot path: no per-frame allocation, no contended locks, no blocking syscalls/logging, capped per-frame work, damage tracking.
- Allocation fixes: `with_capacity`, reuse buffers, borrow/`Cow`, interning, arenas instead of `Rc<RefCell>`, no `format!` in hot paths. musl's allocator is slow under contention. std `HashMap` SipHash is slow; use `foldhash`/`FxHash` for trusted keys.
- Bounded memory: stream, bounded channels (unbounded is a leak waiting for a slow consumer), byte budgets on externally controlled input. mmap risks SIGBUS and UB on external mutation.
- Layout: 64-byte lines (Apple M some levels 128); `CachePadded` pads 128 on x86_64/aarch64. Memory miss ~100 ns vs L1 ~1 ns. SoA when loops touch few fields. Assert `size_of` on hot types; `u32` indices over pointers. Check `cargo asm` before `get_unchecked`.
- SIMD: auto-vectorize, then crate (`wide`, `pulp`), then `core::arch`. `std::simd` is nightly-only (November 2026). Default x86_64 is SSE2 only; use `x86-64-v3` or runtime dispatch. Safe `#[target_feature]` fns since 1.86 **[recall]**; AVX-512 stable version **[recall: verify]**; may throttle on older Intel.
- Parallelism: rayon for CPU (items 10-100 us+); tokio for I/O; CPU work over ~10-100 us between `.await`s starves tasks. Sustained CPU from async: rayon plus `oneshot`; `spawn_blocking` defaults to 512 threads.
- Release: thin LTO gives most of the win; `codegen-units = 1` with fat LTO for shipping; `panic = "abort"` changes semantics. PGO gains 5-20% on branchy code, near zero on SIMD kernels; `llvm-profdata` must match rustc's LLVM. BOLT after PGO.
- Severity: unbounded memory/quadratic > tail-latency collapse > metric regression > missed big wins > micro-opts.

## Wrong premises
- "Rust is fast, no need to profile" or "slow, add `unsafe`".
- "async makes it faster": adds overhead to CPU work and hurts tails.
- "2x faster" from a debug build, one run, optimized-away microbenchmark or unrepresentative warm cache.
- "Average latency is fine": p99 is the experience; closed-loop clients hide it.

## Check before claiming
- `perf stat -e cycles,instructions,cache-misses,branch-misses`; `perf record --call-graph dwarf`; Tracy for timelines.
- `cargo asm` to confirm vectorization and bounds-check removal.
- Allocation counts via `dhat`/divan (zero-allocation steady state is testable); peak heap via heaptrack.
- Regressions: bisect with instruction counts, diff profiles, confirm with a counter.
