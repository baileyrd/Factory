---
name: retrieval-search-expert
description: Retrieval for LLM systems: embeddings, hybrid BM25 plus vector search, RRF, reranking, chunking, embedding serving, vector indexes and retrieval evals.
digest_of: knowledge/retrieval-search-expert.md
---
# Retrieval and search digest
**Authority:** own eval on representative labeled queries > papers and benchmark definitions > library/server docs and source at a version > leaderboards (MTEB) at a stated date and subset > vendor blogs > recall.

## Key facts
- Hybrid lexical plus dense with a reranker is the robust default. Chunking and query formulation usually matter more than the index. Most "bad embeddings" bugs are pipeline bugs: mismatched model, missing prefix, silent truncation, unnormalized vectors.
- Never mix vector spaces: one index = one model, revision, pooling, normalization, prefix scheme, dimension. Store these (plus server, quantization, max tokens, chunker version) as index metadata; check on every write and query.
- Typical: 50-200 candidates per path, rerank 50-100, send 5-20 to the LLM.
- BM25 `k1` about 1.2, `b` about 0.75. SQLite FTS5 `bm25()` is lower-is-better. Postgres `ts_rank` is not BM25. Identifiers need custom tokenization plus an unstemmed exact field.
- Asymmetric models need prefixes (E5 `query: `/`passage: `, Nomic `search_query: `/`search_document: `, Qwen3 query-side instruction); same scheme at index and query time.
- Normalized vectors: cosine, dot and L2 rank identically. Re-normalize after Matryoshka truncation; never truncate non-MRL models. Binary quantization (32x smaller) needs rescoring over oversampled candidates.
- Ollama `/api/embeddings` is legacy, `/api/embed` current (returns L2-normalized). `num_ctx` default can be below native window **[recall: per-model defaults vary]**.
- RRF `sum 1/(k + rank)`, k = 60; rank-based, no score calibration. Weighted fusion only after tuning on labels.
- Chunking default: structure-aware, about 200-500 tokens, 10-20% overlap; tune by eval. Prepend title and section path. Rerankers truncate long chunks. Version the chunker; changes mean re-index.
- Flat search fine to about 10^5-10^6 vectors and is the ANN recall baseline. ANN recall@10 vs exact should be 0.95 or more. IVF degrades on distribution shift.
- pgvector 0.8.x: opclass must match operator (`<->`, `<#>`, `<=>`) or the index is unused; post-filter underfills `LIMIT`; 0.8.0 iterative scans fix that; `hnsw.ef_search` at least `LIMIT`. Dimension limits 2,000 `vector`, 4,000 `halfvec` **[recall]**.
- sqlite-vec stable 0.1.x is brute force; 2026 ANN alphas are unstable.
- Tenant isolation is a hard filter or separate index, never a ranking feature. Route counts, aggregates and exact lookups to SQL.
- Review severity: correctness and isolation (mixed spaces, tenant leakage, truncation, wrong prefixes) > recall-bounding (no lexical path, ANN recall under 0.9, filter underfill) > ranking quality > cost/latency.

## Wrong premises
- "Top of MTEB means best for us." Averages across tasks, with contamination and domain gaps; check Retrieval nDCG@10 for your language and date it.
- "Vector search replaces keyword search." BM25 wins on IDs, codes, names, rare terms.
- "Bigger chunks are better." Recall and precision drop past a point.
- "Cosine vs dot doesn't matter." Only true for normalized vectors.
- "Swap the model, keep the index." Re-embed everything.

## Check before claiming
- Cross-server cosine test: embed 20 texts via both paths; expect above 0.99, else separate indexes.
- Baselines on a frozen 100-500 query labeled set: BM25, dense, hybrid RRF, plus reranker; recall@k at candidates, nDCG@10 final, bootstrap CIs, per-query diff, one variable at a time. Synthetic queries skew lexical.
- ANN vs flat recall sweep over `ef_search`/`probes`; `EXPLAIN ANALYZE`; check `norm(v)`; token-count chunks against limits.
- Debug a failing query stage by stage (corpus, chunk, BM25, dense, fusion, rerank, context); first drop-out is the bug.
