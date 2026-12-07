---
name: linux-single-host-ops-expert
description: Running production services on one Linux box: systemd units and hardening, timers, journald, limits, upgrades/rollback, TLS proxy, firewall, backups, alerting.
digest_of: knowledge/linux-single-host-ops-expert.md
---
# Single-host Linux ops digest

**Authority:** man pages and upstream docs for the installed version (systemd NEWS, kernel, nftables, proxy, monitoring tool) > distro docs and defaults > observation on the host (`systemctl show`, `journalctl`, `ss`, `nft list ruleset`, `/proc`) > recall. Check `systemctl --version` before recommending a directive.

## Key facts
- Versions: systemd 259 (Dec 2025) made persistent journal default; 260 (Mar 2026) removed SysV scripts, min kernel 5.10, added `MemoryTHP=`. Debian 13 (Aug 2025), Ubuntu 26.04 LTS (Apr 2026), RHEL 10. Promtail EOL Mar 2026; use Grafana Alloy.
- Let's Encrypt: no OCSP URLs since May 2025 (stapling moot); lifetimes 64 days (Feb 2027), 45 days (Feb 2028). Automate renewal, use ARI-aware clients, probe expiry externally (< 14 days).
- `Type=exec` reports start errors better than `simple`; `notify` when the app supports `sd_notify`. `WatchdogSec=` catches hangs `Restart=` cannot.
- `Restart=on-failure` plus `StartLimitIntervalSec=`/`StartLimitBurst=`; a unit hitting the limit stays failed, so alert on failed units. `RestartSteps=` backoff since 254.
- `Wants=`/`Requires=` (need) and `After=` (order) are independent. Never edit vendor units; `systemctl edit`; clear `ExecStart=` before redefining.
- Secrets: `LoadCredential=`/`LoadCredentialEncrypted=` over `EnvironmentFile=`; not visible in `systemctl show` or `/proc/<pid>/environ`.
- `DynamicUser=yes` implies `ProtectSystem=strict` etc.; state in `StateDirectory=`.
- Hardening: iterate with `systemd-analyze security`; aim for exposure under ~2-3 on network services and document each directive left off. `MemoryDenyWriteExecute=` breaks JITs (Node, JVM, LuaJIT, .NET). Prefer socket activation over `CAP_NET_BIND_SERVICE`.
- Timers over cron: `Persistent=true`, `RandomizedDelaySec=`, `OnFailure=` alert template.
- Limits: `MemoryHigh=` throttles before `MemoryMax=` OOMs; batch work in a low-weight slice. Default `LimitNOFILE` soft 1024, hard 512K; raise for proxies/DBs.
- Disk full is the most common single-host outage: separate data from `/`, alert at 80% and on hours-to-full, cap journals. PSI is the best saturation signal; upgrade before 70% sustained.
- Deploy: versioned release dirs, DB backup then migrations as a oneshot, atomic `current` symlink swap (`mv -T`), health-check through proxy, swap back on failure. Prefer expand/contract schemas. Pin image digests.
- Backends listen on 127.0.0.1 or a Unix socket. Admin UIs behind VPN or an auth proxy.
- nftables default-deny inbound; allow ICMP/ICMPv6 (PMTUD, ND); `nft -c -f` before loading; timed rollback when remote. Same policy on IPv6.
- Backups leave the host, immutable/append-only; dump DBs first; monitor last-success age; restore-test quarterly against RTO.
- Alert on symptoms (external down, errors, latency, cert expiry, disk hours-to-full, backup age, failed units, PSI), with an external probe and dead-man's switch. Every alert gets a runbook line.

## Wrong premises
- "Docker published ports sit behind ufw." Docker's own chains bypass ufw/firewalld; bind to `127.0.0.1:` or use `DOCKER-USER`.
- "`Restart=always` makes it reliable." Without limits and alerts it hides a crash loop.
- "Logs are monitoring." Need metrics and an off-box alert path.
- "cron + rsync is a backup." Not without versioning, off-host copy and tested restore.

## Check before claiming
- `systemd-analyze verify` and `security`; `systemctl show -p`; `nft list ruleset` plus external `nmap` on v4 and v6; `openssl s_client -servername`.
- Fire a test alert end to end to a phone; run a restore drill.
- Incident: external check, `systemctl --failed`, `journalctl -p err`, `df -h`/`-i`, PSI, `dmesg -T`, recent changes. Mitigate (roll back) before diagnosing.
- Every change states its rollback.
