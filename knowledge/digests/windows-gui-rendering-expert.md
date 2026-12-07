---
name: windows-gui-rendering-expert
description: Native Windows GUI and rendering: Win32 windows, per-monitor DPI, DXGI presentation, DirectWrite text, glyph atlases, keyboard/IME, UI Automation, theming.
digest_of: knowledge/windows-gui-rendering-expert.md
---
# Windows GUI rendering digest

**Authority:** Microsoft Learn Win32/DirectX/DirectWrite/UIA docs and SDK headers > reference implementations (microsoft/terminal AtlasEngine, Chromium, winit/wgpu) > probe or trace > recall. Priority: correctness (no lost input, correct text, accessible) > latency > throughput.

## Key facts
- A window's messages pump on its creating thread; keep it free. Modal size/move loops stall a render loop in the main pump: render from `WM_PAINT`/timer or another thread.
- DPI: declare `PerMonitorV2` in the manifest (Win10 1703+); code `SetProcessDpiAwarenessContext` is a fallback before any window. On `WM_DPICHANGED` apply the suggested rect via `SetWindowPos`, then rebuild fonts, metrics, atlas. Use `GetDpiForWindow`, `GetSystemMetricsForDpi`; `GetDeviceCaps`/`GetSystemMetrics` lie under PMv2. Snap cells and lines to whole physical pixels.
- Presentation: flip model only (`FLIP_DISCARD`, 2+ buffers, BGRA). Waitable swap chain, `SetMaximumFrameLatency(1)`, wait at frame top; pass the flag to `ResizeBuffers` too **[docs]**. Release all back-buffer references before `ResizeBuffers`. Independent flip is lost if anything overlaps; check PresentMon.
- Device lost (`DEVICE_REMOVED`/`RESET` on driver update, TDR, RDP): recreate device and all GPU resources incl. atlas from CPU state. Keep a WARP/D2D fallback exercised in CI.
- D2D contexts are single-thread. `IDWriteTextLayout` is too heavy per cell; grids shape with `IDWriteTextAnalyzer`. Fallback via `MapCharacters`; fallback fonts have different metrics, so clip or scale. Cache font faces, never create per frame.
- ClearType needs an opaque known background and unrotated stripes; use grayscale on transparent/composited surfaces. Match `IDWriteRenderingParams` gamma/contrast in shaders, or text looks thin/bold.
- Atlas: key on font face + glyph index + size + rendition (+ subpixel bucket), never the string. Quads keyed by glyph index allow overhangs (terminal PR #14959) **[src]**. Draw box drawing (U+2500-U+259F) and Powerline procedurally. One width table shared by renderer and text model, or cursor desyncs.
- Input: non-BMP chars arrive as two `WM_CHAR` surrogates; buffer the high one. `ToUnicodeEx` peeks corrupt dead-key state unless flag `0x4` (Win10 1607+). AltGr is Ctrl+Alt. IME: draw composition inline, send only committed text; candidate window in physical pixels.
- UIA: answer `WM_GETOBJECT` with a provider; text surfaces need TextPattern (`ITextProvider`, `ITextRangeProvider`). Rects in physical screen pixels. Honor high contrast.
- Dark Win32 menus/scrollbars use undocumented uxtheme ordinals: flag and isolate. Mica needs Win11 22H2+.
- Stack: raw Win32 + D3D11 + DirectWrite for custom text surfaces; frameworks when mostly standard controls. Non-DirectWrite Rust shaping loses system fallback and ClearType parity **[recall]**; AccessKit text-pattern coverage unverified **[recall]**.
- Severity: crash/hang/lost input/wrong text/paste injection > accessibility, device-lost, DPI breakage > visual defects and budget misses > conventions.

## Wrong premises
- "Set DPI awareness in code at startup": the manifest is the supported way.
- "One `WM_CHAR` is one character": surrogate pairs; IME commits strings.
- "ClearType works everywhere": not on transparent or composited surfaces.
- "Accessibility can come later": custom surfaces are invisible without UIA; retrofitting TextPattern is a redesign.

## Check before claiming
- A ~50-line Win32 message-logging probe; Accessibility Insights/Inspect and Narrator for UIA.
- PresentMon, WPA/ETW, GPUView with named hardware, DPI and window size.
- Screenshot diffs at 100/150/175% DPI; device-lost injection (`dxcap -forcetdr`).
