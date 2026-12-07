---
name: filesystem-io-performance-expert
description: Filesystem and storage performance for tools that walk, stat, read or hash millions of files: traversal order, caches, readahead, io_uring, device-aware parallelism.
digest_of: knowledge/filesystem-io-performance-expert.md
---
# Filesystem I/O performance digest

**Authority:** measurement on stated hardware/fs/mount/kernel with cache state > kernel and fs source, man pages, Microsoft Learn > maintainer writing > reference tool source (bfs, fclones, ignore, walkdir, fts) > recall.

## Key facts
- Metadata is the workload at 10^7 files: syscalls, distinct seeks and per-entry memory dominate, not bandwidth. Size parallelism to the device, not CPU count.
- Every number names device, fs/mount, file count and tree shape, cache state (cold, warm dentry/inode, warm page cache), OS and tool version.
- Rough costs: warm `statx` ~0.3-1 us; cold random read HDD ~5-12 ms, SATA SSD ~50-150 us, NVMe ~10-100 us, NFS/SMB 1 RTT plus server.
- 10^7 cold random stats on one HDD at ~8 ms is ~22 hours; ordering can cut it to minutes. Ordering beats thread count.
- A `PathBuf` per file is ~1.5-3 GB at 10^7; store a tree (parent index, interned name, ...).
- Linux: raw `getdents64` with a 64 KiB-1 MiB buffer (glibc uses 32 KiB **[recall]**). Use `d_type` to skip stats; handle `DT_UNKNOWN`. Work via `openat`/`statx` on dir fds; minimal `statx` mask.
- ext4 `dir_index` returns hash order: sort entries by `d_ino` before stat/open. XFS inode numbers approximate physical order. btrfs: `st_dev` differs per subvolume, identity is `(st_dev, st_ino)`.
- Dedup: group by size, then prefix hash, then suffix, then full content. HDD reads sorted by `FIEMAP` offset: fclones reported ~130 to ~2,400 transactions/s and found parallel HDD reads worse, so one thread per HDD.
- `POSIX_FADV_RANDOM` for probe reads, `SEQUENTIAL` for streaming, `WILLNEED` to prefetch, `DONTNEED` after each file to avoid cache pollution. `O_DIRECT` needs alignment; bad for small files. Prefer reused `read` buffer over mmap for hashing (faults, TLB, `SIGBUS`).
- Versions: `statx` 4.11; `cachestat` 6.5 **[recall]**; `RWF_DONTCACHE` posted for 6.14 **[recall: verify merge]**; no mainline io_uring getdents **[recall: verify]**.
- io_uring: batches open/statx/read/close; misses punt to io-wq. Blocked by default Docker seccomp, so always fall back. A 16-64 thread blocking `statx` pool often nears it on NVMe.
- Parallelism: single HDD 1 reader in physical order; SATA SSD 4-16 outstanding; NVMe 16-128; NFS 32-128 with READDIRPLUS; FUSE measure. Detect device per path via `st_dev` to `/sys/dev/block` and `rotational` (allow override); one pool per device.
- Windows: `NtQueryDirectoryFileEx` (10 1709+) or `GetFileInformationByHandleEx` give metadata without per-file opens, which cost tens of us to ms due to filter drivers/AV. `FSCTL_ENUM_USN_DATA` enumerates the MFT (elevated, no sizes).
- APFS clones share blocks; do not dedupe by size alone.
- Correctness: symlink-loop safety, no mount crossing unless asked, hard links via `(dev, ino)`, no blocking FIFO opens, tolerate vanished files, count `EACCES`/`ENOENT`.
- Severity: wrong result/data loss > hang > order-of-magnitude loss > memory blowup > constant factor.

## Wrong premises
- "More threads is faster": on one HDD parallel random I/O is usually slower.
- "readdir order is disk order": ext4 htree is hash order.
- "2 M files/s": almost always warm cache; cold is often 10-1000x worse.

## Check before claiming
- `hyperfine --prepare 'sync; echo 3 | sudo tee /proc/sys/vm/drop_caches'` for cold, `--warmup 3` for warm; it misses device and NFS server caches.
- Count work: `strace -c -f`, `perf trace -s`, `/proc/<pid>/io`, `iostat -x 1`, `biolatency`, peak RSS.
- Do the arithmetic: files x syscalls x unit cost per device and cache state.
- HDD at 100% util with low IOPS means seeks; NFS at low util with high latency means too little concurrency.
