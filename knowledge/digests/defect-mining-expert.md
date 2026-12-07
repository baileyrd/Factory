---
name: defect-mining-expert
description: Mining bug patterns from repo history: fix commits, reverts, review threads, SZZ attribution, ODC taxonomies, data-backed review checklists.
digest_of: knowledge/defect-mining-expert.md
---
# Defect mining digest

**Authority:** explicit developer statements (`Fixes:` trailers, reverts naming a SHA, postmortems, review threads tied to a follow-up commit) > manual analysis of fix and introducing diffs > SZZ variants with measured precision/recall > heuristic labels (keywords, issue labels) > recall. Store the tier in each record.

## Key facts
- Every record links SHAs, PRs, issues, line ranges, and the tool/version that attributed it. Record clone date and HEAD SHA.
- Every "how common" number needs a denominator, time window and sampling method.
- SZZ base: blame the lines a fix deleted/modified in the fix's parent (`git blame <sha>^`); filter candidates dated after the bug report.
- SZZ failure modes: formatting/refactor commits blamed; add-only "ghost" fixes have nothing to blame (about 17% of Linux fixes removed no lines); origin in another file; many candidates.
- Linux study (76k fixes, `Fixes:` as ground truth): best recall ~0.58 (B-SZZ), best precision ~0.59 (R-SZZ). SZZ output is candidate generation for human confirmation, not ground truth.
- Variants: AG (ignore cosmetic), MA (ignore meta-changes), RA (refactoring-aware, Java only), L/R (largest/most recent single candidate), V (vulnerabilities, earliest), LLM4SZZ (ISSTA 2025). Use trailer/revert subsets as the oracle to tune the rest.
- Git: `blame -w -M -C -C -C`; maintain `.git-blame-ignore-revs` (materially improves SZZ); `log -S` counts occurrences, `log -G` matches diff lines; `log -L` for function history; `patch-id --stable` matches cherry-picks.
- Squash merges erase PR commits; use the PR commit list and timeline via API. GraphQL `isOutdated` plus a follow-up commit on that range is a strong "addressed" signal; resolved-without-change is common.
- Linkage bias (Bird et al.): linked fixes are not a random sample; report link coverage. Tangled fix commits: untangle by hunk.
- ODC types: Assignment/Initialization, Checking, Algorithm/Method, Function/Class/Object, Timing/Serialization, Interface/O-O Messages, Relationship; qualifier missing/incorrect/extraneous. Extend with a domain layer (memory, concurrency, resources, boundary/encoding, error handling, injection, API misuse, platform).
- Taxonomy: definition + inclusion/exclusion rule + two real examples per category; Cohen's kappa >= 0.6 before deciding on it; a growing "other" bucket signals a new class.
- Most review comments concern maintainability, a minority functional defects. Most valuable rows: post-merge bugs whose introducing PR was reviewed.
- Checklist items are checkable questions about a diff with a trigger ("if the diff adds a pipe/socket read: is a partial read handled?"). Prioritize by frequency x severity x (1 - P(caught by tests/linters)); lint-catchable items become lint rules. 10-20 items per area, routed by path. Retire items with no hits and tool coverage, recording why.
- JIT defect prediction (Kamei et al.): route review, never blame authors; time-ordered splits only.
- Mine changes and patterns, not per-person blame metrics.

## Wrong premises
- "'fix' in the message means a bug fix." Many are features/refactors; many fixes do not say "fix".
- "`git blame` on the fixed line gives the introducing commit." It gives the last toucher.
- "Issue labels give the defect type." A third or more of bug issues were misclassified (Herzig et al.).
- "A checklist written once stays useful." New classes appear; stale items cause fatigue.

## Check before claiming
- Validate extraction on a random 50-200 sample, two blind raters, kappa, precision/recall before scaling.
- Proportion claims: sample, classify blind, report interval and agreement.
- Hand-trace 10-20 instances with `git log -L` before automating.
- Track "escaped despite an applicable item" separately from "no applicable item".
