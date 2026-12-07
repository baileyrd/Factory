---
name: testing-fuzzing-conformance-expert
description: Systems test discipline: fuzzing, property tests, differential and conformance testing, snapshots, benchmarks, coverage, mutation testing, flaky tests.
digest_of: knowledge/testing-fuzzing-conformance-expert.md
---
# Testing, fuzzing and conformance digest

**Authority (what is correct):** governing spec > spec-owner or community conformance suite > reference implementations as differential oracles (note disagreements) > current behavior (snapshots detect change, not correctness) > recall. Say which oracle a test relies on.

## Key facts
- Oracles, strongest first to combine: crash/sanitizer, invariant check, round-trip, metamorphic (chunking invariance), model-based, differential, conformance, snapshot. The fuzzer finds inputs; the oracle decides what is wrong.
- Versions (late 2026): criterion 0.8.x; iai-callgrind is now `gungraun` (0.20.0, Sept 2026); AFL++ 4.3x; libFuzzer in maintenance mode, active development in AFL++ and LibAFL.
- cargo-fuzz needs nightly (ASan default); `cmin`, `tmin`, `coverage`. AFL++ CMPLOG helps with magic values and checksums.
- Harness rules: deterministic (reset global state), thousands of execs/s, return errors on reject paths, check invariants, bound length/time/memory, feed streams at fuzzer-chosen split points.
- Corpus: seed with real samples, conformance vectors and every past bug input; minimize periodically. A coverage plateau means fix the harness, dictionary or structure, not add CPU.
- Evaluating fuzzers (Klees et al.): >= 10 trials, hours not minutes, medians with statistical tests, dedupe by root cause.
- proptest: commit `proptest-regressions/`. State-machine testing against a model is the most productive pattern for stateful systems. Bias generators toward boundaries.
- Differential: normalize outputs, define equivalence, keep a checked-in known-divergence allowlist; new divergences fail. Shared bugs are invisible.
- Conformance: one test per vector, explicit xfail list with reasons, flag xfail-to-pass, pin suite commit, map spec sections to tests.
- Snapshots: review every change, never bulk-accept, CI fails on pending (`INSTA_UPDATE=no`), redact unstable fields, keep small; first snapshot needs independent verification.
- Benchmarks: fix CPU frequency, pin cores, avoid SMT siblings, interleave A/B, repeat across launches, `black_box`. Report median, interval, samples, machine, commit; geometric mean across benches; distrust deltas under the A/A noise floor.
- Shared CI runners have 5-20%+ wall-clock noise **[recall]**: gate PRs on instruction counts (gungraun, CodSpeed), track wall clock on dedicated hardware.
- Coverage: use diff coverage on changed lines, not a global percentage. Mutation testing (`cargo-mutants --in-diff` on PRs, full on schedule) measures checking; a missed mutant means no test noticed.
- Flaky causes: timing, races, order dependence, leaks, network, time zones, unseeded RNG, floats, platform, `HashMap` order. nextest retries must report flakes, not hide them. Quarantine with owner and deadline; no sleeps.
- Every found bug becomes a permanent named regression test.

## Wrong premises
- "100% line coverage means well tested." Coverage measures execution, not checking.
- "An hour of fuzzing, no crashes, so robust." Says little without coverage plateau, invariants and seeds.
- "Snapshot tests verify correctness." They verify sameness.
- "Add a retry for the flaky test." Retries hide races that reach production.

## Check before claiming
- Harness reach: coverage report of the corpus (`cargo fuzz coverage`, `cargo-llvm-cov`).
- "A is faster than B": interleaved repeated runs with intervals above the noise floor.
- Failure: reproduce deterministically (seed, minimized input, `--exact`), `git bisect run`, add the regression test before the fix.
