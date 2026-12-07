---
name: llm-agent-evaluation-expert
description: Evaluating LLM agents and review bots: answer keys, precision/recall, paired trials, LLM judges, small-sample stats, regressions, benchmarks.
digest_of: knowledge/llm-agent-evaluation-expert.md
---
# LLM agent evaluation digest
**Authority:** own frozen eval with calibrated scorer, paired runs and intervals on representative data > human adjudication of a sample > documented public benchmarks read with their flaws > vendor numbers and leaderboards (orientation only) > anecdotes and recall.

## Key facts
- A number is comparable only with benchmark and split, harness version, pinned model snapshot, scaffold, samples per item, temperature and scoring rule. Every number gets N, unit of analysis, runs per item and a valid interval.
- Separate instrument from subject: version scorer, matcher, judge, key and harness with the agent. When results shift, diff the instrument first.
- Recall = matched key issues / key issues. Precision needs blind adjudication of unmatched findings because keys from human reviews are incomplete. Report grounded and augmented metrics; stratify recall by severity. Do not mix per-finding and per-PR units.
- `pass@k` (unbiased estimator from n >= k samples) is optimistic; `pass^k` (all k succeed) measures reliability and fits unattended agents.
- Answer keys: best source is review threads followed by a commit changing the flagged lines; then fix commits and reverts; weakest "won't fix" threads. Entry: PR, base SHA, file and lines, defect sentence, category, severity, evidence. Freeze per version; hold out a test split; prompt tuning on the full key is training on the test set.
- Leakage: run at the reviewed SHA, strip later commits and comments.
- Matching rules written before running: same file, within +/-k lines (k=3-10), same defect judged semantically; one-to-one assignment. Location-only matching overcounts.
- Verifier with fresh context classes real / design question / false positive / fixed since; measure it as its own classifier. Raising precision 30% to 80% while halving recall may be a net loss.
- Judge biases: position, verbosity, self-preference, leniency, drift. Prefer checkable binary questions; calibrate on 100+ stratified human labels (agreement, Cohen's kappa); pin judge ID. Same-family ensembles do not fix shared bias.
- Trials: paired, interleaved in time, 3-5+ runs per arm per item, blinded, pre-registered rule, resample at PR or repo cluster level. Do not lower temperature to fix variance.
- Power: 50 items, one run, 30% discordant gives SE about 7.7 pts; 80% power needs about a 20 pt true difference; 5 pts needs hundreds of items.
- Infra failures (timeouts, rate limits, malformed output) count against the arm. Read 10-20 transcripts per arm before trusting aggregates.
- Benchmarks: OpenAI stopped reporting SWE-bench Verified (Feb 2026, contamination; about 59% of 138 audited hard tasks flawed); SWE-bench Pro 1,865 tasks. CR-Bench precision 3-5%. Scaffold can move scores tens of points.
- Report cost per accepted finding and p50/p95 latency.
- Review severity: invalid (leakage, contamination, test-set tuning) > unsupported (noise, no interval, uncalibrated judge) > biased (incomplete key, clustering ignored) > missing cost or versions.

## Wrong premises
- "Recall 40% to 47%, so B is better." At 30 items, one run, that is noise.
- "The judge agrees with itself." Self-consistency is not validity; check against humans.
- "Unmatched findings are false positives." Keys are incomplete.
- "Higher public score means better on our code." Contamination, scaffold, distribution shift.

## Check before claiming
- A/A run: if self-difference matches the target effect, the eval cannot answer.
- Under a few hundred items use Wilson/exact binomial, beta posteriors, or paired bootstrap, not CLT.
- Flip analysis: list pass-to-fail and fail-to-pass items; net zero with many flips is a big change.
- Contamination: verbatim gold reproduction, pre- vs post-cutoff gap, canaries, fresh private tasks.
