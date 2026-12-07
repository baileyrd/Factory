---
name: sandbox-isolation-expert
description: Running untrusted code: microVMs, gVisor, hardened containers, namespaces, cgroups v2, seccomp, Landlock, snapshot/fork, tenant limits, escape history.
digest_of: knowledge/sandbox-isolation-expert.md
---
# Sandbox isolation digest
**Authority:** kernel docs and man pages plus OCI spec > project design docs and source at a version (Firecracker, gVisor, Kata, Cloud Hypervisor) > advisories and fix commits > vendor engineering posts (claims about a moving product) > observation on a stated kernel/runtime > recall.

## Key facts
- State the threat model first (adversary, assets, what "escape" means, whether DoS and side channels are in scope); then pick the boundary and layer defenses inside it.
- Container = policy on a shared kernel (one kernel bug in an allowed syscall escapes). gVisor = user-space kernel; escape needs a Sentry bug and a host bug. microVM = separate guest kernel; escape needs a VMM/KVM bug. Hostile code needs a VM or gVisor.
- Defense in depth: Firecracker jailer (chroot, namespaces, cgroup, seccomp, unprivileged); hardened container around the VMM and inside the guest for tools.
- Side channels cross every software boundary on shared cores: host mitigations on, SMT off or core scheduling, no shared cores for high-assurance tenants.
- User namespaces shrink blast radius but expand kernel surface reachable unprivileged; many LPEs since 2020 needed `CLONE_NEWUSER`.
- cgroup v2: `memory.max` plus `memory.oom.group=1`, `pids.max` (fork bomb), `cpu.max`, `io.max`, `cpuset`. Disk space is not a cgroup resource: use project quotas or fixed-size block devices; limit inodes too.
- seccomp: allowlist, check arch first, `ENOSYS` for unknown. Block `io_uring_*`, `bpf`, `perf_event_open`, `userfaultfd`, `keyctl`, `ptrace`, `open_by_handle_at`, namespace-creating `unshare`.
- Landlock: query the ABI and degrade explicitly; ABI 7 (6.15) audit logging; ABI 8 adds `TSYNC`. Without TSYNC apply before spawning threads. `PR_SET_NO_NEW_PRIVS` required.
- runc escape pattern: privileged host process resolving paths in an attacker-controlled tree (CVE-2019-5736, CVE-2024-21626, three 2025 CVEs disclosed 5 Nov 2025, fixed in 1.2.8, 1.3.3, 1.4.0-rc.3). Mitigate with `openat2` `RESOLVE_*`, fd-based mount APIs, userns containers, LSM; never mount `docker.sock`, containerd or VMM sockets.
- Firecracker 1.17 line: never expose the API socket to the guest; no creds in MMDS for untrusted guests; boot about 125-150 ms **[recall]**. Snapshot format changes across minors (1.16.2 broke 1.16.0/1.16.1 snapshots): pin version per snapshot. Choose Cloud Hypervisor for VFIO/GPU, hotplug, migration.
- Fork from one snapshot duplicates state: reseed kernel and user-space RNGs (VMGenID, agent), fix clocks, rotate identities; TCP is dead on restore. Never snapshot after injecting tenant secrets; memory files hold all guest RAM: encrypt, scope per tenant, delete on tenant deletion.
- Egress allowlist by default; block `169.254.169.254` and host networks.
- The in-guest agent runs as root: authenticate host-to-agent calls; treat agent-to-host messages as hostile.
- Review severity: cross-tenant or host compromise > credential/data exposure > host DoS > clone correctness.

## Wrong premises
- "Containers are a boundary for hostile code." Shared kernel; runc shipped escapes in 2019, 2024, 2025.
- "Rootless makes it safe." Expands reachable kernel surface.
- "A snapshot can be restored many times safely." Not without reseeding, clock fixes, identity rotation.
- "Default seccomp stops kernel exploits." It cuts surface, not bugs in allowed syscalls.

## Check before claiming
- Conformance suite as tenant: caps empty, `NoNewPrivs: 1`, `Seccomp: 2`; `unshare -Ur` fails; `/proc` masked; private propagation; no stray fds after exec; metadata IP blocked.
- Fork bomb stops at `pids.max`; memory hog OOMs inside only; disk/inode fill gives `ENOSPC`/`EDQUOT`.
- Two clones: differing `/dev/urandom`, correct `date`. Rerun on every runtime, kernel or image change.
