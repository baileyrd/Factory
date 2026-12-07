---
name: terminal-emulation-expert
description: Terminal emulator cores: VT/xterm parsing, state semantics, grid/scrollback/reflow, Unicode width and graphemes, SGR, reply safety. For "what should the terminal do with these bytes".
digest_of: knowledge/terminal-emulation-expert.md
---
# Terminal emulation digest

**Authority:** xterm behavior and `ctlseqs` > DEC VT manuals and ECMA-48 > protocol owners' specs (kitty keyboard/graphics, Contour modes 2026/2027, OSC 8, terminal-wg) > reference implementations (Ghostty, WezTerm, Alacritty, kitty, foot, VTE) > recall.

## Key facts
- The emulator is a deterministic function from bytes to grid, cursor, modes and replies, given size, Unicode version, ambiguous-width setting and mode 2027 state. Never the font: font-dependent state is a bug.
- Parser follows Paul Williams' DEC state machine. CAN/SUB abort, ESC restarts, C0 controls execute inside CSI (`CSI 1 ; \n 2 H` runs LF then CUP). Under UTF-8, raw 0x80-0x9F are continuation bytes, not C1.
- Params: empty = 0, and 0 means 1 for most cursor moves; cap count, clamp overflow. Colons are sub-parameters: `4:3` curly underline but `4;3` underline plus italic; a parser that flattens colons is wrong.
- OSC ends with ST or BEL; reply with the client's terminator. Bound every string accumulator (OSC 52, kitty APC chunks), grapheme length and params.
- UTF-8: decode in ground state, U+FFFD by maximal subpart, handle splits across reads. Hot path: batch printable runs, no allocation.
- Arbitrary bytes must never panic, hang or grow memory unbounded: fuzz with grid invariants checked each step.
- Pending wrap: printing at the right margin sets a flag; next printable wraps if DECAWM. Terminals disagree on what clears it.
- DECSLRM applies only with DECLRMM (`?69`); `CSI s` conflicts with it. Only full-width scrolls with top margin at row 1 feed scrollback; alt screen has none. `?1049` saves cursor and clears; differs from `?47`/`?1047`. DECSTR keeps screen content; RIS does not. BCE uses the current background.
- Reply injection: never reflect attacker content into input. Title reporting (`CSI 21 t`) off by default; OSC 52 read off or confirmed.
- Grid invariants: wide head and spacer stay paired under every op (overwrite, ICH/DCH, erase, margins, resize); a wide char not fitting the last column wraps with a leading spacer; cursor in bounds.
- Reflow: join soft-wrapped rows, re-wrap, keep cursor, saved cursor and selection on logical positions. Selection/search use stable absolute row IDs.
- Width: Kuhn `wcwidth` baseline; East Asian W/F = 2; Ambiguous = 1 (2 under CJK setting). Name the Unicode version (17.0 current late 2026). VS16 promotes to wide; VS15 varies; ZWJ sequences and flag pairs width 2.
- Mode 2027: probe `CSI ? 2027 $ p`, enable `CSI ? 2027 h`; cursor advances by grapheme-cluster width. Rules vary.
- Desync sources: mismatched width tables (libc, runtime, tmux, terminal), ambiguous width, clustering on one side only. Glyphs wider than a cell are a rendering concern, never an advance change.
- SGR: 22 clears both bold and faint; 21 is double underline in xterm; truecolor vs palette stay distinct so palette changes skip RGB cells.
- Review order: crash/hang/unbounded memory/injection > wrong state > unexplained xterm divergence > missing feature > style.

## Wrong premises
- "wcwidth is enough": clusters, VS16, ambiguous width and version skew all matter.
- "`ESC [ 0 m` resets everything including the charset": SGR 0 only resets attributes.
- "Scrollback is a `VecDeque<String>`": needs cells, wide pairs, wrap flags, stable row IDs.
- Many "rendering bugs" are state bugs; many "parser bugs" are width bugs.

## Check before claiming
- A `printf` byte test or "feed bytes, assert grid" unit test with expected results per terminal.
- Existing vttest or esctest cases; `ucs-detect` for width.
- For desync: capture raw bytes, replay into two cores, diff grids, bisect to the first diverging sequence.
