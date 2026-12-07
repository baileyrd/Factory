---
name: language-design-expert
description: Programming-language design judgment: dialect fidelity vs soundness, error semantics, evolution and compatibility, ergonomics vs guarantees, design records.
digest_of: knowledge/language-design-expert.md
---
# Language design digest

**Authority:** source-language spec and reference implementation behavior (for Python, CPython often is the spec) > accepted design documents with rationale (PEP, Rust RFC, Swift Evolution, Kotlin KEEP) > formal semantics and papers > empirical evidence (corpus studies, migrations, benchmarks) > recall. Precedent is evidence, not proof.

## Key facts
- A dialect's key artifact is the divergence table: every semantic difference from the source language with reason, diagnostic and migration path.
- Never accept a program and silently run it with different semantics: reject at compile time, behave identically, or emit a diagnostic naming the divergence.
- Dialect contracts: superset, subset (others rejected), or new language with familiar syntax.
- Casebook: Nuitka chose fidelity (caps speedups); Cython mixes two semantics (make the boundary visible); mypyc enforces annotations at runtime; Codon has 64-bit `int`, ASCII `str`, unordered `dict` (verify by release); RPython's inferred subset hurts errors.
- Python hot spots: bignum `int`, Unicode `str` O(1) indexing, `dict` insertion order (since 3.7; breaking it breaks code silently), dynamic attributes, import-time metaclasses, exceptions as control flow, `__del__` timing, free-threading, `eval`.
- Faults: recoverable errors (part of the API) vs bugs (contract violations) that should abandon. Never UB in a safe language. Python code routinely catches `IndexError`, so splitting bugs from exceptions must be in the divergence table.
- Evolution: removal is the most expensive change. Rust editions interoperate per crate; PEP 387 warns for at least two releases; Python 2 to 3 had no mixed-version interop. Use preview flags, machine-applicable fixes; never reuse syntax with a new meaning.
- Compatibility surfaces: source, ABI, metadata, stdlib, runtime behavior, diagnostics, tooling.
- Ergonomics: infer inside bodies, declare at boundaries. Safe defaults; greppable opt-outs (`unsafe`, `Any`, `!!`). Name interop gradual zones.
- Diagnostics are part of the language; a feature whose errors cannot be explained is not ready. Checker cost is a constraint (Swift overloads plus literals can go exponential).
- Each feature answers: checked, lowered, debugged, incremental, IDE. Cross-module inference goes in versioned metadata.
- DDR: decision, context, 2+ options incl. "do nothing", evidence, divergence, reversibility, tests, reopen criteria. Immutable; supersede.
- As of November 2026: Python 3.15 current; free-threaded build supported in 3.14 under PEP 779 **[recall: verify phase]**; Mojo 1.0 on 2026-08-11; Codon Apache-2.0 since January 2025; Rust edition 2024 (1.85); Kotlin Rich Errors (KEEP-0462) experimental for 2.5.0, check.
- Review order: silent divergence/unsoundness > irreversible commitments > untypeable features > poor composition > ergonomic burden > naming.

## Wrong premises
- "100% Python-compatible, fast and statically safe": pick two.
- "Add now, remove later": removal is the costliest change.
- "Users want maximum inference": they want predictability; inference across public boundaries moves errors away from causes.
- "Checked exceptions failed, so typed errors are bad": Java's failure was higher-order composition and no inference; Swift typed throws, Zig inferred error sets and effects fix that.

## Check before claiming
- Corpus query (grep/AST over top packages) for how often the affected pattern occurs.
- A prototype and its error messages on real programs.
- A runtime differential test against the reference implementation.
- A precedent with a documented outcome, noting what differed in its context.
