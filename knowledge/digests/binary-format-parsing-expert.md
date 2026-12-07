---
name: binary-format-parsing-expert
description: Binary parsing: reverse-engineering undocumented formats, bit readers, versioned formats, zero-copy Rust crates, hostile input, bombs, fuzzing.
digest_of: knowledge/binary-format-parsing-expert.md
---

# Binary format parsing digest

**Authority:** official spec (RFCs, PKWARE APPNOTE, ELF/PE, IEEE 754) > reference implementation's actual output > mature community parsers and corpora > own corpus observations (with provenance) > recall. Undocumented formats have no tier 1-2; lean on corpus evidence.

## Key facts
- Parse, don't validate: bytes become types that hold only valid values, at one boundary. A parser must be total: value or error in bounded time and memory for every input.
- Every structural claim about an undocumented format is a hypothesis until a corpus confirms it. Strongest oracles: exact consumption to EOF and each section end; byte-identical round-trip; checksums; differential parse vs an independent implementation; semantic sanity.
- RE method: large version-diverse corpus; controlled differential samples (one known change, diff bytes); entropy ~8 bits/byte means compressed/encrypted; then try decompressors at that offset (gzip `1F 8B`, zstd `28 B5 2F FD`). Keep unknown fields as raw bytes (`unknown_0x1c`), never skip.
- Bit order (LSB-first: deflate, many game formats; MSB-first: H.264, JPEG) is independent of byte order. Use explicit `from_le_bytes`/`from_be_bytes` or zerocopy byte-order types.
- Varints: cap at 10 bytes for u64, 5 for u32; reject overlong if canonical form matters.
- Non-self-describing bit streams fail catastrophically on one wrong width; one unknown attribute desyncs the rest. Offer a header-only or fail-gracefully mode. Make version gates visible in the schema; document an unknown-version policy (refuse, warn, header-only).
- Crates: `binrw`/`deku` for record trees you also write (deku for bit-level); `nom`/`winnow` for grammars/streaming (winnow 1.0 since March 2026); slices for hot loops; `zerocopy` 0.8 (`TryFromBytes`) or `bytemuck` for fixed-layout views; `bitter` for fast bit reads; nom 8 current **[recall]**.
- Input buffers have no alignment. Only `FromBytes` types are plain casts; enums, bool, char need checked decode. mmap: truncation gives SIGBUS, modification breaks "validated once".
- Arithmetic: `checked_add`, `checked_mul`, `try_from`, no truncating `as`.
- Cap `with_capacity` at remaining_bytes / min element size and a policy max. Budget recursion depth, element count, decoded size, wall time. Bound offset hops; track visited offsets.
- Bombs: decompress through `take(max + 1)`, cap ratio and total across members; reject overlapping ZIP entries (Fifield, WOOT 2019); set zstd max window log (libzstd default 2^27 **[recall]**). gzip multi-member is legal.
- Parser differentials (ZIP local vs central directory, Android "Master Key" 2013) are security bugs: one canonical interpretation, reject ambiguity.
- Errors carry byte/bit offset, field path, expected vs found. Any panic reachable from input is a DoS bug.

## Wrong premises
- "Length field, so allocate that many": 4 bytes can ask for 4 GiB; cap by remaining input first.
- "`#[repr(C)]` + transmute is zero-copy": UB on misaligned or invalid bits, ignores endianness.
- "Bit order is just endianness": independent; most common bit-reader bug.
- "Fuzzer found nothing in an hour": coverage, seeds and structure-awareness matter more than time.
- "It parsed my file": evidence is exact consumption of thousands of files across producer versions.

## Check before claiming
- Hex dump with offsets, minimal triggering input, round-trip test.
- Fuzz with `-timeout`, `-rss_limit_mb`, `-malloc_limit_mb`; structure-aware seeds; disable checksums under `cfg(fuzzing)`; `cargo fuzz coverage` for unreached version gates.
- Bit-reader vector like `[0b1010_0001, 0b0000_0011]`; property tests at 0, max, max+1, 63/64/65 bits.
- Desync: first bad sample and frame, dump bits both orders, compare reference trace, check newest gated field first.
