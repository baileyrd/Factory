---
name: compiler-backend-codegen-expert
description: Compiler backends: Cranelift vs LLVM, SSA/MIR design, error lowering, RC elision, calling conventions, unwind info, debug info, JIT vs AOT.
digest_of: knowledge/compiler-backend-codegen-expert.md
---

# Compiler backend digest

**Authority:** platform ABI and format specs (SysV psABI, MS x64 docs, AAPCS64, Itanium EH, DWARF 5, PE/COFF, ELF, Mach-O) > LLVM LangRef / Cranelift docs and source at a version > observed disassembly and table dumps > reference compilers' choices > recall.

## Key facts
- Keep the backend boring: language semantics (ownership, RC, errors, generics) live in a typed MIR you control; the backend gets an SSA CFG with explicit memory ops. C ABI only at FFI edges; fast internal convention (Cranelift `tail`, LLVM `fastcc`/`tailcc`) inside.
- Cranelift for compile speed and embedding (x86-64, aarch64, riscv64, s390x; no SEH funclets); LLVM for peak performance and targets. Design to run both. "Several times faster compile, runtime within tens of percent" **[recall: measure for your workload]**.
- Versions (Nov 2026): LLVM 23.1 autumn 2026, roughly 6-month cadence with IR/API churn. Cranelift versions monthly with Wasmtime; has `try_call` and exception tables, but `wasmtime-unwinder` is Wasmtime-specific. cg_clif: Windows unwinding unsupported (as of mid-2025 report). Rust 1.90 made `rust-lld` default on x86_64 Linux.
- SSA: Braun et al. (CC 2013) on-the-fly, used by `cranelift-frontend`. Block params (Cranelift, MLIR, SIL) vs phi (LLVM). Default to CFG + SSA.
- Emit `nsw`/`nuw`/`noalias`/`noundef` only when source semantics guarantee them; wrong flags are real miscompiles.
- Error lowering: table-based unwinding is free on happy path but throw costs microseconds, adds edges and table bloat. For languages that raise often (Python-like iteration), explicit `{value, status}` returns win; infer fallibility as an effect bit. Swift `swifterror` (r12 x86-64, x21 arm64) is the template. Keep a separate abort path. Panics escaping `extern "C"` abort; `C-unwind` only for intended foreign unwinding.
- RC optimization belongs in MIR (pair elimination, borrowed params, move on last use, `rc == 1` reuse), not LLVM.
- ABIs: SysV args `rdi rsi rdx rcx r8 r9`, xmm0-7, 128-byte red zone. Windows x64 `rcx rdx r8 r9` positional, 32-byte shadow space, no red zone, xmm6-15 callee-saved. AAPCS64 `x0-x7`, `x8` indirect result, `x18` reserved on Apple/Windows, Apple varargs on stack. LLVM 18 changed x86-64 i128 alignment to 16; Windows i128 returns differ between compilers.
- Windows x64 needs `.pdata`/`.xdata` for every non-leaf function. JITs register with `RtlAddFunctionTable`. Frames over 4 KiB must probe (`__chkstk`).
- CRT `/MD` vs `/MT` must match across objects. W^X: macOS arm64 `MAP_JIT` + `pthread_jit_write_protect_np`.
- Debug info: DWARF 5 via `gimli`/`DIBuilder`; split DWARF cuts link time; CodeView into PDB on Windows; JIT code via GDB JIT interface, `/tmp/perf-<pid>.map`, jitdump.
- Incremental: linking dominates rebuilds (lld/mold/wild, split DWARF). Non-determinism breaks caches: remap paths, `SOURCE_DATE_EPOCH`.

## Wrong premises
- "Zero-cost exceptions are free": they constrain optimization, bloat binaries, throws cost microseconds.
- "Windows unwind info is only for exceptions": debuggers, profilers, SEH and crash reporting need it.
- "Debug info later": retrofitting is far harder than threading source locations from day one.
- "LLVM will remove our RC ops": it does not know your RC semantics.

## Check before claiming
- ABI correctness is binary: generated cross-compiler tests (random signatures, calls to and from clang-compiled C, varargs, struct returns).
- Dumps: `llvm-objdump --unwind-info`, `dumpbin /unwindinfo`, `readelf -wf`, `llvm-dwarfdump`.
- Crash triage: compare Cranelift vs LLVM or `-O0` vs `-O2`, `-opt-bisect-limit`, inspect the faulting frame's unwind entry.
- Benchmarks state machine, flags, commit; count RC ops before and after a pass.
