---
name: windows-console-expert
description: Windows console internals: ConDrv, Win32 console API classic and VT, ConPTY, conhost/OpenConsole source, and console-server contracts.
digest_of: knowledge/windows-console-expert.md
---

# Windows console digest

**Authority:** microsoft/terminal source at a named commit > Microsoft Learn (learn.microsoft.com/windows/console) > recall. ConDrv IOCTLs, device paths and message layouts are mostly undocumented **[RE]**: not stable API.

## Key facts
- Eras: Win8+ ConDrv (console handles are real file handles); Win10 1809 ConPTY; same open code builds conhost and OpenConsole; 2024 "Goodbye VtEngine" (#17510); Win11 24H2 `AllocConsoleWithOptions`.
- Version-stamp every claim. Inbox `kernel32!CreatePseudoConsole` (inbox conhost, lags) and packaged `conpty.dll` + OpenConsole differ; say which a bug report used.
- ConDrv: the Reference handle keeps a session alive. ReadFile/WriteFile arrive as raw read/write; every `*Console*` API as user-defined with layer+index number and expected size (validate at this boundary).
- Parked waits (cooked read awaiting Enter, raw read on empty buffer) resume on input and cancel on handle close, disconnect or ctrl event; wait cancellation and reply ordering are among the hardest parts. One global console lock serializes I/O, input, render and signal threads: most "races" are lock-scope bugs.
- `GetConsoleMode` failing is the "is this a console?" check; `FILE_TYPE_CHAR` is not sufficient. `*A` APIs convert on the server by code page; UTF-8 split across writes must be buffered. Ctrl events go via user32/csrss, not ConDrv.
- Cooked reads (history, aliases, popups, tab completion) hold the oddest behavior. Wide-glyph `ReadConsoleOutput` round-trip is a minefield.
- VT output: StateMachine + `OutputStateMachineEngine` to `AdaptDispatch`; without VT, `WriteCharsLegacy` with delayed-EOL-wrap quirks. `DISABLE_NEWLINE_AUTO_RETURN` controls LF implying CR; post-#17510 ConPTY has an LF to CRLF quirk (read PR notes). win32-input-mode `CSI ?9001 h` encodes `CSI Vk;Sc;Uc;Kd;Cs;Rc _` for lossless key records.
- ConPTY flags: INHERIT_CURSOR 0x1, RESIZE_QUIRK 0x2, WIN32_INPUT_MODE 0x4, PASSTHROUGH_MODE 0x8 (experimental, not on Win10); verify against `consoleapi.h`. After #17510 API calls map straight to VT (`SetConsoleCursorPosition` becomes CUP); before, VtEngine diffed and re-emitted frames, so older ConPTY reordered output.
- Two-buffer problem: ConPTY and the terminal keep separate buffers that diverge on reflow, resize, width tables; motivates in-process ConPTY spec. `ReadConsoleOutput` reads ConPTY's buffer, not the terminal's.
- Hazards: INHERIT_CURSOR startup hang (DSR-CPR `CSI 6n` unanswered); `ClosePseudoConsole` deadlock unless output drained on its own thread; parent must close its ConPTY-side pipe ends or EOF never comes; client exit does not end the PTY; resize races.
- Replacement server contract: complete every message exactly once with right status and byte count, including disconnect/close/ctrl paths; validate every client length, rect, coord, handle, code page (clients untrusted); bound memory per client and wait; watch echo amplification; handle split surrogates, UTF-8, ESC and CRLF. Oracle: conhost under ConPTY (OpenConsole at a pinned commit), not windowed inbox conhost. Separate defects from parity gaps and recorded design decisions.
- New code: VT and ConPTY; legacy APIs only for compatibility.

## Wrong premises
- "ConPTY just forwards bytes": it hosts a full console server with its own buffer.
- "VT mode replaces the console API": the API remains and maps to VT.
- "conhost is deprecated": same code ships as OpenConsole.

## Check before claiming
- 30-line C or Rust probe with expected output per hypothesis; raw capture of both ConPTY pipes with non-printables escaped; existing ft_host/ut tests.
- Symptom to layer: hang = wait, lock, unanswered DSR, undrained pipe; garbled = code page, widths, LF/CRLF, VT mode; missing input = mode flags, quick-edit, win32-input-mode.
