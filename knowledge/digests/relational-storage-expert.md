---
name: relational-storage-expert
description: SQLite and Postgres for app backends: schema and state modeling, safe migrations, WAL and locking, MVCC and isolation, indexes, pgvector and sqlite-vec.
digest_of: knowledge/relational-storage-expert.md
---
# Relational storage digest

**Authority:** official manuals (sqlite.org, PostgreSQL docs for the major version) > observation on the target version (`EXPLAIN`, `pg_locks`, two-connection repro) > access library source/docs at locked version > recall.

## Key facts
- The database enforces invariants: types, `NOT NULL`, `CHECK`, FKs, unique. Make illegal states unrepresentable, e.g. `CHECK ((state = 'running') = (lease_owner IS NOT NULL))`.
- Transitions are compare-and-set: `UPDATE ... WHERE id=$1 AND state='pending' RETURNING`; zero rows = lost race.
- Workers use leases with heartbeat and reaper. Postgres claim: `FOR UPDATE SKIP LOCKED` plus a partial index on pending. `LISTEN/NOTIFY` is not durable: always re-poll.
- Reliable "update DB and send message" = transactional outbox.
- Random UUIDv4 keys fragment B-trees; prefer identity or UUIDv7.
- SQLite vs Postgres: SQLite for single process, single host, zero ops; Postgres for multiple writer processes across hosts.
- SQLite per connection: `journal_mode=WAL`, `synchronous=NORMAL` (FULL if every commit must survive power loss), `busy_timeout`, `foreign_keys=ON` (off by default).
- SQLite: `BEGIN IMMEDIATE` for any write transaction. Long readers starve checkpoints and the WAL grows unbounded. Never WAL on NFS/SMB. Never `cp` a live DB: use `VACUUM INTO` or the backup API. Unsupported `ALTER` uses the 12-step rebuild.
- Postgres: long transactions hold back vacuum cluster-wide SERIALIZABLE and REPEATABLE READ require retry on `40001`.
- Lock levels: `ACCESS EXCLUSIVE` (most `ALTER`, `DROP`, `VACUUM FULL`) blocks reads; `CREATE INDEX` blocks writes; `CONCURRENTLY`/`VALIDATE` allow both. A waiting `ALTER` behind a long query blocks every new query: always `SET lock_timeout`.
- Safe forms: `CREATE INDEX CONCURRENTLY` (no tx; drop `INVALID` on failure); constant defaults are metadata-only (PG11+); `NOT NULL` via `CHECK ... NOT VALID`, `VALIDATE`, `SET NOT NULL`; FKs `NOT VALID` then `VALIDATE`; type change and rename via expand/contract
- Expand/contract: expand, batched resumable backfill, switch reads, enforce, contract in a later release. Previous app version must work on the new schema.
- sqlx: editing an applied migration fails startup (checksum); `-- no-transaction` first line for concurrent indexes.
- Index FK columns (Postgres does not).
- pgvector: opclass must match operator; selective filters plus HNSW return too few rows, use 0.8 iterative scans or partial indexes. Dimension limits **[recall: check README]**. Upgrade to 0.8.3 (HNSW vacuum corruption fix). sqlite-vec 0.1.x is brute-force exact. Measure recall@k vs exact.
- Versions (November 2026): SQLite 3.54.1 (WAL-reset corruption fixed in 3.53.0/3.51.3); bundled copies lag, check `sqlite_version()`. PG 18 stable **[recall for feature list]**; PG 19 GA planned 2026-11-19, confirm before 19-only features.
- Severity: data loss > unenforced invariant > deploy lock outage > BUSY/deadlock > perf.

## Wrong premises
- "`busy_timeout` makes SQLite concurrency safe": deferred read-then-write returns `SQLITE_BUSY` immediately.
- "Adding a column/index is always online in Postgres": see lock levels and the lock queue.
- "Down migrations make deploys reversible": reversibility comes from expand/contract; a contract down is a restore.
- "SERIALIZABLE means no retries": it means you must retry.

## Check before claiming
- A two-connection repro script for races, locks or double claims.
- `EXPLAIN (ANALYZE, BUFFERS)` / `EXPLAIN QUERY PLAN` on production-sized data, not 1,000 rows.
- Migration dry run on a restored backup with `pg_locks` joined to `pg_stat_activity`.
- Run the previous app's tests on the new schema.
