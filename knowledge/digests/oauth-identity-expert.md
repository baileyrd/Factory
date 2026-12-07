---
name: oauth-identity-expert
description: OAuth 2.x / OIDC for APIs and MCP servers: PKCE, client registration, MCP authorization, token validation and lifecycle, audience binding, vulnerabilities.
digest_of: knowledge/oauth-identity-expert.md
---
# OAuth and identity digest

**Authority:** published RFCs and final OpenID specs (RFC 9700 Security BCP overrides older RFC 6749 guidance) > MCP spec at a named revision (current 2026-07-28) > active IETF drafts at a cited revision > AS/library docs > captured exchanges > recall.

## Key facts
- Default flow: authorization code + PKCE S256, exact redirect URI match, short-lived audience-bound access tokens, rotated or sender-constrained refresh tokens. Implicit and password grants: never.
- OAuth 2.1 is still a draft (not an RFC as of November 2026): PKCE for all code clients, exact redirects, no tokens in query strings, public-client refresh tokens rotated or sender-constrained.
- Native/CLI: loopback redirect, any port (RFC 8252), no embedded webviews. Device grant is phishable. Service-to-service: client credentials with `private_key_jwt`/mTLS.
- Callback: validate `state` and `iss` (RFC 9207, simple string compare, error responses too) before redeeming. Codes single-use, short-lived.
- RFC 8414 inserts the well-known segment before the issuer path; OIDC appends it. Metadata `issuer` must exactly equal the derived issuer. RFC 9728 PRM `resource` must match the URL the client used.
- JWT validation (RFC 8725): algorithm allow-list per issuer (reject `none`, bind key type to alg), key by `kid` from the issuer's JWKS only (no `jku`/`x5u` unless allow-listed), exact `iss`, `aud` includes this resource, `exp`/`nbf` with at most 60 s skew, `typ: at+jwt`, then scopes.
- JWT access tokens revoke only at expiry: keep 5-15 min. Opaque tokens use introspection.
- Refresh rotation with reuse detection revokes the family; serialize concurrent refreshes per grant (or AS grace window). On 401 refresh once, then re-authorize; never loop.
- Without an `aud` restriction, a token for API A replays at API B. RS applies scope intersected with user permission.
- MCP 2026-07-28: server is a resource server, must publish RFC 9728 PRM; clients send RFC 8707 `resource=<canonical server URI>` in both authorization and token requests; Bearer header on every request; servers validate audience is themselves; token passthrough forbidden. stdio servers should not use OAuth. DCR deprecated in favor of CIMD; client order: pre-registered, CIMD, DCR (set `application_type`), prompt. Credentials keyed by issuer. Protocol is stateless.
- Insufficient scope: 403 `error="insufficient_scope"` with all needed scopes; step-up with the union of previous and challenged scopes, bounded retries. 401 missing/invalid, 400 malformed.
- CIMD/metadata/JWKS fetches are SSRF surfaces: HTTPS only, block private ranges, cap size/time.
- Never log tokens, codes, secrets or verifiers.
- Severity: token theft/account takeover > privilege escalation > token leakage > replay windows > interop failures > hygiene.

## Wrong premises
- "We validate the signature, so we're done": also `iss`, `aud`, `exp`, `typ`, alg allow-list, scopes.
- "PKCE is only for mobile": required for all code clients in 2.1; defeats code injection.
- "An MCP server can forward the user's token upstream": token passthrough, a confused deputy; use token exchange or its own client.
- "Long random refresh tokens are safe in the browser": rotate with reuse detection or DPoP-bind.
- "ID tokens are access tokens": ID tokens are for the client.

## Check before claiming
- Capture the flow (`curl -v`, devtools, proxy) and decode the token with fake values.
- Fetch the AS metadata and PRM documents and compare fields exactly.
- `invalid_grant` = code reused/expired, PKCE or redirect mismatch; `invalid_client` = auth method; RS rejection = audience, issuer, skew, alg or scope.
- Test tokens with one wrong property each get the right 401/403.
