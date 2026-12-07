---
name: api-contract-evolution-expert
description: Changing shared APIs without breaking consumers: versioning, compatibility direction, deprecation, schema evolution, contract tests, deploy order.
digest_of: knowledge/api-contract-evolution-expert.md
---
# API contract evolution digest

**Authority:** governing spec (OpenAPI 3.2/3.1, JSON Schema 2020-12, protobuf, Avro, RFC 9110/9457/9745/8594) > project policy and machine-checked contract (committed spec, Pact broker, schema registry) > observed traffic > recall.

## Key facts
- Backward compatible = new producer works with old consumers' data. Forward compatible = old reader tolerates newer writer. Always state which, and the deploy order that needs it.
- Hyrum's law: ordering, timing, error text, defaults, pagination, rate limits and auth scopes are contract in practice.
- Breaking: remove/rename/retype a field; new required request field; narrowing request validation; required to optional/nullable in a response; changed default; changed error status or `code`; new 4xx for previously accepted input; new enum value for closed-enum readers.
- Safe: add optional field (tolerant readers), add endpoint.
- Expand/contract: expand (emit and accept both) > migrate (move consumers, usage to zero) > contract. Never expand and contract in one deploy; each phase must survive rollback of either side.
- Deploy order: new optional request field, producer first. Removing a response field, consumers stop reading first. Tightening validation, consumers comply (measured) first. Check the 2x2 old/new producer x consumer matrix; monorepo commits are not atomic deploys.
- Tolerant reader: ignore unknown fields (no `deny_unknown_fields` on responses), open enums (`#[serde(other)]`, default branch), opaque cursors, branch on error `code`/`type` never text.
- `additionalProperties: false` / `unevaluatedProperties: false` on response schemas makes every new field breaking; use only on request schemas you own. Overlapping `oneOf` needs a discriminator.
- OpenAPI 3.0 `nullable` vs 3.1+ `type: [T, "null"]`.
- Protobuf: never change a field number or wire type, never reuse one (`reserved`); first enum value `*_UNSPECIFIED = 0`; renames break JSON mapping.
- Avro: added field needs a default. Registry `BACKWARD` = consumers upgrade first, `FORWARD` = producers first, `*_TRANSITIVE` checks all prior versions.
- Events outlive deploys (retention, DLQ, replay): consumers read every version still in the log; put schema version in the envelope.
- Deprecation: `Deprecation` (RFC 9745), `Sunset` (RFC 8594, not before deprecation), `Link rel="deprecation"`, spec `deprecated: true`. Remove at measured zero usage, after brownouts; 410 not 404.
- Versioning: internal, evolve in place plus contract tests; public, URI major only for true rewrites; date-based only if you can maintain the transform chain. A version bump means operating two contracts.
- Capabilities: unknown ones ignored, absence means unsupported.
- Severity: silent misinterpretation > hard break > break under one deploy order > Hyrum consumers > missing deprecation signal.

## Wrong premises
- "Adding a field is always safe": not with strict deserialization, `additionalProperties: false`, or a new required request field.
- "Adding an enum value is additive": breaks exhaustive switches and generated closed enums.
- "Just bump to /v2": two APIs, every consumer migrates, still need a sunset.
- "Consumer-driven contracts replace schema checks": they cover only declared usage; use both.

## Check before claiming
- `oasdiff breaking old.yaml new.yaml` or `buf breaking --against`, diffed against the last released spec, not `main` HEAD.
- Pact `can-i-deploy --to-environment production` against recorded deployments; selectors `mainBranch`, `deployedOrReleased`.
- Replay a recorded payload through the old client; Schemathesis for drift.
- Access-log query proving zero readers of a field before removal.
