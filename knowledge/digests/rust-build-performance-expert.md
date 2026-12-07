---
name: rust-build-performance-expert
description: Rust compile-time performance: timings and profiling, crate-graph shape, proc macros, monomorphization, feature unification, caching, linkers, Cranelift.
digest_of: knowledge/rust-build-performance-expert.md
---

# Rust build performance digest

**Authority:** measurement on the user's workspace and machine (warm/cold stated) > Cargo Book, rustc book, release notes, perf.rust-lang.org > Cargo/rustc/tool source > public benchmarks with methodology > recall. A blog benchmark on another workspace is tier 4 at best.

## Key facts
- Measure, change one thing, measure again. Most slow builds have 2-3 structural causes (fat crate on the critical path, proc-macro or generic hot spot, feature churn, linker), not a missing flag.
- Always state mode: clean / incremental / no-op, check / build / test, profile, touched crate, cache state, cores, RAM, OS, filesystem.
- Wall time ≈ longest chain in the unit graph. Shrinking an off-critical-path crate only saves CPU time.
- Versions: Rust 1.90 made `rust-lld` default on `x86_64-unknown-linux-gnu` only (opt out `-Clinker-features=-lld`). Cargo 1.91 stabilized `build.build-dir`. Parallel front end (`-Zthreads`), Cranelift, feature-unification are nightly/in progress (2026 goals). Wild is Linux/ELF only as of 0.9 (May 2026).
- Phases: slow `cargo check` means front end, proc macros or build scripts. Debug LLVM time is driven by IR volume (monomorphization), not opt level. Incremental leaf edits are dominated by recheck, dependents and relinking every binary/test.
- Pipelining starts dependents at `.rmeta`; proc macros and build scripts break it.
- Graph fixes: split god crates (stable types/traits apart from churny impls), isolate derive-heavy code, thin bins, collapse `tests/*.rs` into one `tests/it/main.rs`. Public API changes (auto traits, `impl Trait`, `#[inline]` bodies) force dependent rebuilds.
- Generics: inner non-generic fn pattern, `&dyn` at cold boundaries, box async at boundaries. Trait-solving blowups show as `evaluate_obligation`; fix structurally.
- Build scripts need precise `cargo::rerun-if-changed`, else rerun on any package file change.
- Features unify per invocation: building different subsets rebuilds shared crates. Fix with `cargo-hakari` workspace-hack, or `--workspace` in one invocation; RFC 3692 `feature-unification` nightly **[recall]**. Mutually exclusive features are a bug. Audit `default-features = false` on heavy deps.
- Profiles: `debug = "line-tables-only"`, `debug = 0` for deps, `split-debuginfo = "unpacked"` (Linux default off **[recall]**). Disable incremental in CI clean builds. Changing `RUSTFLAGS` invalidates the whole cache; prefer checked-in profile/config.
- Linking dominates incremental test rebuilds; debuginfo volume drives link time more than linker choice. mold/wild on Linux; Apple `ld-prime` closed the macOS gap; Windows Defender exclusions often matter more than linker.
- sccache caches whole rustc invocations: needs `CARGO_INCREMENTAL=0`, cannot cache linking or bin outputs **[recall]**; absolute paths are in the key; check `sccache --show-stats`. Restored caches with fresh mtimes rebuild workspace crates.
- Budget ~1-2 GB RAM per concurrent rustc.

## Wrong premises
- "`codegen-units = 1` and LTO for faster builds": runtime settings; they slow builds.
- "sccache speeds incremental": it cannot cache incremental and is disabled with it.
- "More crates is always faster": each adds metadata, link inputs, duplicate monomorphization.
- "Linker doesn't matter" / "mold fixes everything": dominates incremental tests, irrelevant to LLVM-bound clean builds.

## Check before claiming
- `cargo build --timings`: critical path, idle cores, frontend vs codegen split.
- `-Zself-profile` + measureme `summarize`/`crox`; `cargo llvm-lines` for monomorphization budget.
- `hyperfine --prepare 'touch crates/foo/src/lib.rs' --warmup`, ≥5 runs, median and spread.
- Rebuild cause: `CARGO_LOG=cargo::core::compiler::fingerprint=info cargo build -v`; feature cause: `cargo tree -e features -i <crate>`.
