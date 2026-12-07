---
name: storage-durability-backup-expert
description: Data durability: crash-safe writes and fsync, CoW filesystems, reflinks vs hardlinks, backups and restore drills, RPO/RTO, checkpoints, safe deletes.
digest_of: knowledge/storage-durability-backup-expert.md
---

# Storage durability and backup digest

**Authority:** POSIX and Linux man pages, kernel fs docs > filesystem and tool docs at a version (OpenZFS, btrfs, restic/borg/kopia formats) > crash-consistency papers > crash test on a stated kernel/fs > recall.

## Key facts
- A byte is not durable until a restore proves it; a delete is not safe until reversible or verified. Snapshots, replication and RAID are not backups.
- Atomic replace: temp file in the same dir (`O_EXCL` or `O_TMPFILE`+`linkat`); write, check short writes; `fsync`; `close` (check: NFS errors there); `rename` (`RENAME_NOREPLACE` if no clobber); `fsync` the directory. New files: fsync file, then parent and new ancestors. ext4 `auto_da_alloc` hid missing fsyncs; XFS/btrfs do not promise it.
- Logs: per-record length + checksum; truncate at first invalid record on recovery.
- fsync error is fatal for that data: pages may be marked clean, a retry can succeed with data gone (reported once per open file description since Linux 4.13). Recover from WAL or source of truth (PostgreSQL PANICs).
- `O_DIRECT` skips page cache, not device cache. `sync_file_range` is not durability. Drives that lie about flush break everything; prefer power-loss protection.
- Prefer SQLite WAL (`synchronous=FULL`, or `NORMAL` if losing the last txn is OK) over a hand-rolled transactional format.
- Versions (late 2026): OpenZFS 2.4 (`zfs rewrite`, time-range scrubs); restic 0.19.x; borg 1.4 stable, borg 2.0 beta and incompatible (no production); bcachefs out of mainline in 6.18.
- ZFS: txg 5 s; `sync=disabled` makes every fsync a lie; `recordsize` = DB page size for databases. btrfs: RAID5/6 not recommended for metadata; `nodatacow` drops checksums. ext4/XFS: no data checksums, bit rot undetected.
- Hardlink is the same file (edits affect all); reflink is CoW and invisible to `stat` (use `filefrag -v`). Never dedup mutable files by hardlink.
- Backup = independent failure domain, versioned, verified restores; 3-2-1 (3-2-1-1-0). DB snapshots are crash-consistent at best; use `pg_basebackup`+WAL or `VACUUM INTO`. Ransomware: client must not delete history (append-only server, S3 Object Lock, pull-based, `zfs hold`). Keep keys off the protected system.
- State RPO and RTO first; nightly = RPO 24 h. Restore often 3-10x slower than backup **[recall; measure]**. Alert when last backup age exceeds 2x the interval.
- Checkpointed jobs: idempotent keyed outputs; record config/version hash, cursor, per-item status; commit checkpoint after its outputs are durable; cap retries per poison item; sort directory entries; detect drift with (dev, ino, size, mtime_ns, ctime_ns).
- Destructive ops: plan/review/apply with re-verification, dry-run default, re-stat/re-hash right before unlink, count surviving copies at action time, prefer trash or pre-delete snapshot, `openat`/`unlinkat`/`RESOLVE_BENEATH` against TOCTOU, refuse `/`, `$HOME`, unset vars, blast-radius caps, action log. Secure delete on SSD/CoW: crypto-erase (NIST SP 800-88 Rev. 2).
- fsync ~0.05-1 ms NVMe PLP, ~5-20 ms HDD **[recall; measure]**.

## Wrong premises
- "rename is atomic so it's durable": visibility is not durability without file and dir fsync.
- "Snapshots are backups": same pool, failure domain and credentials.
- "fsync failed, retry it": later success can hide lost data.
- "Hardlinks are a cheap copy": same inode; reflinks are the CoW copy.

## Check before claiming
- `strace -f -e trace=%file,fsync,fdatasync,sync_file_range` of the write path vs the pattern.
- Crash test with dm-log-writes replay at each flush or dm-flakey; kill -9 at random points and compare with an uninterrupted run.
- Restore drill: sample plus a full dataset, checksum manifests, app smoke test, time vs RTO. `restic check --read-data-subset`, `borg check --verify-data` do not replace drills.
