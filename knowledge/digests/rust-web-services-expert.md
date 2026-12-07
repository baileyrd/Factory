---
name: rust-web-services-expert
description: Production Rust HTTP services: axum, actix-web, tower/hyper, extractors, error-to-status mapping, timeouts, backpressure, shutdown, tracing, systemd deploys.
digest_of: knowledge/rust-web-services-expert.md
---
# Rust web services digest

**Authority:** HTTP RFCs (9110, 9112/9113, 9457, W3C Trace Context) and systemd man pages > crate docs/source at the `Cargo.lock` version > observed tests, curl traces, load tests with stated parameters > recall.

## Key facts
- Versions (Nov 2026): axum 0.8.x (0.8.9, no 0.9), tower 0.5, tower-http 0.7 (new major; check CHANGELOG before porting 0.6), hyper 1.x, actix-web 4.x, opentelemetry 0.33 with tracing-opentelemetry 0.34 (versions must match exactly). Most broken snippets target axum 0.6/0.7.
- axum 0.8: paths `/{id}`, `/{*rest}`; old `/:id` panics at router build. No `#[async_trait]` on extractors. `Option<T>` needs `OptionalFromRequestParts`, so a malformed optional header is a rejection.
- One body extractor, last. `State` over `Extension` (runtime 500 on missing). `Json` rejections: 415, 400, 422. `DefaultBodyLimit` 2 MB for buffered extractors; streaming body unlimited without `RequestBodyLimitLayer`.
- `route_layer` runs only on matched routes (404s skip auth); `layer` wraps routes added before it. Fallible tower layers need `HandleErrorLayer`; tower-http `TimeoutLayer` is infallible.
- actix: one single-threaded runtime per worker, state per worker unless `web::Data<Arc<..>>`, own middleware trait. Choose axum for new services.
- Errors: domain enum without HTTP types; one `ApiError: IntoResponse`; `anyhow` only at the edge maps to 500, logged not returned. RFC 9457 problem+json with trace ID. 401 + `WWW-Authenticate`, 409 conflict, 412 ETag, 413, 422, 429/503 + `Retry-After`, 502/504 upstream. Never leak SQL, paths, traces. `CatchPanicLayer` panics are bug alerts; `panic = "abort"` bypasses it.
- Separate timeouts: handler, header read (hyper `header_read_timeout`, slowloris), body read, idle keep-alive, every outbound call and DB acquire/statement. Upstream timeouts must fit inside the request deadline.
- Backpressure: unbounded queue = memory leak with latency. `ConcurrencyLimitLayer` + `LoadShedLayer` (fast 503), bounded channels, pool sized to the DB. Limit ~ what downstream absorbs, not CPU count.
- Blocking work (argon2, sync I/O, rusqlite) to `spawn_blocking` (default 512) or a pool. No `std` mutex across `.await`.
- Shutdown: mark not-ready, stop accepting, cancel SSE/WebSocket via `CancellationToken`, drain `TaskTracker`, flush telemetry, all under a hard deadline below `TimeoutStopSec` (default 90 s). actix `shutdown_timeout` default 30.
- Tracing: span per request labeled with `MatchedPath`, never raw URI or user IDs. Call provider `shutdown()` or lose the tail.
- Config validated before binding; secrets via `LoadCredential=`.
- systemd: `Type=notify`, `READY=1` after bind; `KillMode=mixed`. Socket activation (`Accept=no`, fd 3 via `listenfd`) gives privileged ports and zero-downtime restarts; startup must be fast.
- Health: `/livez` no dependency checks, outside the limiter; `/readyz` checks deps with short timeout and cached result, flips 503 on drain.

## Wrong premises
- "Tokio times out slow requests." Nothing times out unless you add it.
- "`with_graceful_shutdown` drains everything." No deadline, does not cancel spawned tasks or long streams.
- "500 for every `Err`." 4xx caller fault, actionable; 5xx yours, no internals.
- "Liveness should check the DB." Outage restarts every replica in a loop.

## Check before claiming
- `oneshot` tests per `ApiError` variant, rejection schema, 413, timeout, `route_layer` vs `layer` 404s; over-the-wire tests for timeouts, HTTP/2, shutdown.
- Load: open model (`oha`, `k6`, `wrk2`; plain `wrk` has coordinated omission), report p50/p99/p99.9 and the limit in effect.
- `systemctl stop` during load proves zero-drop deploys.
- Debug: tokio-console, pool metrics, `journalctl -u`, flame graph.
