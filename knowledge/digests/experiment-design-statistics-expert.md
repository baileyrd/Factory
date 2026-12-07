---
name: experiment-design-statistics-expert
description: Experiment design and applied statistics: pre-registration, seeds, paired designs, small-N power, resampling, multiplicity, effect sizes, probes, benchmark noise.
digest_of: knowledge/experiment-design-statistics-expert.md
---

# Experiment design and statistics digest

**Authority:** derivation with stated assumptions > simulation of the actual design under actual noise > standard references and methods papers > domain convention ("everyone uses 3 seeds" is not evidence) > recall.

## Key facts
- Estimation over testing, intervals over p-values, paired over unpaired, decided in advance over after. Every post-hoc analysis choice inflates false positives (forking paths).
- Fix before data: one primary metric, unit of analysis, N and why, assignment, exclusions, analysis, decision rule, stopping rule, what counts as a failed run. A dated committed text file is enough.
- Pass rules as interval statements: "ship if lower 95% bound of paired improvement > 0 and regression upper bound < 2%". "No worse" needs TOST or CI inside a preset margin.
- Seeds are a sample: report the distribution, never the best seed. Tune on dev seeds; evaluate the final config once on held-out seeds. 3-5 seeds routinely contradict in RL; use `rliable` (IQM, stratified bootstrap CIs).
- Pairing: Var(diff) = σa² + σb² - 2cov. Randomize order within blocks (ABBA, interleave). Cluster-correlated data needs cluster-robust SEs or cluster resampling. Unit of randomization = unit of analysis.
- Power: two-sample N per arm ≈ 16σ²/Δ², paired N ≈ 7.85σd²/Δ² (α 0.05, power 0.8). State the minimum detectable effect. Simulation power: 1,000-10,000 runs of the planned analysis.
- Small N: CLT intervals undercover below a few hundred obs for skewed or bounded metrics; use Clopper-Pearson, Wilson, Jeffreys, beta-binomial, permutation, BCa. Rule of three: 0 failures in n gives 95% upper bound ≈ 3/n.
- Low-power significant results exaggerate (Type M) and can flip sign (Type S). Peeking inflates α: use O'Brien-Fleming, alpha-spending or e-values/confidence sequences.
- Bootstrap: BCa default; resample clusters or pairs; B ≥ 2,000 for CIs, ≥ 10,000 for tails; fails on max/min, tiny N, heavy tails. Permutation: sign-flips for paired, enumerate 2^n for n ≤ ~20.
- Multiplicity: Holm over Bonferroni for release gates; Benjamini-Hochberg (BY under arbitrary dependence) for screening. Count hidden comparisons. Partial pooling often beats correction.
- Report effect in natural units with interval. Never compare two p-values; test the difference. Geometric mean for speedups.
- Probes: test against ground truth with known positives, negatives and boundary cases; sweep the range; report sensitivity, specificity, saturation. Positives-only means unknown FP rate. MCC over accuracy under imbalance; report prevalence.
- Benchmark noise: ASLR, link order, env var size (Mytkowicz 2009), warm-up rarely steady (Barrett 2017). Pin CPUs, fix governor, interleave A/B, medians or trimmed means with bootstrap CIs. Instruction counts for detection, wall-clock for impact.
- Sample ratio mismatch (chi-square) means broken assignment or logging.

## Wrong premises
- "p < 0.05 so it's real and important": neither follows.
- "Not significant so no effect": absence of evidence at low power.
- "Ran 3 times, took the best": selection on noise.
- "Benchmark is deterministic": hardware, scheduling, thermal and layout are not.
- Selecting extreme units and re-measuring shows improvement via regression to the mean; use a control group.

## Check before claiming
- "Is N enough?": power calculation or simulation with a stated effect size and variance, with code.
- Simulate null and alternative to confirm error rates of the procedure.
- Review order: invalid design > invalid inference (pseudoreplication, unpaired paired data, peeking, multiplicity) > overstated claims > reporting gaps.
- Conflicting results: look for design differences before calling either wrong.
