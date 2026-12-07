---
name: agent-memory-modeling-expert
description: Long-term memory for LLM agents: fact extraction, dedupe, provenance, supersession, temporal validity, entity resolution and memory evals.
digest_of: knowledge/agent-memory-modeling-expert.md
---
# Agent memory digest
**Authority:** peer-reviewed papers and benchmark definitions > reference code at a named version (Graphiti, Letta, Mem0, A-MEM) > reproducible runs with stated dataset and judge > vendor blogs and leaderboards (tier 4 even when citing a paper) > recall.

## Key facts
- Memory is a data-quality problem before a retrieval problem. Atomic, attributed, time-scoped facts with explicit supersession beat larger stores of summaries.
- Episodes are the source of truth; semantic facts are derived and point back, so the layer can be rebuilt with a better extractor.
- Atomic fact: one subject, predicate, object, plus qualifiers, modality (stated/inferred/hypothetical/planned), confidence, evidence span with message ID. Store absolute dates, not relative text.
- Extract only what the speaker asserts; keep assistant claims separate or hallucinations become facts.
- IDs, `recorded_at` and versions come from code, never the LLM. The LLM may propose `valid_from` with confidence.
- Declare cardinality per predicate: the most effective contradiction rule (functional `employer` conflicts, multi-valued `knows_language` does not).
- Supersede, never delete: old fact gets `superseded_by`, `invalid_at` (world time) and `expired_at` (system time). Graphiti sets old `invalid_at` to new `valid_at`.
- Bi-temporal model (valid time + transaction time) enables "as of" debugging queries.
- Staleness is per predicate class; store `review_after` or a half-life. Decay affects ranking, not deletion. Generative Agents recency decay 0.995 per hour **[recall: constant]**.
- Retrieval must not count as confirmation; track `last_confirmed_at` separately or wrong facts self-reinforce.
- Merges are deterministic, reversible (logged event), keep both provenances, never cross tenants. False merges are worse than missed duplicates.
- Unresolvable conflicts: keep both, mark `disputed`, surface at retrieval.
- Graphs pay off for multi-hop and relationship change; for single-hop preference recall a fact table with entity IDs is simpler and as accurate. Unbounded LLM predicates cause synonym sprawl.
- Consolidation output is derived, cites inputs, is idempotent, labeled `inferred`, and runs off the latency path.
- Filter (tenant, scope, validity, type) before ranking. Abstain when nothing passes threshold.
- Review severity: silent corruption (false merge, overwrite, assistant claims as user facts, cross-tenant leak) > wrong current answers > missing provenance/time > recall gaps > cost.

## Wrong premises
- "Embed every message, retrieve top-k." That is transcript retrieval: no updates, contradictions or time.
- "Summaries are memory." They lose provenance and cannot be partially superseded.
- "Delete the old fact when it changes." Loses history and "what did we decide before?".
- "Bigger context removes memory." Accuracy degrades with length; no knowledge updates; cost.
- "LoCoMo X% means production-ready." Setup variance between vendors exceeds gaps between systems.

## Check before claiming
- LongMemEval (Wu, ICLR 2025): 500 questions incl. knowledge updates and abstention; S variant about 115k tokens, about 40 sessions. LoCoMo (ACL 2024) up to about 35 sessions, weak on updates. NIAH/RULER/BABILong do not measure cross-session memory.
- Compare only numbers run under one harness with stated judge, answer model and dataset version.
- Longitudinal replay: measure fact precision, duplicate rate, active contradiction rate (about zero), stale-active rate, provenance coverage; re-run monthly for drift.
- Debug by tracing answer to memories, facts, evidence spans, extraction run; ablate one stage at a time (gains mostly from extraction and supersession).
