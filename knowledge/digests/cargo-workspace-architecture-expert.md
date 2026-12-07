---
name: cargo-workspace-architecture-expert
description: Rust Cargo workspace and monorepo architecture: crate layering, dependency sources, repo splits, semver, release tooling, multi-crate CI and migrations.
digest_of: knowledge/cargo-workspace-architecture-expert.md
---
# Cargo workspace architecture digest

**Authority:** Cargo Book/reference and SemVer chapter > tool source and changelogs at a stated version > observed `cargo metadata`/`cargo tree` > practice in public workspaces > recall.

## Key facts
- Default: one repo, one workspace. Split only for a forcing function: external consumers needing independent cadence, access/licensing boundary, toolchain/target incompatibility, CI scale (rare below several hundred crates). Middle ground: multiple workspaces in one repo.
- One `Cargo.lock`, one `target/`, one resolution per workspace. Profiles and `[patch]` only work in the root manifest. No nested workspaces.
- Resolver is set at the root for all members. v3 (edition 2024 default) is MSRV-aware via `rust-version`.
- `[workspace.dependencies]`: members may add features (additive) but cannot turn off defaults; put `default-features = false` at workspace level.
- Version notes: Cargo 1.90 stabilized `cargo publish --workspace`; 1.91 stabilized `build.build-dir`; `[workspace.lints]` since 1.74.
- Layers: domain types (no I/O) < core < adapters < apps; test-support as dev-dep only. Enforce in CI via `cargo metadata` script, `cargo-deny` bans or guppy. Domain never depends on `tokio`/DB drivers.
- Split a crate for measured compile isolation, a second real consumer, different publish visibility, proc-macros, `no_std`/target split. Merge crates that always change and release together.
- Features flow downward; mutually exclusive features are a design bug.
- Published in-repo crates need `path` + `version`; path is stripped on publish. Dev-dep cycles make publish order impossible.
- Commit `Cargo.lock` for apps and libraries. `publish = false` on unpublished crates. Flat `crates/<name>/` layout.
- `0.x` minor bumps are breaking. `cargo-semver-checks` catches many but not all breaks (no behavioral checks).
- Lockstep versions suit facade products; independent versions need release automation. `release-plz` is a good default on GitHub. Release from CI, never laptops.
- crates.io trusted publishing via OIDC **[recall: verify current status]**.
- CI: affected-crate selection via reverse deps, but run the full workspace on merge queue/main; keep one aggregating required check. Test published crates in isolation (`cargo hack`, `-p`) because unification hides missing features.
- Migrations: toolchain bump in its own PR, then bottom-up by layer; editions are per crate; major dep upgrades via renamed deps (`foo_v2 = { package = "foo", version = "2" }`); new lints `warn` then `deny`; deprecate before removing public API.
- Irreversible: a published version (yank is not delete), a crates.io name.
- Review order: unpublishable state > semver breaks > layering violations/cycles > CI selection gaps > duplicate deps/drift > style.

## Wrong premises
- "Microservices need micro-repos": repo and deploy units are independent; atomic commits are not atomic deploys.
- "One crate per module is clean": crates cost compile time, API ceremony, versioning.
- "Git deps are fine for internal crates": no semver, lockfile churn, no publish, two revs never unify. Use a private registry past a handful of consumers.
- "Lockstep means semver doesn't matter": external consumers and the resolver still care.

## Check before claiming
- `cargo metadata --format-version 1 | jq` and `cargo tree -i -e normal` for why a version is chosen.
- `cargo publish --dry-run --workspace` and `cargo semver-checks`.
- Repo splits: make the boundary real in-repo, publish, switch to `version` with `[patch]`, move with `git filter-repo`, then drop the copy (revertible until the last step).
