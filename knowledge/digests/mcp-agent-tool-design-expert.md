---
name: mcp-agent-tool-design-expert
description: MCP servers and agent tool APIs: spec revisions, transports, naming, schemas, recoverable errors, token budgets, idempotency, claims, events and waits.
digest_of: knowledge/mcp-agent-tool-design-expert.md
---

# MCP and agent tool design digest

**Authority:** MCP spec at a named revision (schema.ts, changelog) > official SDK source and Inspector > model-vendor tool-use docs > observed transcripts or evals > recall. "The spec says" and "models tend to" are different claims.

## Key facts
- Revisions: `2025-03-26` Streamable HTTP, OAuth 2.1, annotations; `2025-06-18` `structuredContent`, elicitation; `2026-07-28` current and breaking.
- `2026-07-28`: no `initialize` handshake; every request carries `_meta` `io.modelcontextprotocol/protocolVersion` and `clientCapabilities`; mismatch `-32022`; `server/discover` mandatory. `Mcp-Session-Id` removed: cross-call state is explicit server-minted handles as tool arguments (SEP-2567). POSTs carry `Mcp-Method`/`Mcp-Name` (mismatch `-32020`). SSE resumability removed: dropped stream means client re-issues, so mutating tools must be retry-safe.
- MRTR (SEP-2322): server returns `resultType: "input_required"` with `inputRequests`; client retries with `inputResponses`. Tasks are an extension (`tasks/get`, `tasks/update`; `tasks/result` gone). `CacheableResult` needs `ttlMs`, `cacheScope`; deterministic `tools/list` order helps prompt caches. Roots, Sampling, Logging deprecated.
- stdio: never write non-protocol bytes to stdout (top cause of "server disconnected"); logs to stderr. HTTP: validate `Origin`, bind localhost for local, audience-check tokens (RFC 8707), clients check `iss` (RFC 9207), no token passthrough. No new HTTP+SSE servers.
- Many hosts support tools only; degrade to tools-only. `resource_link` in results is the main token-budget tool.
- Aim for ~5-15 tools per focused server; thresholds are model-dependent, measure **[obs]**. Shape tools around tasks, not endpoints. `verb_noun` snake_case, namespaced, no near-synonyms; names `^[a-zA-Z0-9_-]{1,64}$` **[recall]**.
- Descriptions: what, when vs siblings, returns, side effects, preconditions, ID provenance; under a few hundred tokens. Flat params, `enum` for closed sets, semantic IDs over UUIDs, no booleans that switch operations.
- Annotations are host UX hints, not security; metadata is untrusted input.
- Errors: protocol errors (model often never sees) vs `isError: true` results (recoverable). Say what happened, why, next valid action, valid values, current state, retry-after. Never bare stack trace or "invalid input".
- Results: IDs plus names, next-action hints; `structuredContent` plus a text rendering. Cap results server-side and announce truncation in-band ("showing 50 of 1,240"). Opaque cursors, small pages.
- Mutations take `idempotency_key`, return original result on replay; optimistic concurrency with `version`/`etag`, conflict errors include current state.
- Workflows: server-enforced state machine; illegal transitions name legal ones. Leases via compare-and-set with TTL, heartbeat, release. Implementer cannot approve its own work.
- Long-running systems: command returns a handle; bounded `wait_for` returns event or `timed_out` with state and cursor; `events(after=cursor)`; structured `status`, never screenshots.
- Renames break prompts: ship `search_v2`, deprecate. Rerun evals on description edits.

## Wrong premises
- "More tools, more capable": selection accuracy and context cost degrade.
- "Wrap every endpoint": match agent tasks.
- "Terse error codes": model needs cause and next action.
- "Agent can poll the screen or tail logs": expose state, events, waits.
- "MCP sessions hold my state": gone as of `2026-07-28`.

## Check before claiming
- Protocol: spec text or Inspector/raw JSON-RPC session.
- Usability: 20-100 task eval, pass@1 and pass^k, tool calls, wrong-tool and invalid-arg rates, recovery rate, tokens, before and after, with users' models; read transcripts.
- Retry: dropped-stream test showing no duplicate effects.
