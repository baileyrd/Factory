---
name: distributed-coordination-expert
description: Coordinating concurrent actors over shared state: CRDTs, leases with fencing, work claiming, path leases, admission control, idempotency, consensus.
digest_of: knowledge/distributed-coordination-expert.md
---
# Distributed coordination digest
**Authority:** proofs and formal models (TLA+, published guarantees) > independent testing (Jepsen, model checking, simulation) > reference source at a version (etcd, ZooKeeper, Automerge, Yjs, Loro, Postgres) > vendor docs > recall and blogs.

## Key facts
- Every correctness claim is relative to a stated failure model (crash-stop, crash-recovery, Byzantine) and timing model (clock drift bound, loss, duplication, reordering).
- Cheapest correct coordination wins: partition ownership, single writer or commutative ops first; then the existing database; consensus only for a single agreed order or linearizable decision across failures, via etcd/ZooKeeper/Consul or serializable transactions. Never write your own Paxos.
- Any actor can pause unboundedly (GC, VM migration, sleep) between check and act. NTP error is tens of ms and can step.
- Fencing: lock service issues a monotonically increasing token (ZooKeeper `zxid`, etcd `mod_revision`, DB row version); the resource rejects tokens lower than the highest seen. Without the resource checking, a lease protects nothing.
- Redlock has no fencing and relies on timing; use only for efficiency locks (rare double is harmless), not correctness locks.
- Lease TTL often 10-30 s, renew at 1/3 TTL or sooner, holder stops before its expiry estimate minus drift margin.
- Claim protocol: atomic `ready -> claimed` with owner, lease_until, fence+1 via `FOR UPDATE SKIP LOCKED`; heartbeat; complete with `WHERE owner=$me AND fence=$fence` (zero rows means you lost it); reaper requeues, dead-letters after max attempts. Transfer in one CAS.
- Path leases: hierarchical modes (IS, IX, SIX); normalize paths (case, symlinks, NFC vs NFD) or two actors lease one file under two names; renames lease both paths.
- Leases coordinate intent; CRDTs converge state. A CRDT can merge two agents' edits to one function into valid but wrong code.
- CRDTs give strong eventual consistency, not intent preservation; they converge to invalid app states unless validated. LWW silently drops concurrent writes. Test the interleaving anomaly (Fugue, YATA avoid most).
- Versions: Automerge 3.0 (July 2025) same file format as 2.x, over 10x lower memory; Yjs stable 13.6.x, v14 in RC; Loro 1.0 stable encoding 2024 **[recall: date]**.
- Exactly-once is effectively-once: at-least-once plus idempotent effects, or atomic consume+produce in one transactional system. Idempotency keys stored transactionally with the effect; same key, different payload is an error.
- Raft: 2f+1 nodes tolerate f failures, throughput bounded by the leader; store pointers, not bulk data. 2PC blocks if the coordinator fails.
- Bounded queues everywhere; Little's law L = lambda W.
- Review severity: safety (lost update, split-brain, double non-idempotent effect, correctness lock without fencing) > liveness (stuck claims, deadlock, starvation, retry storms) > unbounded resources > unstated or tight timing.

## Wrong premises
- "A TTL lock guarantees mutual exclusion." A paused holder wakes after expiry and writes; needs fencing.
- "Exactly-once delivery." Impossible in general.
- "CRDTs mean no conflicts." Convergence is not intent.
- "We need consensus." Usually a partition, a CAS on an existing DB, or a commutative design suffices.

## Check before claiming
- Give a concrete interleaving timeline (actors, pauses, clock readings, fence values) that breaks the design.
- Deterministic simulation (`madsim`, `turmoil`, `shuttle`, `loom`) or TLA+/PlusCal with TLC or Apalache.
- History checks: Knossos or Porcupine for linearizability, Elle for transactional anomalies.
- Fault injection (`SIGSTOP`, `faketime`, Toxiproxy); CRDT property tests with random delivery order and duplicates.
