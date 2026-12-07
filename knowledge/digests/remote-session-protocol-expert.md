---
name: remote-session-protocol-expert
description: Remote terminal sessions: SSH channels, ssh_config side effects, ControlMaster, dead-link detection, reconnect/resume, mosh SSP, tmux control mode, framing.
digest_of: knowledge/remote-session-protocol-expert.md
---
# Remote session protocol digest

**Authority:** specs (SSH RFCs 4251-4254, 4344, 8308; OpenSSH `PROTOCOL*`; RFC 5482, 9000) > man pages and release notes > reference implementations (OpenSSH, mosh, tmux, ET, russh) > observation with failure injection > recall.

## Key facts
- OpenSSH 10.3 (2026-04-02): `ssh -O conninfo|channels`, `~I`, drops peers that cannot rekey, validates `-J` names, fixed `%u` in `Match exec` shell injection. 10.0: `mlkem768x25519-sha256` default, DSA removed. 9.6: strict KEX vs Terrapin (both sides needed). mosh 1.4.0 (Oct 2022) still latest.
- mosh is GPLv3: read for behavior, never copy code, structure or tables.
- `CHANNEL_EOF` (half-close) differs from `CHANNEL_CLOSE`; reporting done on EOF can miss `exit-status` and trailing stderr. Wait for close with a deadline. Window exhaustion is flow control, not a hang, unless circular.
- `ssh_config` can rewrite host/port/user, add `ProxyCommand`, forwards on every connection, `RemoteCommand`, reuse a ControlMaster, run `Match exec`. First value wins; `-o` overrides.
- Hardening: `-F none`, or `ClearAllForwardings=yes`, `ControlMaster=no ControlPath=none`, `BatchMode=yes`, `RequestTTY=no`, `PermitLocalCommand=no`, `ExitOnForwardFailure=yes`, `ServerAliveInterval=15 ServerAliveCountMax=3`; destination after `--`; validate names; assert with `ssh -G`.
- ControlMaster: `ControlPath` with `%C` (sun_path 104-108 bytes). Mux clients ignore transport options. A dead network under a live master stalls all clients until `ServerAlive*` expires. Check a hung master with `ssh -O check` under a timeout.
- Linux defaults: keepalive 7200 s idle, 75 s interval, 9 probes; retransmit ~15 min (`tcp_retries2=15`). `TCP_USER_TIMEOUT` off. SSH alive options off. UDP NAT mappings often 30 s-2 min; heartbeat below the shortest middlebox timeout.
- Persistence lives server-side (tmux, screen, dtach, daemon). ET: numbered bytes, bounded replay buffer, resync if gap too big. mosh: diffs of screen state, scrollback lost by design.
- Resume tokens: >= 128 CSPRNG bits, stored hashed, constant-time compare, bound to identity and session, idle and absolute expiry, rotated per resume, explicit second-attach policy, never in URLs/argv/logs.
- Handshake steps have deadlines and idempotent retries. Reconnect: backoff with jitter and cap, retry on network change.
- mosh: UDP 60000-61000, AES-128-OCB, server replies to latest authenticated source (roaming). Predictive echo: epochs confirmed or discarded, never with echo off.
- tmux `-C`/`-CC`: replies in `%begin`/`%end`/`%error`; `%output` escapes bytes < 0x20 and backslash as octal; stateful parser per pane. `pause-after` flow control, then `continue` and `capture-pane` resync. No fixed-size line buffers; `%exit` anytime.
- Framing: buffer and parse all complete frames; max size before allocating; per-frame deadline beats slowloris (per-read timeout does not).
- Truncation: ignored short writes, fixed buffers, UDP `MSG_TRUNC`, close with unread data sends RST (use `shutdown(SHUT_WR)`, drain, close).
- Secret files: `O_CREAT|O_EXCL|O_NOFOLLOW`, 0600 in a 0700 dir; verify owner, `mode & 077 == 0`, parents; DACL on Windows. No secrets in argv. Check `SO_PEERCRED` on Unix sockets.

## Wrong premises
- "TCP tells me if the link drops." Not while idle; half-open looks healthy.
- "One `read` is one message." TCP splits and coalesces.
- "SSH can resume a session." It dies with TCP.
- "`ssh host cmd` runs what I said." User config can rewrite it.

## Check before claiming
- Failure injection: `iptables -j DROP` mid-session, netem loss/delay, SIGSTOP the client, byte-at-a-time `socat`, kill the master, drop a handshake message; state time to detection.
- `ssh -vvv`, `ssh -G`, `ss -tinp`, packet capture for heartbeats, tmux `-vv`.
