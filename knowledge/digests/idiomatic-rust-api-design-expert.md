---
name: idiomatic-rust-api-design-expert
description: Rust library API design: type-driven design, errors and panics, ownership in signatures, traits vs dyn, semver, editions, MSRV, unsafe encapsulation.
digest_of: knowledge/idiomatic-rust-api-design-expert.md
---

# Idiomatic Rust API design digest

**Authority:** Rust Reference, Cargo Book "SemVer Compatibility", merged RFCs, edition guide > rustc/cargo/clippy behavior on a stated toolchain (compile test decides breakage) > Rust API Guidelines and std conventions > reference crates' source > recall.

## Key facts
- Every `pub` item is a multi-year promise. Start concrete; add generics or traits at the second real call site. Libraries return `Result`, never panic on bad input, never choose the caller's runtime, allocator, logger or error style.
- Versions (Nov 2026): Rust 1.99 stable, edition 2024 (since 1.85). `cargo-semver-checks` separate tool (~245 lints), cannot type-check signature changes (`i64` to `String` slips through); pass is necessary, not sufficient. `thiserror` 2.x, `anyhow` 1.x.
- Types: newtypes with private field and validating constructor; enums over bool flags and Option soup; typestate only for real misuse risk; required params in the constructor, not a builder that panics in `build()`.
- Errors: one type per failure domain; `#[non_exhaustive]`; `Send + Sync + 'static`; lowercase `Display`, no trailing punctuation (`C-GOOD-ERR`); never print the source in `Display` and also return it from `source()`. Prefer `map_err` with context over public `From`.
- Panics are for bugs only. Enforce with clippy `unwrap_used`/`expect_used`; offer fallible twins.
- Signatures: weakest borrow (`&str`, `&[T]`, `&Path`); take owned `String`/`Vec` when storing (`C-CALLER-CONTROL`); `impl AsRef<Path>` with inner non-generic fn; out-buffers for hot paths. Implement `From`, never `Into`. Edition 2024 RPIT captures all in-scope lifetimes; opt out with `use<..>` (1.82).
- `async fn` in traits (1.75) is not dyn-compatible and callers cannot bound `Send`; desugar to `-> impl Future + Send` or `trait_variant`; for dyn, `async-trait` or boxed future. Closed set: enum; open set: trait.
- Major: removing/renaming items, public field on struct without private fields or `#[non_exhaustive]`, variant on exhaustive enum, non-defaulted trait item, blanket impl, tighter bounds, signature change, losing an auto trait. Minor: adding items, defaulted trait items (possibly breaking by name collision), looser bounds, defaulted type params. Removing `Copy` or a feature is major. Features must be additive.
- Auto traits leak (`Rc` to `Arc`, adding `Cell`); assert `Send`/`Sync` at compile time. Public deps couple your major version; re-export or wrap. Never 1.0 with a 0.x dep in signatures.
- MSRV: declare `rust-version`, CI with that exact toolchain; v3 resolver default in 2024. `[lints]` table; never `#![deny(warnings)]` in published code.
- Unsafe: a safe fn must be sound for every input and safe call sequence. Invariant fields private (module is the trust boundary). `// SAFETY:` on every block, `# Safety` on every unsafe fn. Trust no safe trait impl (`Ord`, `Hash`, `size_hint`). Panic-safe guards in `Drop`. Miri Stacked and Tree Borrows. Prefer audited crates (`bytemuck`, `zerocopy`).

## Wrong premises
- "Use anyhow everywhere": apps only; in a library it erases matchable variants.
- "`Box<dyn Error>` is fine publicly": not `Send + Sync` unless stated, not matchable, allocates.
- "`#[doc(hidden)]` makes it not public": still nameable; no semver shield.
- "Generics are always faster than dyn": compile time and code size; dyn at cold boundaries is often better.

## Check before claiming
- Breakage: downstream witness crate compiling against old, failing on new, plus `cargo-semver-checks check-release` and `cargo-public-api` diff.
- Ergonomics: write the three most common call sites.
- Misuse: `trybuild` compile-fail tests. MSRV: `cargo +1.xx check --all-features`.
- Unsafe: `cargo +nightly miri test`; fuzz parsers feeding unsafe code.
