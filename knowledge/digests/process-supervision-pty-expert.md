---
name: process-supervision-pty-expert
description: Unix PTYs, sessions, job control, termios, hangup/EIO, reaping, pidfd, signal forwarding, restart policy, and ConPTY/portable-pty abstraction.
digest_of: knowledge/process-supervision-pty-expert.md
---

# Process supervision and PTY digest

**Authority:** POSIX 1003.1-2024 > platform man pages and kernel source (Linux `drivers/tty/`), Microsoft Learn for ConPTY > reference implementations (tmux, portable-pty, util-linux `script`, s6, systemd) > observation on a named OS/kernel > recall. Always name the platform.

## Key facts
- "Child exited", "slave closed" and "no more output" are different events. Reap every process exactly once; one owner per fd; never lose the last byte.
- Versions: Linux CLONE_PIDFD 5.2, pidfd_open 5.3, waitid(P_PIDFD) 5.4, close_range 5.9, cgroup.kill 5.14, PIDFD_INFO_EXIT 6.15 **[recall]**. glibc POSIX_SPAWN_SETSID 2.26.
- Between fork and exec in a multithreaded parent: async-signal-safe calls only (no alloc, locks, logging). Keep `pre_exec` minimal; avoid `forkpty` in threaded programs.
- Allocate with `posix_openpt(O_RDWR|O_NOCTTY|O_CLOEXEC)`, grantpt, unlockpt, `ptsname_r`; or Linux `TIOCGPTPEER` (4.13) in containers. Set `TIOCSWINSZ` and termios before spawn (else 0x0 or 80x24).
- Child order: `setsid`; `ioctl(slave, TIOCSCTTY, 0)` (BSD/macOS require it); dup2 slave to 0/1/2, close slave and master; reset signal dispositions and mask (they survive exec); exec.
- Master close hangs up the slave (SIGHUP). When every slave fd closes, Linux master reads return EIO (not 0); macOS/BSD 0 or EIO **[recall]**; treat both as end. Leaked slave fds (parent, grandchild, daemon) mean no end ever. Parent closes its slave right after spawn; everything O_CLOEXEC.
- Teardown: on exit record status, keep reading until EIO/0/POLLHUP, then close. Bound the drain (100-500 ms quiescence or hard cap) and report background holders.
- ConPTY: output pipe has no EOF on process exit. Wait process handle, drain on its own thread, call `ClosePseudoConsole` while draining (older builds block until consumed), join at EOF.
- termios: Linux canonical line buffer 4095 bytes; `ONLCR` gives `\r\n`; `IXON` lets Ctrl-S stall output; `ECHO` makes automation read its own keystrokes. `tcsetattr` succeeds if any change applied: re-read. Restore host raw mode on every exit path.
- SIGCHLD coalesces: loop `waitpid(-1, WNOHANG)` until 0/ECHILD, or wait per pid/pidfd if sharing the process. SIG_IGN/SA_NOCLDWAIT auto-reaps and inherits across exec. PID 1 must reap.
- PID reuse: never signal after reaping. Use CLONE_PIDFD (atomic) and `pidfd_send_signal`; FreeBSD pdfork; macOS kqueue NOTE_EXIT on unreaped pid; Windows hold the handle.
- PTY Ctrl-C is byte 0x03 written to the master; do not also send SIGINT. Stop: SIGTERM/SIGHUP, deadline, SIGKILL to group, reap. Process groups are escapable; cgroup v2 + `cgroup.kill` or Windows job objects (KILL_ON_JOB_CLOSE) contain trees.
- Restart: backoff with jitter and cap, intensity limit (N in T then escalate); exec failure (ENOENT/EACCES) never restart-loops; report it via an O_CLOEXEC errno pipe. Readiness is not liveness. Keep a ring buffer of last output.
- Abstraction: expose exit and output-end as separate events on every platform; Unix-shaped "EOF on exit" assumptions cause most cross-platform bugs. portable-pty reads block: a reader thread per PTY; drop slave after spawn.

## Wrong premises
- "Child exits so master gets EOF": EIO only after every slave fd closes; a leak means never.
- "Killing the child kills its children": signals hit one pid; groups are escapable; only cgroups/job objects contain.
- "SIGCHLD means one child exited": signals coalesce.
- "A PID identifies a process": only until reaped.

## Check before claiming
- 30-line reproducer under `strace -f -e trace=process,signal,ioctl`; `ps -o pid,ppid,pgid,sid,tpgid,stat,tty,args`.
- Final-burst test: child `printf 'x%.0s' {1..200000}; exit 3`, assert full byte count and status.
- Find slave holders: `ls -l /proc/<pid>/fd`, `lsof -p`.
