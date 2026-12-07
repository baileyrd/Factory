---
name: code-review-operations-expert
description: Running automated and LLM code review in production: SHA pinning, idempotent dispatch, re-reviews, CI gates and merge queues, false-positive budgets.
digest_of: knowledge/code-review-operations-expert.md
---
# Code review operations digest
**Authority:** platform docs and API reference at a date > behavior observed in a test repo > source of well-known integrations > vendor posts > recall. AI review products and pricing change monthly; date every product claim.

## Key facts
- A review bot is a distributed system: webhooks are at-least-once, unordered, sometimes late or missing. Developer trust is the scarce resource; false positives spend it.
- Pin to `pull_request.head.sha` at dispatch; review the merge-base (three-dot) diff; post comments with `commit_id` and check runs with `head_sha`. In merge queues the code is the temporary merge commit.
- Ledger keyed by `(repo, pr, head_sha, reviewer_kind, config_version)`; insert-if-absent dedups. Newer SHA marks older work `superseded` and cancels it; never post superseded results as current. Debounce 30-120 s after `synchronize`.
- Finding identity is a location-independent fingerprint (rule + file + normalized context hash, as SARIF `partialFingerprints`), not line number. Update or resolve threads; never double-post.
- Re-review: feed prior findings plus the inter-diff (`git range-diff` after rebase); classify each as present, fixed or not applicable. Human dismissal suppresses that fingerprint unless the code changed.
- Never weaken a gate for the bot: no optional required checks, no bypass actors, no bot approval satisfying human review. A bot that misses the queue latency budget is advisory.
- A required check skipped by a path filter never reports and blocks forever; use an always-running job. Every required check must also run on `merge_group`. Pin required checks to the source app.
- LLM reviewers start advisory (`neutral` or comments). Promote a narrow category to blocking only after measured live precision above an agreed threshold, with a logged override. Nondeterministic blocking checks train people to click re-run.
- Security: `pull_request_target` with secrets must never execute fork code. LLM reviewers running tools execute untrusted code: sandbox, no secrets, no network beyond the model API. PR text is attacker input; keep permissions read + comment.
- FP budget: e.g. 80% or more of posted findings judged valid per category, weekly; ignored findings are not true positives. Breach demotes the category automatically. Tricorder targeted effective FP under about 10% **[recall]**. Cap posted findings per PR (top 5-10).
- Static analysis: baseline on adoption and gate only new findings; suppressions need a reason (`#[expect]` since Rust 1.81 surfaces stale ones).
- Cost: skip rules, incremental reviews, caching, model tiering, token caps.
- Review severity: security exposure > gate weakening or merge blocking > duplicate, stale or wrong-SHA posting > FP budget breach > cost/latency.

## Wrong premises
- "Webhooks arrive once and in order." At-least-once, unordered, sometimes missing; add a reconciler scanning open PRs vs ledger.
- "Review the PR." Review a specific SHA; the PR moves while you review.
- "More findings means a better reviewer." Precision collapse kills adoption.
- "If AI review passes, drop human review." Required review and accountability do not transfer to a bot.
- "Benchmark scores rank vendors." Public benchmarks use different keys and judges; measure live precision on your own PR history.

## Check before claiming
- Replay the webhook sequence (e.g. force-push) in a test repo and inspect ledger and posted comments.
- Reconstruct incidents from webhook delivery logs, ledger and check-run history; find the first divergence.
- Track thread outcomes (fixed, acknowledged, dismissed, ignored), cost per accepted finding, p50/p95 from `synchronize` to check completion.
- Measure LLM SAST triage as a classifier on labeled true and false alerts.
