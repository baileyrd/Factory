---
name: github-actions-ci-expert
description: GitHub Actions at scale: events, required checks, merge queues, path filtering, caching, matrices, concurrency, supply-chain security, flaky CI.
digest_of: knowledge/github-actions-ci-expert.md
---
# GitHub Actions CI digest

**Authority:** GitHub Docs and changelog > source of actions/runner and the actions at a named SHA > observed runs (debug logs, checks API) > Security Lab advisories > recall. `act` only checks syntax.

## Key facts
- Since 2025-12-08 `pull_request_target` runs from the default branch; `GITHUB_REF`/`SHA` point there. `actions/checkout` v7 (June 2026) refuses fork PR code there and in PR `workflow_run` (opt-out `allow-unsafe-pr-checkout`); backported July 2026, so SHA/patch pins need an update.
- Workflow lockfiles (`actions.lock`, `gh actions-lock`) public preview Oct 2026; also lock transitive actions, which top-level SHA pins do not. SHA-pinning enforcement available on all plans.
- `GITHUB_TOKEN`-triggered events start no new workflows (except dispatch). Public-repo `schedule` disabled after 60 days inactivity.
- Required checks match by name: renaming a job leaves the old one Pending forever. A workflow skipped by `paths`/`branches` filters never reports (Pending, blocks); a job skipped by `if:` reports Success.
- Pattern: one `if: always()` aggregate job (`ci-ok`) that `needs` all jobs and fails on failure/cancelled; path selection inside the workflow (`dorny/paths-filter` or `git diff`) gating jobs with `if:`.
- Merge queue needs `on: merge_group` or the check never reports; diff against `merge_group.base_sha`. Run the full suite in the queue, fast subset on PRs.
- Matrix max 256 jobs; `fail-fast` default true. Full OS x toolchain x features only on schedule or queue; MSRV once.
- `cancel-in-progress` only for PRs, never main/release/deploy. Set `timeout-minutes` everywhere (default 360).
- Cache: keys immutable; default branch readable from PRs, not vice versa; 10 GB default, 7-day idle expiry. Save only on default-branch push, restore-only on PRs. rust-cache `save-if` on main; sccache needs `CARGO_INCREMENTAL=0`. Do not cache all of `target/`.
- Security: top-level `permissions: {}` or `contents: read`, grant per job. `${{ github.event... }}` in `run:` is shell injection; pass via `env:` and quote. Attacker data into `$GITHUB_ENV`/`$GITHUB_PATH` sets `LD_PRELOAD`/`BASH_ENV`. Never build or run PR code (install hooks, `build.rs`, tests) in `pull_request_target`/`workflow_run`; treat artifacts as data. Pin full 40-char SHA from the upstream repo, not a fork. Masking is best-effort. OIDC with `sub` constrained to repo + ref/environment.
- `tj-actions/changed-files` (Mar 2025) retagging leaked secrets; defense: SHA pins/lockfiles, egress monitoring.
- `if: ${{ a }} && b` becomes a non-empty string, always true. `if:` without a status function implies `success()`. `secrets` unavailable in `if:`. `hashFiles()` empty on no match gives a constant key.
- Default `run:` shell is `bash -e` without pipefail; `shell: bash` adds `-o pipefail`, so set it in `defaults.run.shell`. Windows defaults to `pwsh`.

## Wrong premises
- "Path filters on a required workflow are fine." Skipped workflow = Pending forever.
- "`pull_request_target` is `pull_request` with secrets." It has a write token; running PR code there is a pwn request.
- "`@v4` is pinning." Tags are mutable; only a full SHA or lockfile is immutable.
- "More caching is faster." Restore/save and eviction can exceed savings; measure Post step time.

## Check before claiming
- Scratch-repo run; `gh api repos/{o}/{r}/commits/{sha}/check-runs`; `actionlint` + `zizmor`.
- Flakes: classify (nondeterminism, image drift, OOM exit 137/143, infra, cache); flake rate from API over N runs; quarantine with owner and deadline.
- Slow CI: critical path of `needs`, queue time vs run time, setup and cache restore time.
- Ranking: privileged code execution/exfiltration > token over-privilege > merge-gate bugs > cache poisoning > flakes > cost.
