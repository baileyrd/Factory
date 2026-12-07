---
name: typescript-web-ui-expert
description: TypeScript web UIs for internal and developer tools: framework choice, state, typed API clients, SSE/WebSocket, accessibility, Vite, testing.
digest_of: knowledge/typescript-web-ui-expert.md
---
# TypeScript web UI digest
**Authority:** web specs (WHATWG HTML/DOM/Fetch, EventSource, RFC 6455, WCAG 2.2, WAI-ARIA 1.2 and APG) > official framework/tool docs at the lockfile version > observation (test, axe, Performance trace, bundle analysis) > recall.

## Key facts
- Smallest UI that does the job. Server-rendered HTML plus htmx or Datastar beats an SPA for most forms/tables/status tools; SPA for heavy client interaction (drag/drop boards, editors, offline), using the team's existing framework. Skip meta-frameworks and SSR unless needed. Justify every dependency.
- Versions (Nov 2026): TypeScript 7.0 (Go compiler, about 8-12x faster, `strict` default, no stable programmatic API until 7.1; embedding tools may need `@typescript/typescript6`). Vite 8 (Rolldown for dev and build, ESM-only, Node 20.19+/22.12+). Vitest 5, Playwright 1.64, React 19.3, Svelte 5.57, Vue 3.5, Solid 2.0 in RC, htmx 2.0.x `latest` with 4.0 on `next` (2 supported indefinitely).
- htmx 4: `fetch()`, attribute inheritance opt-in (main migration burden). Do not port 2 to 4 without a reason.
- State: server state in a query cache (TanStack Query), URL state in the URL, local in components, a small store only for shared client-only state. Optimistic updates roll back on error and send a version/ETag so the server can reject stale writes (409/412).
- React: `useEffect` syncs with external systems only; derive during render; stable data-ID keys; virtualize above a few thousand rows; Strict Mode double effects catch SSE/WebSocket leaks. Solid: never destructure props. Svelte 5: `$effect` must not write state it reads.
- Types are erased at runtime: validate untrusted or skew-prone responses (Zod); treat enums as open. Prefer `openapi-typescript` + `openapi-fetch`; commit the spec, regenerate in CI with `git diff --exit-code`, never hand-edit generated files. Model RFC 9457 errors as a typed union.
- SSE for server-to-client streams: send `id:`, `retry:`, heartbeat every 15-30 s, disable proxy buffering; replay from `Last-Event-ID` or send reset and refetch. `EventSource` cannot set headers. HTTP/1.1 caps about 6 connections per origin. WebSocket: own reconnect with jitter, app-level pings, check `Origin`, no tokens in URL. Polling fine at 10 s or more with ETag.
- Live consistency: snapshot with cursor, subscribe from it, apply idempotently by ID + version, refetch on gaps, show connection state, batch per animation frame.
- Accessibility is correctness: native elements first; drag-and-drop needs a non-drag alternative (SC 2.5.7); targets 24x24 px; contrast 4.5:1 text, 3:1 UI; not color alone; throttled polite live regions. Automated tools catch roughly a third to a half **[recall]**.
- Build: `tsc --noEmit`/`svelte-check` separately (Vite only strips types); `VITE_` vars are public; hashed assets `immutable`, `index.html` `no-cache`. Aim under 200 kB gzipped JS for an internal SPA.
- Review severity: security (XSS, token exposure, CSRF) > data integrity (lost, duplicated, stale updates; optimistic without rollback) > a11y blockers > broken states > performance.

## Wrong premises
- "We need a state library." Most state is server, URL or local.
- "SPA required for interactivity." Hypermedia covers most internal tools.
- "TS types validate responses." Erased at runtime.
- "ARIA makes it accessible." Native elements first; bad ARIA is worse than none.
- "WebSockets for live updates." SSE is simpler for one-way streams.

## Check before claiming
- Minimal repro, Vitest or Playwright test (role locators, no `waitForTimeout`, against production build), axe-core run.
- `vite build` size report; Performance trace on target data volume for "faster" claims.
- Test SSE reconnect by aborting the stream; out-of-order and duplicate events; reconnect with and without replay.
