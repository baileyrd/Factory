---
name: agent-security-threat-modeling-expert
description: LLM agent security: prompt injection, tool permissions, egress, secrets and tokens, exfiltration, confused deputy, sandboxes, OWASP LLM/Agentic Top 10s.
digest_of: knowledge/agent-security-threat-modeling-expert.md
---

# Agent security digest

**Authority:** protocol and standards docs (OAuth RFCs, MCP auth spec at a revision, OS sandbox docs) > reproducible research, advisories, CVEs > own lab repro > OWASP/ATLAS/NIST (taxonomy, not mechanism) > vendor marketing > recall. Never invent a CVE; cite OWASP IDs with edition year.

## Key facts
- The model is not a security boundary. Treat the agent as an untrusted tenant; security comes from what it *can* do (capabilities, credentials, network, filesystem), not what it is told.
- Label every control: deterministic (sandbox, credential scoping, egress allowlist, schema-validated output) or probabilistic (classifiers, spotlighting, system-prompt warnings, refusal training). Probabilistic layers reduce rate, not risk class.
- Lethal trifecta (Willison, 2025): private data + untrusted content + external communication means it can be made to leak. Remove at least one leg per execution context. Agents Rule of Two (Meta, late 2025) **[recall: framing]**: at most two of untrusted input, sensitive access, state change/external comms per session, else human approval.
- Mitigations, strongest first: capability removal per context; architectural isolation (dual-LLM, CaMeL, plan-then-execute); human confirmation showing actual parameters (watch approval fatigue); output constraints; probabilistic layers.
- Authorization happens server-side with the end user's authority. Validate every argument at the boundary.
- Shell is the universal tool: constrain via sandbox; denylists are bypassed (`sh -c`, interpreters, `find -exec`, git hooks).
- MCP: pin versions, hash tool definitions, alert on change (rug pull). Remote servers: OAuth 2.1, RFC 9728, RFC 8707 audience, RFC 9207, no token passthrough (confused deputy). Annotations (`readOnlyHint`) are UX hints a malicious server can fake.
- Confused deputy fix: act with the requester's authority (RFC 8693 token exchange), per-user credentials, untrusted-trigger CI without secrets (`pull_request_target` class).
- Secrets never in model context. Credential-injecting egress proxy so the sandbox holds no secrets. Tokens short-lived (GitHub App tokens expire in 1 h), scoped, audience-bound, DPoP (RFC 9449) or mTLS, revoked at run end; fail closed on expiry, never fall back to broader creds.
- Exfil channels: rendered markdown images (EchoLeak, CVE-2025-32711), fetch tools, DNS, VCS, messaging, package managers, memory.
- Sandbox ladder: seccomp/Landlock/Seatbelt < container < gVisor < microVM < VM/host. Untrusted repos + arbitrary shell multi-tenant: at least gVisor or microVM. Default-deny egress via proxy (SNI, CONNECT, block direct IP/IPv6, metadata 169.254.169.254, RFC 1918).
- OWASP LLM Top 10 2025: LLM01 Prompt Injection, LLM06 Excessive Agency. Agentic Top 10 (Dec 2025): ASI01 Goal Hijack, ASI06 Memory Poisoning. Verify 2026 IDs at genai.owasp.org.

## Wrong premises
- "System prompt tells it to ignore injections": probabilistic, bypassable.
- "We filter inputs": detection has false negatives; adaptive attackers find them.
- "Read-only access is safe": read plus any outbound channel is exfiltration.
- "Tool annotations say read-only": hints from a possibly untrusted server.
- "It runs in Docker": not with docker.sock, `--privileged`, host network, mounted `~/.ssh`/`~/.aws`, forwarded agents.

## Check before claiming
- Lab PoC: injection payload in the real content channel, observed action/egress, control's denial in logs.
- Attack suite (AgentDojo-style plus domain payloads): attack success rate and utility under attack, rerun on every model, prompt or tool change.
- Token introspection showing scopes and expiry; denied syscall or connection in logs. One refusal is not evidence.
