---
name: hashing-dedup-expert
description: Hash choice, collision math, staged duplicate-matching pipelines, content-defined chunking and safe dedup actions; use when a match drives an action.
digest_of: knowledge/hashing-dedup-expert.md
---
# Hashing and dedup digest
**Authority:** specs and papers (FIPS 180-4/202, BLAKE3 spec, xxHash spec, FastCDC, LBFS) > reference implementations and tool source at a version > published benchmarks with stated hardware and own measurement > recall.

## Key facts
- Justify the irreversible step with the cheapest sufficient, fresh evidence; re-verify right before any destructive action. Choose hashes by threat model.
- I/O, not hashing, is usually the bottleneck. XXH3 runs at memory bandwidth (about 30+ GB/s); an HDD seek (5-10 ms) costs as much time as hashing over 100 MB.
- Birthday bound P approx n^2 / 2^(b+1). 64-bit at 10^9 items about 2.7%. 128-bit at 10^9 about 1.5e-21; at 10^12 about 1.5e-15. Effective n is the largest same-size group (can be large: fixed-size records, VM images).
- Past about 128 bits the hash is not the weakest link; undetected hardware errors are more likely.
- Choosing: benign data with byte compare: XXH3_128 for stages. Benign, no compare, huge counts: 128-bit minimum or BLAKE3. Adversarial input (uploads, shared drives, multi-writer CAS): BLAKE3 or SHA-256, and still byte-compare if cheap. Persisted index: record algorithm and seed in its header (XXH3 stable since 0.8.0).
- Non-crypto hashes have practical seed-independent collisions; MD5 and SHA-1 have practical chosen-prefix collisions. Partial (prefix/suffix) hashes are filters, never identity.
- Pipeline: walk, group by size, drop singletons, collapse `(st_dev, st_ino)`, prefix hash, suffix hash, full hash, optional byte compare, re-verify at action time. Files under about 2x prefix size go straight to full hash.
- Full hash: large `read`s (128 KiB-1 MiB); mmap is not faster and turns I/O errors into `SIGBUS`. Order HDD reads by `FIEMAP` offset; parallelize per device.
- Cache key `(dev, ino, size, mtime_ns, ctime_ns)` plus algorithm, seed, stage sizes in header. Record stat tuple per stage; drop files that change mid-scan.
- Actions: `FIDEDUPERANGE` (kernel compares bytes) is the safest; hardlinks share edits and metadata; never remove the last copy; deterministic logged keeper rule; plan/report then apply (fclones `group` vs `remove`).
- Hardlinks are not reclaimable; use `st_blocks`; skip holes with `SEEK_DATA/SEEK_HOLE`. Do not follow symlinks or cross mounts by default.
- CDC: Gear plus normalized chunking (FastCDC) reported about 10x faster than Rabin with similar dedup **[paper]**. restic Rabin 512 KiB/1 MiB/8 MiB. 1 TB at 8 KiB chunks is about 125M index entries. Multi-tenant CDC leaks content; use keyed chunkers and hashes.
- Perceptual hashes, MinHash, SimHash give candidates for human review, never auto-delete.
- Versions (late 2026): fclones 0.35.0, rdfind 1.8.0 (SHA-1 default), jdupes 1.30-1.31 on Codeberg, Krokiet is the maintained Czkawka GUI, xxHash 0.8.3, BLAKE3 1.8.x.
- Review severity: data loss (acting on partial or 64-bit hash without compare, last copy deleted, no re-verify, hardlinking edited files) > adversarial exposure > wrong results > performance.

## Wrong premises
- "64-bit xxHash is fine to delete on." About 2.7% collision at a billion files, and forgeable.
- "The hash is the bottleneck." Seeks and bytes read dominate.
- "MD5/SHA-1 are fine without an attacker." If anyone can place files, collisions are practical.
- "Same size and hash, so hardlink them." Hardlinks change semantics, not just storage.

## Check before claiming
- Compute collision probability for the actual largest same-size group with n and bit width.
- Benchmark on target storage with cold cache and the real size distribution; `iostat -x` for bytes per stage and queue depth.
- Fixtures: identical prefix/different suffix, hardlink sets, sparse and reflinked files, files modified between stages, permission errors, symlink loops.
