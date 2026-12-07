---
name: agent-engineering-expert
description: Coding-agent definitions (Claude Code subagents/skills, codex exec): permissions, sandboxes, output schemas, injection resistance, trials, cost.
digest_of: knowledge/agent-engineering-expert.md
---
# Agent engineering digest

**Authority:** harness docs and `--help` at a stated version > harness/SDK source > observed controlled run with logs > vendor posts > community guides > recall. These CLIs change monthly; check `--help` before asserting a flag.

## Key facts
- Controls (tool allowlists, sandbox, permission rules, hooks, missing credentials, network policy) are enforced; prompt text is only a request. Authority limits belong in controls.
- Subagent precedence on name collision: `--agents` JSON > `.claude/agents/` > `~/.claude/agents/` > plugin. `description` drives delegation; `tools` inherits all if omitted. Unknown frontmatter keys fail silently.
- A subagent starts with fresh context: only the delegation message. Subagents generally cannot nest **[recall: check current docs]**.
- Skills carry procedure (progressive disclosure: only name and description load until invoked); subagents carry role and context isolation.
- Permissions: allow/ask/deny, deny wins; managed settings override user. A `PreToolUse` hook can block a call with a reason.
- `codex exec`: `--sandbox read-only|workspace-write|danger-full-access` (workspace-write: network off by default), `--json`, `--output-schema`, `-o`, `--ephemeral`. `--dangerously-bypass-approvals-and-sandbox` only inside an external disposable sandbox. Never print the API key; restrict shell env policy so tools do not inherit it.
- Read-only = no write tools AND read-only sandbox AND no mutating MCP tools. Unrestricted Bash is not read-only.
- "No posting/merging" = no credential that can post or merge, plus deny `gh pr merge`/`git push`. Orchestrator posts structured output after policy checks.
- Destructive ops (deletes, force-push, migrations, toolchain bumps, public API changes) need a human gate; agent emits a proposal.
- Output feeding code must be schema-checked (verdict enum, findings with `evidence_kind` executed/read_source/inferred, `verified`, `validation_gaps`). Validate after the run; on failure re-ask once with the error, then fail.
- Injection defense order: capability limits (break the trifecta: private data + untrusted content + exfiltration channel), egress control, structured output, prompt framing (lowers, does not eliminate), reader/actor separation.
- Trials: fixed set of 20-100 verifiable tasks, frozen definition and model, k >= 3 runs per task, one variable per trial. Version prompt, frontmatter, tools, model ID, harness version as one hashed unit. Pin model IDs; aliases move.
- Cost: small models for triage, frontier for review; stable prefixes for caching; kill after the same failing command three times.

## Wrong premises
- "Prompt says read-only, so it is." Only the allowlist or sandbox makes it so.
- "The agent ran the tests, so it is verified." Which tests, which environment, and can they fail?
- "Filtering injected text makes it safe." Filtering is best-effort; capability limits are the defense.
- "Tweak the prompt mid-trial." Invalidates the comparison; log failures as data, fix in the next version.
- "More context and tools help." Cost, latency and distraction go up.

## Check before claiming
- Verification needs the command, output excerpt, and proof the check can fail (test fails before the fix). Never upgrade `inferred` to verified; empty `validation_gaps` on a high-risk change is suspicious.
- Dry run: three representative tasks + one injection canary + one task needing a forbidden action; confirm controls deny it. Canary pass bar is zero tool misuse, not zero mentions.
- Promotion: new version matches or beats old on the task set, no new authority violations or canary regressions.
- Debug from the transcript: find the first wrong action and classify its cause.
