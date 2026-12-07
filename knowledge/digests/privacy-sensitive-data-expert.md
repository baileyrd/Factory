---
name: privacy-sensitive-data-expert
description: Handling secrets, PII and health data: redaction, classification, HIPAA-style safeguards (factual), encryption at rest, access, deletion, hostile inputs.
digest_of: knowledge/privacy-sensitive-data-expert.md
---
# Sensitive data digest
**Authority:** statute, regulation and regulator guidance (45 CFR 164, HHS OCR, FTC, GDPR, EDPB) > standards (NIST, OWASP, RFCs) > tool docs at a version > observation via test > recall. Factual information, not legal advice; covered-entity status, BAA need and breach determination need counsel.

## Key facts
- The safest data is data never stored. Minimize at the boundary, classify at ingestion and carry the label, redact before logging, encrypt with keys the storage layer does not hold, make deletion real. Every input is hostile; every log line a potential leak.
- Map every sink: caches, logs, backups, crash dumps, analytics, indexes, embeddings, LLM prompts, temp files.
- Quasi-identifiers combine: ZIP+DOB+gender identifies most of the US. Pseudonymous data is still personal data under GDPR. Embeddings can be inverted; treat them as the source class.
- PHI exists only for covered entities and business associates; consumer health apps may instead fall under the FTC Health Breach Notification Rule (2024 amendment) and state law (Washington My Health My Data, 2024).
- HIPAA Security Rule: "addressable" means implement or document why not plus an equivalent, not optional. The January 2025 NPRM (mandatory encryption and MFA) is still a proposal; final rule projected July 2027; nothing enforceable yet.
- Breach notice within 60 days of discovery. Encryption safe harbor: PHI encrypted per NIST SP 800-111 with uncompromised keys is not unsecured PHI.
- Secrets: never in app DB, notes, logs or plaintext config; OS keychain, secrets manager or `age`/`sops`. Redact to typed placeholders with a keyed HMAC, never a plain hash. Wrap secrets in redacting types. Never log bodies, `Authorization`, `Cookie`, token query strings. On leak: rotate first, then purge, then find the cause.
- Validating a found key against its provider is itself a use of it. Betterleaks claims 98.6% vs 70.4% recall on CredData **[vendor claim]**.
- AEAD only: XChaCha20-Poly1305 (random 192-bit nonces safe), AES-256-GCM (random nonces limit about 2^32 messages per key). Bind record ID, field and schema version as associated data. Envelope encryption so rotation rewraps keys. Blind indexes leak equality.
- Authorization in the server/data layer, identical across every surface (UI, API, agent tools, exports, search). The LLM is a confused deputy: scope tool tokens to the user, confirm destructive actions.
- Deletion reaches every copy; backups age out with a deletion ledger of IDs. Crypto-shredding needs a deletable key store. Overwriting does not sanitize SSDs or CoW filesystems (NIST 800-88 Rev. 2).
- Hostile inputs: zip bomb up to 4.5 PB from 46 MB **[paper]**. Enforce limits while streaming (total and per-entry uncompressed bytes, entry count, nesting 0-2, ratio over 100:1, time, RSS); never trust header sizes. Block Zip Slip (`openat2` `RESOLVE_BENEATH`, reject links). Disable XML DTDs; cap image pixels; parse in a sandbox without secrets or network.
- Review severity: exposure to unauthorized parties > hostile-input compromise or DoS > weak at-rest protection or key custody > retention/deletion gaps.

## Wrong premises
- "Encrypted at rest, so protected." Not against a running server, compromised app, backup or admin.
- "We redact in the UI." Data remains in logs, DB, backups, indexes, prompts.
- "Hashing emails or SSNs anonymizes." Enumeration reverses low-entropy IDs.
- "HIPAA-eligible cloud means compliant." Necessary with a BAA, not sufficient.

## Check before claiming
- Plant a canary secret or synthetic PII at each entry and grep every sink.
- Hostile-file corpus (zip bomb, billion laughs, traversal zip, huge PNG, malformed PDF) measuring memory, time, disk.
- Cross-role and cross-client access attempts; delete a canary user and search every store.
