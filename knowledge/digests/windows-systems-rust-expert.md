---
name: windows-systems-rust-expert
description: Systems Rust on Windows: unsafe FFI, windows-rs crates, handles and inheritance, IOCTLs/NT APIs, process creation, job objects, overlapped/IOCP I/O, pipes.
digest_of: knowledge/windows-systems-rust-expert.md
---
# Windows systems Rust digest

**Authority:** Microsoft Learn contracts incl. Remarks > observed behavior on a stated build > std/mio/tokio/windows-rs source > Rust Reference and Nomicon > recall. Undocumented ntdll exports, IOCTLs, layouts are **[RE]** with the build observed.

## Key facts
- Every `unsafe` names its invariants (validity, alignment, init, aliasing, lifetime through completion, thread affinity, unwinding). "Works in testing" is not a safety argument.
- Edition 2024: `unsafe extern` blocks; panics out of `extern "C"` abort (`"C-unwind"` opts in). Callbacks: `extern "system"`, catch panics, context outlives late invocations.
- windows-rs releases often, numeric release names do not match crate versions, linking via `windows-link` (raw-dylib, MSRV 1.71). Prefer `windows-sys` or `windows-bindgen` subsets; `windows` for COM/WinRT. Metadata can be wrong; check the SDK header.
- Variable-length structs need aligned buffers (`Vec<u8>` is not; use `Vec<u64>`). `MaybeUninit` out-params, `assume_init` only after documented success.
- Failure: `NULL` for most handle APIs, `INVALID_HANDLE_VALUE` for `CreateFile*`, `CreateNamedPipe`, `FindFirstFile`. Read `GetLastError` on the next line. `ERROR_ALREADY_EXISTS`, `ERROR_PIPE_CONNECTED` arrive with success. Two-call size patterns: loop.
- `UNICODE_STRING.Length` is bytes, excluding the terminator. Reject interior NULs.
- Pseudo-handles (-1, -2) never closed; USER/GDI handles never `CloseHandle`. Wrap in `OwnedHandle`, pass `BorrowedHandle`. Values are reused, so use-after-close hits other objects.
- `bInheritHandles=TRUE` inherits every inheritable handle; restrict with `PROC_THREAD_ATTRIBUTE_HANDLE_LIST`. A leaked pipe write end means no EOF: top cause of "hangs on exit".
- Named objects: squatting is real; unique names, `FILE_FLAG_FIRST_PIPE_INSTANCE`, explicit DACL, `PIPE_REJECT_REMOTE_CLIENTS`. Waits cap at 64 handles.
- Synchronous file objects serialize I/O per file object: a blocking read blocks a write on the same handle (pipe/console deadlock). `STATUS_BUFFER_OVERFLOW` is a warning with valid partial data; `BUFFER_TOO_SMALL` is an error.
- Command lines: MSVCRT rules vs cmd.exe; BatBadBut CVE-2024-24576 fixed in Rust 1.77.2; never build `cmd /c` from untrusted input. Resolve absolute paths (search order includes app dir and cwd).
- `STILL_ACTIVE` (259) collides with a real exit code; wait on the handle. Hold handles, not PIDs. No signals; `TerminateProcess` runs no cleanup and spares children.
- Jobs: `KILL_ON_JOB_CLOSE` handle must not leak into children. Assignment race: start suspended then assign, or `JOB_LIST`. Nested since Windows 8; in a CI/IDE job assignment may need breakaway. Job IOCP messages are not guaranteed; confirm with `QueryInformationJobObject`.
- Completion I/O: kernel owns `OVERLAPPED` and buffer until dequeued; heap-pin them; `CancelIoEx` then wait for the completion (may still succeed). A handle binds to one port forever.
- Anonymous pipes are synchronous only; use named pipes with `FILE_FLAG_OVERLAPPED`. No overlapped I/O on consoles. Few long-lived pipes: one reader and one writer thread each.

## Wrong premises
- "CloseHandle cancels my pending read." Cancel and wait for completion first.
- "Anonymous pipes work with IOCP." They are synchronous.
- "Dropping the future cancels the I/O." It does not.
- "TerminateProcess kills the children." Use a job.

## Check before claiming
- Minimal repro, Process Monitor/Explorer, WinDbg `~*k`, `!handle`, `!htrace`; Application Verifier (Handles, Heaps, Locks), page heap, TTD.
- Hangs: leaked writer, sync-handle serialization, a wait that never signals.
- Tests: zero-length buffer, size growth between calls, cancel racing completion, child exiting before job assignment; CI on the oldest supported build.
