# Brainwires rusty_v8 (denext security line)

This fork builds rusty_v8 for the Brainwires Deno fork (denext's runtime). It exists to ship V8
security fixes that upstream rusty_v8 has not released yet. It is not published to crates.io.

## `v159.0.0-denext.2`: V8 15.9.128.74

A patch-level move on `branch-heads/15.9`, to its tag of 2026-12-23: the `v8` submodule moves from 15.9.128.65 (`acc05803fe`) to 15.9.128.74 (`765016e569`), by tools/denext_patch_bump.py. The merges between them (9, 8 [M159]):

- `91794db5d5a` [M159] [wasm][turbofan] Bake in WasmInternalFunction target and implicit_arg (crbug 593678105, 591991751).
- `f6588ace60f` [M159] [compiler] Address pushed gap-resolver temp slots via SP (crbug 593677044, 592265138).
- `87cf1eea3cc` [M159] [loong64][compiler] Fix mixed-width FP move cycle resolution (crbug 595033791, 590922486).
- `eda7317d7cf` [M159] [turboshaft] Track emitted control in GraphBuilder (crbug 593677347, 592581501).
- `5772ca4fde4` [M159] [lookup] Don't skip regular properties when processing non-masking interceptors (crbug 593677468, 589215591).
- `efb22e7c8c3` Merged: [loong64][mips64][osr] Recheck the deoptimization mark in the OSR builtin.
- `e6e67e8ebae` [M159] [execution] Disallow side effects in restricted interrupt handlers (crbug 594604401, 589412816).
- `b3bd51f93f7` [M159] [turbolev] Remove inner loop body values from outer backedge KNAs (crbug 595016904, 589666176).
- `0d6ce3d9965` [M159] [maglev] Preserve per-edge phi input types in KNA processor (crbug 599822470, 589701326).

V8's public headers did not change apart from `include/v8-version.h`.

V8's `DEPS` moved no submodule, and the `denext/patches/v8` and `denext/patches/build` series apply unchanged. The crate is `159.0.0+denext.2`.

## `v159.0.0-denext.1`: V8 15.9.128.65 (Chrome Stable 159)

Branch `v8-15.9-denext`, cut from `v8-15.8-denext` at `v158.0.0-denext.3` (6e05c559). Chrome 159
became Stable on 2026-12-08, and the Deno fork's release gate wants V8's major.minor to equal
Chrome Stable's. Upstream rusty_v8 is still on 15.8 (`v158.1.0`), so there is no upstream 15.9
to merge: this line moves V8 itself, the way the 15.8 line follows Chromium's own repositories.
V8 is the head of `branch-heads/15.9`: tag **15.9.128.65** (`acc05803fe`, 2026-12-08).

| | `v158.0.0-denext.3` | this line |
|---|---|---|
| V8 | 15.8.62.97 (`17a7fd00fa`) | **15.9.128.65** (`acc05803fe`) |
| `v8` submodule | chromium.googlesource.com/v8/v8 at the tag | the same, at the 15.9 tag |
| `build` submodule | Chromium at 15.8's DEPS pin (`0c1bea50d7`) | Chromium at 15.9's DEPS pin (`af992619fc`) |
| embedder patches | `denext/patches`, 5 + 11 | `denext/patches`, 5 + 11, unchanged |
| crate version | `158.0.0+denext.3` | `159.0.0+denext.1` |

### Source

- **The `v8` submodule** is Chromium's tag 15.9.128.65, which holds 795 commits that 15.8.62.97
  does not. Between 15.9.128.1 and .65 the branch took 69 merges: [M159] security and stability
  fixes, and three ports of them to other CPUs. Each of the 96 [M158] merges of `branch-heads/15.8` up to 15.8.62.97 is in 15.9.128.65,
  as an [M159] merge or from `main` before the cut, so nothing the 15.8 line shipped is lost.
- **The other submodules** move to the revisions V8 15.9.128.65's `DEPS` pins:

  | submodule | 15.8.62.97 | 15.9.128.65 |
  |---|---|---|
  | `build` | `0c1bea50d7` | `af992619fc` |
  | `buildtools` | `2f41b66d48` | `a9c58ac990` |
  | `tools/clang` | `cc704f5500` | `2459bbdf70` |
  | `third_party/icu` | `2a51536dfb` | `b09986242c` |
  | `third_party/abseil-cpp` | `9a0a43cbad` | `d8ad449532` |
  | `third_party/jinja2` | `c3027d8849` | `fde3c16799` |
  | `third_party/libc++/src` | `9ba7713d3a` | `def01bd012` |
  | `third_party/libc++abi/src` | `440f888525` | `de3f73284c` |
  | `third_party/llvm-libc/src` | `631cc29c6d` | `885e2a900b` |
  | `third_party/fast_float/src` | `42f254836e` | `dbeabeeb3e` |
  | `third_party/partition_alloc` | `566ebad54d` | `cf4e6581d2` |
  | `third_party/rust` | `12f0fa4c01` | `626d840b83` |
  | `third_party/boringssl/src` | (new) | `5e1bfb45c3` |
  | `third_party/nasm` | (new) | `525a09a813` |

  `markupsafe`, `fp16`, `libunwind`, `simdutf`, `highway`, `dragonbox` and `tools/win` do not
  move. The Rust toolchain and `llvm-libclang` are GCS entries of V8's `DEPS`, which `build.rs`
  reads from the `v8` submodule, so they follow it; Chromium's clang comes from `tools/clang`'s
  `update.py`, now `llvmorg-24-init-17044-gc3223914-1` (the same revision `DEPS` names).
- **BoringSSL.** V8 15.9 hashes with BoringSSL's SHA-256 instead of its own (`16b1ab066ca`,
  "[utils] Reland 'Use BoringSSL for SHA-256'"; the code cache source hash, `--code-cache-source-hash-sha256`,
  is the hot caller). `v8_base` depends on `//third_party/boringssl` on every CPU but ppc64,
  s390x and loong64, unless V8 is built for Node. V8 checks in the GN wrapper
  (`v8/third_party/boringssl/BUILD.gn`, found through `.gn`'s `secondary_source`), and `DEPS` pins
  the sources, so `third_party/boringssl/src` is a new submodule
  (boringssl.googlesource.com). Windows x64 assembles BoringSSL with NASM
  (`//third_party/nasm/nasm_assemble.gni`), so `third_party/nasm` (chromium/deps/nasm) is one too;
  other targets use BoringSSL's GNU assembly through clang. The static library therefore carries
  BoringSSL's objects under their own, unprefixed C names (`SHA256`, `OPENSSL_*`, ...); a final link
  pulls in only those V8 reaches.
- **The public headers** changed between 15.8.62.97 and 15.9.128.65 as listed under
  [API changes](#api-changes-for-embedders-from-v1580-denext3) below.

### The 15.8 line's patches

All carried over:

- `denext/patches/v8` (5) and `denext/patches/build` (11) apply to the new pins unchanged
  (`tools/denext_patches.py`, then `--check`). None is upstream yet:
  - `0001` (googletest visibility), `0002` (Apple Silicon `mprotect`), `0003`
    (`V8_TLS_USED_IN_LIBRARY` in `internal_config`): V8's lines are unchanged.
  - `0004` "Mark NegateF16 [[maybe_unused]]" (the RISC-V simulator only): V8's line is unchanged.
  - `0005` (Turboshaft loop stack-check elision, denoland/rusty_v8#2088): no commit between
    15.8.62.97 and 15.9.128.65 touches `loop-unrolling-reducer.{h,cc}` or `graph.h`; the bug is
    still in 15.9.
  - The 11 build patches: `build` moved 162 commits; none of them changes a line the series
    touches. "Keep Windows SDK 10.0.26100 for GitHub runners" still sets `SDK_VERSION` and
    `NTDDI_VERSION` (15.9's pin still asks for 10.0.28000).
- The binding's 15.8 line changes (out-of-range embedder data reads as null, the read-only heap
  guard, `CLANG_PATH` from `LIBCLANG_PATH`) and `build.rs`'s
  `v8_disallow_js_in_api_interrupts_is_checked=false`: V8 15.9 still defaults that check to on
  except for Node, and its checked embedder-data getter still aborts past the context's data.

### Build pins

- **Windows SDK** stays at 10.0.26100 (the build patch above); `release-denext.yml` installs no SDK.
- **tools/win** does not move (`d72db9e304`), so `TOOLS_WIN_REV` stays.
- **libclang** stays at 23.1.4 on every host, pinned as before. 15.9's libc++ (`def01bd012`) is
  untested with it until the release workflow runs bindgen.
- **`release-denext.yml`**'s default tag is `v159.0.0-denext.1`; its checkout is `submodules:
  recursive`, so the two new submodules come with it.

### API changes for embedders (from `v158.0.0-denext.3`)

The Rust API does not change. The binding follows V8 15.9:

- **Removed in V8, adapted in the binding:** `FunctionCallbackInfo::Data()` and
  `PropertyCallbackInfo::Data()` (the binding reads `DataV2()` and casts to `Value`; it only ever
  stores values, `undefined` when none, so `FunctionCallbackArguments::data` and
  `PropertyCallbackArguments::data` return what they did); the
  `IndexedProperty{Getter,Query,Deleter,Descriptor}CallbackV2` aliases (the same types without
  `V2`); `FastApiCallbackOptions::data`, now the private `data_` behind `DataV2()`, with the
  same layout, so `fast_api::FastApiCallbackOptions { isolate, data }` still mirrors it (a
  `static_assert` on its size guards that). Also removed, not bound here: the
  `AccessorNameSetterCallback`, `NamedPropertySetterCallback` and `NamedPropertyDefinerCallback`
  aliases taking `PropertyCallbackInfo<void>`, `api_internal::GetFunctionTemplateData`, and
  `CpuProfilingOptions`' sample context extractor (now `CpuProfiler::SetSampleContextExtractor`).
- **Deprecated (`V8_DEPRECATED`, removal next):** `ArrayBufferView::Buffer()` and
  `WasmMemoryObject::Buffer()`, which V8 implements as `GetBuffer().UnsafeAs<ArrayBuffer>()`; the
  binding now calls exactly that. Still called, because their replacements behave differently:
  `Context::SetEmbedderData` / `SetAlignedPointerInEmbedderData` (the `V3` / `V2` replacements
  never grow the context's embedder data array; these do) and `RegExp::Exec` (`ExecV2` returns a
  `Value`, `null` for no match, where `RegExp::exec` returns `Option<Local<Object>>`). V8 16.0
  needs a decision on each.
- **Behaviour:** external strings now keep their resource in a cppgc wrapper, which the inline
  `String::GetExternalStringResource*` read through `Isolate::GetCurrent()` (the sandbox-only
  isolate lookup before); with `v8_enable_pointer_compression`, external pointers always go
  through the external pointer table, not only with the sandbox. Neither changes the Rust API.
- **Additions not bound:** `Map::Get(key, &found)` (no JavaScript, no context),
  `V8::SetCrashKeyCallbacks`, `Object::{Get,Set}PointerFromInternalField` for cppgc objects,
  `V8StackTrace::isTopScriptOpaque`, `Isolate::kExtendingNonExtensibleWithPrivateProxyTrap`, and
  `V8_DISABLE_PRESERVE_MOST`.

### Not verified here

Nothing was built: the release workflow builds V8 from source and runs the test suite on the six
targets. What it proves first: BoringSSL and NASM build under rusty_v8's `gn` setup (Windows x64
runs NASM as a host tool), bindgen with libclang 23 parses 15.9's headers and libc++, and the Deno
fork links `librusty_v8` with BoringSSL's symbols beside its own crypto crates.

## `v158.0.0-denext.3`: V8 15.8.62.97

A patch-level move on `branch-heads/15.8`, to its tag of 2026-12-07: the `v8` submodule moves from 15.8.62.91 (`db963f4202`) to 15.8.62.97 (`17a7fd00fa`), by tools/denext_patch_bump.py. The merges between them (6, 6 [M158]):

- `66777daecc6` [M158] [compiler] Turn dead speculative Div/Mod into DeadValue (crbug 593322296, 588793692).
- `58c0a82c412` [M158] [wasm] Fix 32-bit stack check address wraparound (crbug 592898931, 587037183).
- `fb7a747f7c7` [M158] [turbofan] Remove unsound ChangeFloat64ToTagged folding (crbug 593321740, 592434809).
- `8094e2482bb` [M158] [compiler] Preserve control input on lowered closure and array calls (crbug 593676875, 592453632).
- `6a1a5032cdc` [M158] [maglev] Don't pin exception receiver Phis to the parameter slot (crbug 593678240, 592533078).
- `8fa23e4763a` [M158] [sandbox] Disallow JS execution in ErrorUtils::MakeGenericError (crbug 592896790, 590962346).

V8's public headers did not change apart from `include/v8-version.h`.

V8's `DEPS` moved no submodule, and the `denext/patches/v8` and `denext/patches/build` series apply unchanged. The crate is `158.0.0+denext.3`.

## `v158.0.0-denext.2`: TerminateExecution reaches every TurboFan loop

V8 is unchanged (15.8.62.91, `db963f4202`); the crate is `158.0.0+denext.2`. The `denext/patches/v8`
series grows to 5 with a denext-authored V8 fix:
`0005-turboshaft-Remove-only-a-small-loop-s-own-stack-checks.patch`.

**The bug** (denoland/rusty_v8#2088, open upstream, V8 15.0 through `main` on 2026-12-04).
`Isolate::TerminateExecution` from another thread never stopped a TurboFan-compiled loop such as

```js
for (let i = 0; i !== limit; i++) { x = new Array(64).fill(1); }   // limit = -1
```

while the same loop without `fill`, or with `a.push({...})`, stopped at once; `--no-turbofan` and
`--jitless` avoided it, `--no-maglev` and `--no-turbo-inline-array-builtins` did not. In the
Deno fork that means `worker.terminate()`, and the memory and time limits that rest on it, cannot
stop such a worker. Turboshaft's optimized graph of the loop (dumped with `--trace-turbo-graph`
from runtimes on V8 14.6 and 15.6 alike) shows the back-edge `JSStackCheck[loop]` present after
`MachineLowering` and gone after `LoopUnrolling`; the final code has no interrupt check at all in
the loop, only the function-entry one.

**The cause** is not `fill` but `new Array(64)`. `JSCreateLowering` inlines a constant-length
array allocation and, above `kElementLoopUnrollLimit` (16 elements,
`src/compiler/js-create-lowering.cc:50`), initializes the elements with a counted loop. That inner
loop has 64 iterations and no stack check of its own. `LoopUnrollingAnalyzer::DetectUnrollableLoops`
(`src/compiler/turboshaft/loop-unrolling-reducer.cc:41`) records every loop with fewer than
`kMaxIterForStackCheckRemoval` (5000) iterations by its header's block id, and
`LoopStackCheckElisionReducer` (`loop-unrolling-reducer.h:315-337`) arms itself in `Bind()` when it
binds such a header and removes the *next* `kLoop` stack check it visits, assuming every loop has
one. The inner loop has none, so the flag stayed armed and the next loop stack check in graph order,
the enclosing JS loop's back-edge check, was removed. The loop is then the only code on the thread
and nothing ever reads `StackGuard`'s interrupt request. The reducer also runs in
`LoadEliminationPhase` with the same set. `fill` only matters because its C++ builtin call keeps the
array from being escape-analyzed away (a small array, up to 16 elements, is initialized with
unrolled stores and unaffected). V8 `main` has no fix: the reducer's last change is a 2026-11-20
clang-format commit.

**The patch** records the stack checks themselves instead of their loops: `RecordStackChecksToRemove`
walks the blocks, and for a block whose innermost loop (the block itself when it is a header, else
`LoopFinder::GetLoopHeader`) has a small iteration count, inserts the `OpIndex` ids of its `kLoop`
`JSStackCheck` / `WasmStackCheck` operations. `LoopStackCheckElisionReducer` removes exactly those
(no `Bind` state), in both phases, and `LoopUnrollingReducer::PartiallyUnrollLoop` no longer looks
the header up to decide about the last unrolled iteration's check (the elision reducer, outer in the
same stack, already removes a recorded one from every copy). `Graph::stack_checks_to_remove()` holds
operation ids, documented as such. Behaviour for loops that do have their own stack check is
unchanged; a loop whose stack check was wrongly removed keeps one byte load and compare per
iteration, which is what V8 intends. Tests: the existing `LoopUnrollingAnalyzer*` unittests now
assert on the stack check's op id, two new ones cover a small loop nested in a loop of unknown count
(with and without its own stack check), and
`test/mjsunit/regress/regress-loop-stack-check-elision-nested-loop.js` terminates a d8 worker
running the optimized loop (it times out without the fix). Here,
`terminate_execution_optimized_array_fill_loop` in `tests/test_api.rs` runs the isolate on its own
thread, forces TurboFan with natives syntax (and asserts `kTurboFanned`), requests termination
after 200 ms and fails after 5 s instead of hanging.

The series applies in order to a clean checkout of `db963f4202` (`git apply --check`, 5 patches, 9
files). Not built here: the release workflow builds and runs the test suite.

## `v158.0.0-denext.1`: V8 15.8.62.91 (Chrome Stable 158)

Branch `v8-15.8-denext`, cut from upstream rusty_v8 **`v158.0.0`** (V8 15.8.62.23 on denoland/v8
`15.8-lkgr-denoland`), with the 15.6 line's patches ported onto it. V8 is the head of
`branch-heads/15.8`: tag **15.8.62.91** (`db963f4202`), the V8 of Chrome **Stable 158.0.8127.107**
(15.8.62.84, `87d7094b57`) plus six [M158] merges: the OSR deoptimization-mark recheck, two heap
fixes (ThinStrings in EvacuateShortcutCandidate, LiveObjectRange size reads), the debugger-statement
break fix, the RO-reference coalescing revert, and no error messages built on termination.

| | `v156.0.0-denext.7` | upstream `v158.0.0` | this line |
|---|---|---|---|
| V8 | 15.6.75.97 | 15.8.62.23 | **15.8.62.91** (`db963f4202`) |
| `v8` submodule | Chromium at the release commit | denoland/v8 `297f7771e1` | chromium.googlesource.com/v8/v8 at the tag |
| `build` submodule | Chromium at 15.6's DEPS pin | denoland/chromium_build `900eab7eb9` (`20261107`) | chromium.googlesource.com/chromium/src/build at 15.8's DEPS pin (`0c1bea50d7`) |
| embedder patches | `denext/patches`, 4 + 8 | commits of those two repositories, 4 + 11 | `denext/patches`, 4 + 11 |
| crate version | `156.0.0+denext.7` | `158.0.0` | `158.0.0+denext.1` |

`branch-heads/15.8` is already at 15.8.62.91; this release takes the tag Chrome Stable ships. The
next patch-level release moves the `v8` submodule along the branch as on the 15.6 line.

### Source

- **The patches** are denoland's 15.8 series, re-exported: the 4 V8 commits of
  `15.8-lkgr-denoland` above 15.8.62.88, cherry-picked onto 15.8.62.91 without conflicts, and the
  11 commits of denoland/chromium_build `20261107` above `0c1bea50d7`.
  - V8: "Remove googletest visibility workaround in BUILD.gn", "Fix crash on Apple Silicon when
    mprotect() fails expectedly" and "Apply V8_TLS_USED_IN_LIBRARY define to V8 internal_config"
    are unchanged from the 15.6 series. "add padding to fix ptrcmp builds on windows" is gone (V8
    15.8 removed `src/objects/js-atomics-synchronization.{h,tq}`, the files it patched; denoland
    dropped it too). New: "Mark NegateF16 [[maybe_unused]]" (the RISC-V simulator only).
  - build: the 8 patches of the 15.6 series, unchanged in content (denoland's rebase of "Disable
    TARGET check in rust/run_bindgen.py" matches the hand port), plus "Add LICENSE", "Make
    LICENSE detectable as BSD-3-Clause" and "Keep Windows SDK 10.0.26100 for GitHub runners".
- **The other submodules** stay at `v158.0.0`'s pins: V8's `DEPS` is identical at 15.8.62.23 and
  15.8.62.91, and `v158.0.0` follows it.
- **The public headers** differ between 15.8.62.23 and 15.8.62.91 only by a comment on
  `Function::NewInstanceWithSideEffectType` and `include/v8-version.h`, so `v158.0.0`'s binding
  applies as it is.

### The 15.6 line's patches

Ported:

- `release-denext.yml` and its three fixes (sccache path on Windows, nextest): unchanged apart from
  the pins below.
- `tools/denext_patches.py` and `denext/patches`: the mechanism is unchanged; the series is the
  15.8 one above.
- **CLANG_PATH from LIBCLANG_PATH** (`build.rs`): upstream does not set it.
- **Out-of-range embedder data reads as null** (`binding.cc`): upstream `v158.0.0` exposes embedder
  data tags (`Context::get_aligned_pointer_from_embedder_data_with_tag`), so the binding's getter
  takes the tag and the slot check covers both Rust getters. 15.8's getter still aborts ("Index
  too large") past the context's embedder data.
- **JavaScript in interrupt callbacks** (`build.rs`): 15.8 still defaults
  `v8_disallow_js_in_api_interrupts_is_checked` to on except for Node; `build.rs` still turns it
  off (`GN_ARGS` can override it).
- **The read-only heap guard** (`snapshot::read_only_heap_guard`), its tests and the review fixes:
  `src/snapshot.rs` is identical to the 15.6 line. V8 15.8 keeps the snapshot header layout the
  guard reads (the read-only checksum at byte 12) and `--extensible-ro-snapshot` on. Adapted to
  upstream's isolate groups (`Isolate::new_with_group`, #2060): V8 keeps one read-only heap per
  isolate group (`IsolateGroup::read_only_artifacts_`), and the guard models one group, so it
  tracks the isolates of the default group only. That is every isolate unless V8 is built with
  multiple pointer compression cages (`v8_enable_multi_cage`, from source only); isolates of other
  groups are created and disposed without the guard. Snapshot creators always join the default
  group.
- `denext/release-notes/` and the release notes check.

Dropped, because `v158.0.0` carries an equivalent:

- The 15.6 roll's binding changes: `SetNativeDataProperty` with the V2 setter,
  `GetPrototype` / `SetPrototype` / `Holder` without `V2`, continuation data as `Local<Data>`, the
  always-cppgc `MicrotaskQueue`, `CppHeap::Terminate`, embedder data with the default tag, and
  synthetic module evaluation returning a promise.
- bindgen skipping libc++'s `aligned_union` header (`-D_LIBCPP___TYPE_TRAITS_ALIGNED_UNION_H`).
- ICU's public config in `BUILD.gn`: upstream depends on `//v8:v8_internal_headers`, whose
  `v8_maybe_icu` public dependency forwards ICU's include paths (and fp16's).
- **The accessor setter's `ReturnValue<Boolean>`** (a breaking change of the 15.6 line). Upstream
  keeps `ReturnValue<()>` and casts the callback to `AccessorNameSetterCallbackV2`, which is how
  V8 calls every setter (an unset return value reports success). Setters can no longer report a
  failed set through `rv.set_bool(false)`; they can still throw. The Deno fork registers no
  native data property setters, so this does not reach it; the test
  `object_set_accessor_setter_reports_failure` goes with it.
- **metagen off** (`v8_use_metagen_instance_types=false`). V8 15.8 renamed the switch to
  `v8_use_metagen` and marks it transitional, and with metagen on x64 and arm64 builds use V8's
  checked-in generated headers. Upstream's `build.rs` downloads `third_party/llvm-libclang` (a GCS
  entry in `DEPS`, through `tools/rust_toolchain.py`) and puts its `gn` first on `PATH` for
  metagen's `gn desc`, so the release builds metagen as upstream's CI does. `GN_ARGS` can still
  pass `v8_use_metagen=false`.

### Build pins

- **Windows SDK.** Chromium's `build` at 15.8's pin asks for SDK 10.0.28000 again; denoland's build
  patch "Keep Windows SDK 10.0.26100 for GitHub runners" puts `SDK_VERSION` (and `NTDDI_VERSION`)
  back to the SDK `windows-2022` ships, as upstream does. `release-denext.yml` no longer installs
  SDK 10.0.28000, and the release notes no longer list its bootstrapper.
- **tools/win** moves to 15.8's pin (`d72db9e304`), as upstream's `ci.yml` downloads it.
- **libclang** stays at 23.1.4 on every host, pinned as before (upstream's `ci.yml` uses 21, which
  V8 15.8's libc++ takes as well; 23 is the version the release workflow already pins by SHA-256).

### API changes for embedders (from `v156.0.0-denext.7`)

Upstream's changes between `v152.2.0` (the 15.6 line's base) and `v158.0.0`:

- **Handles of one isolate used in another now panic** (#2090): a `Local` used in a scope of
  another isolate (debug builds), a `TracedReference` or `Eternal` read in another isolate, a
  `MicrotaskQueue` used with another isolate, and inspector calls with `Local`s of another isolate.
  `TracedReference` and `Eternal` grow by one word.
- Removed: `cppgc::Heap::terminate` (a no-op on the 15.6 line; a `CppHeap` tears down when
  dropped).
- Accessor setters take `ReturnValue<()>` again (above).
- `DictionaryTemplate::new` panics on a non-ASCII name.
- Additions: isolate groups (`IsolateGroup`, `Isolate::new_with_group`; groups beyond the default
  need the `v8_enable_multi_cage` feature), `Context::detach_global`, embedder data tags
  (`Context::{get,set}_aligned_pointer_{from,in}_embedder_data_with_tag`), `Date::parse`,
  well-known dispose symbols, `FunctionTemplate::has_instance`, `Template::set_native_data_property`
  and `set_lazy_data_property`, `DictionaryTemplate`, callback-less function templates, the
  four-argument backing store constructors, resizable and immutable array buffers, and script
  compilation bindings.
- Behaviour: live edit stays gone; untrusted inspector sessions report isolate id 0 in object ids.

### Merges after 15.8.62.23

The `[M158]` merges between upstream's V8 (15.8.62.23) and this one (15.8.62.91), 65 in all:

- `be73e5f0eaa` [M158] [turbofan] Fix self-referential DeadValue in EscapeAnalysisReducer (crbug 579278668, 582593570).
- `4d437ba307a` [M158] [interpreter] Only track eval ScopeInfos within closure scope (crbug 577453560, 582139650).
- `6cfd1f8f094` [M158] [regalloc] Fix off-by-one deferred-region clamp in AllocateBlockedReg (crbug 560620348, 583015117).
- `77192c003a7` [M158] [objects] Disallow JSObject modifications during GC and GC callbacks (crbug 577366752, 584120083).
- `c0b2c2f3ade` [M158] [compiler] Mark string-keyed ordered hash lookups as writing (crbug 577461556, 582139456).
- `6951764b330` [M158] [maglev] Check that SubgraphBase::Label is bound before destruction (crbug 558240761, 580867734, 584120020).
- `8a8f726f82e` [M158] [turboshaft] Invalidate load elimination on CatchBlockBegin (crbug 581361633, 583015686).
- `2477d612c4c` [M158] [heap] Read SFI::trusted_function_data_ only once during marking (crbug 564863360, 578444113, 584147255).
- `a48ee922c86` [M158] [builtins] Unbox radix as Smi in Number.prototype.toString (crbug 581561962, 584998046).
- `c292af6c158` [M158] [deoptimizer] Ensure materialized frame slots are HeapObjects (crbug 581085117, 584998312).
- `1e43c50c48b` [M158] [builtins] Enforce no-JS execution scopes in InvokeApiFunction (crbug 576333024, 584998356).
- `3b82dd063c1` [M158] [compiler] Lower single-input phis via EmitIdentity (crbug 581085888, 584998105).
- `f1b3ff97d99` [M158] [base] Reject invalid allocation sizes in RegionAllocator (crbug 582865524, 584998633).
- `a12049bc970` [M158] [sandbox] Avoid re-fetching accessors from LookupIterator (crbug 581436208, 585407261).
- `4b4dc90e504` [M158] [heap, sandbox] Use trusted page metadata flags when BasePage is available (crbug 429538831, 581678461, 584997644).
- `8f8da5c31b0` [M158] [heap][sandbox] Add and use TrustedHeapLayout::InYoungGeneration (crbug 429538831, 580248117, 584998373).
- `17fc9dcbf8e` [M158] [runtime] Walk literal NameDictionary properties in enum order (crbug 577314726, 585407899).
- `dde423cbb0e` [M158] [maglev] Add SBXCHECK for predecessor index at merge points (crbug 581676353, 585803223).
- `834a98bc0ef` [M158] [ic] Fix cross-context Object.create(..) and prototype access checks (crbug 577336108, 582276597).
- `6f4bc41ed16` [M158] [parser] Fix heritage scope handling when reparsing class initializers (crbug 584005343, 585803403).
- `1ce20415f8c` [M158] [objects] Clear cached ObjectCreateMap on JSGlobalProxy map migration (crbug 577336108, 582276597, 583109107).
- `28eb1a38067` [M158] [runtime] Limit recursion depth in HeapObject::HeapObjectShortPrint (crbug 582140839, 586067220).
- `59009058815` [M158] [compiler] Fix mixed-width FP move cycle resolution (crbug 578667301, 585407720).
- `f7ddb157b55` [M158] [regalloc] Check split bounds in LiveRange::SplitAt (crbug 561995888, 585802752).
- `8b5a0887ce3` [M158] [compiler] Revisit in-place updates in JSCallReducer::Finalize (crbug 577323082, 586066138).
- `50a6430b9d1` [M158] [maglev] Reset Float64BinaryNode static range on partial truncation (crbug 577558169, 585407389).
- `1db26676c2c` [M158] [compiler] Prevent MapRef instance_type TOCTOU and offset overflow (crbug 582863246, 587226188).
- `2a8b6bb2a34` [M158] [compiler] Forbid JumpThreading across frame transitions (crbug 581561827, 587224897).
- `852c0eff3f9` [M158] [regexp] Clear padding after trimming in replace (crbug 576957750, 583014898).
- `aea5d8e485e` [M158] [sandbox] Fix parameter count race in JSDispatchEntry initialization (crbug 581561328, 587226259).
- `bac26ebbe7c` [M158] [cfi] Enforce JitAllocationType in StartOfAllocationAt (crbug 582801359, 587226129).
- `c69ac60d0c1` [M158] [debug] Invalidate kNotAssigned assumptions on debugger context stores (crbug 583479274, 587681233).
- `9a827e8b9a6` [M158] [test] Speed up regress-584005343 under --gc-stress (crbug 584005343, 585803403).
- `87e95b6b293` [M158] [snapshot] Ship --code-cache-source-hash-sha256 by default (crbug 576984709, 580853040, 582651043, 587681159).
- `d49521fd906` [M158] [wasm][sandbox] Do not allocate last segment in WasmCodePointerTable (crbug 582143775, 585407718).
- `0b690e4bf2b` [M158] [compiler] Preserve control inputs on non-cell context operations (crbug 585625642, 587681108).
- `d03e7ab1999` [M158] [sandbox] Bound length in String::ToStdString and ToCString (crbug 579314138, 585869521, 587680519).
- `84ebd31a249` [M158] [wasm][sandbox] Prevent clearing non-nullable WasmDispatchTables (crbug 582143775, 585407718).
- `04cfc1b0b59` [M158] [wasm][streaming] Defer streaming completion to foreground task (crbug 580857997, 586791424).
- `0ed14003419` [M158] [wasm] Finish stream before cached deserialization (crbug 585446353, 586791424).
- `650936e8f7b` [M158] [sandbox][wasm] Decompress tagged parameters (crbug 336507783, 588203406).
- `b461a973c59` [M158] [maglev] Keep single-input Phis tagged in phi untagging (crbug 587040688, 588740018).
- `5c6fb620f0b` [M158] [turbofan] Check FrameState and locals for DeadValue in TryReuseDispatch (crbug 585614985, 588740603).
- `f5497b80da7` [M158] [compiler] Use TruncateFloat64ToInt64 when input may be minus zero (crbug 585624828, 588203384).
- `49ded2b37c6` [M158] [compiler] Preserve 64-bit GP sources in mixed-width move cycles (crbug 585624832, 587681215).
- `61649cab4d5` [M158] [regalloc] Record constant spill slots in reference maps (crbug 583264297, 589699107).
- `17d30bed6aa` [M158] [regalloc] Handle multi-slot stack aliasing in move optimization (crbug 581962456, 587682010).
- `472bd4a9d89` [M158] [intl] Use ToStdString for Intl.Locale tag to bound UTF-8 length (crbug 585869521, 587680519).
- `32f5392c328` [M158] [sandbox] Load dynamic JS parameter count in builtin prolog (crbug 465487205, 581560002, 588203804).
- `eb863f99c7d` [M158] [turbofan] Avoid hoisting TypeGuard in CommonOperatorRed::ReducePhi (crbug 585625640, 587681887).
- `40165ed54f5` [M158] [turboshaft] Check Load rep when folding map loads (crbug 585625644, 588196150).
- `1990ee63402` [M158] [turbofan] Update max_id before each reducer step in GraphReducer (crbug 585624821, 589981092).
- `466ea1c7c91` [M158] [lookup] Fix AccessorInfo handling and state reset in Next() (crbug 586878505, 590052906).
- `7a68045910d` [M158] [debug] Reject hoisting var/function into modules or lexical bindings (crbug 589433702, 590347189).
- `d8cb9e72ecc` [M158] [fastapi] Use fp() when comparing against BackupIncumbentScope (crbug 587455884, 590347489).
- `8dcdfe576e2` [M158] [compiler] Respect kTaggedPointer in SimplifiedLowering (crbug 585624825, 588739631).
- `a45fe93a9cb` S390: Use kDoubleRegZero as scratch under swap ops.
- `40b884f8481` [M158] [turbofan] Add a checkpoint before the comparefn call in inlined sort (crbug 585624824, 586791451).
- `9e9c536bd18` [M158] [*lev] Retain enumerator map across VisitForInNext enum cache load (crbug 590253989, 590971777).
- `1ee5188f181` [M158] [regexp] Initialize capture_name_map once (crbug 587212489, 588740279).
- `b00d9592bce` [M158] [debug] Add TDZ checks for module bindings in lookup slots (crbug 587035145, 590971827).
- `a5d2e4f805a` [M158] [objects] Propagate AddImpl failure in StringWrapperElementsAccessor (crbug 586978794, 591215980).
- `76c10199390` [M158] [compiler] Guard JSToObject unwrap in fast for..in optimizations (crbug 585624823, 590700638).
- `0a19b9f457c` [M158] [turbofan] Bail out on DeadValue FrameState in spread reduction (crbug 589436704, 591215648).
- `e4ace41a9e8` [M158] [wasm][streaming] Always defer WasmStreaming::Finish (crbug 590127500, 591422111).

None of them changes a file the `denext/patches/v8` series touches.

## `v156.0.0-denext.7`: V8 15.6.75.97

A patch-level move on `branch-heads/15.6`, at its head on 2026-12-03: the `v8` submodule moves from
15.6.75.63 (`0c5649e53a`) to 15.6.75.97 (`84f3642b9f`). The merges between them (34, all [M156]):

- `3d65217807` [M156] [compiler] Fix mixed-width FP move cycle resolution (crbug 578667301,
  585406612).
- `b1b4519404` [M156] [runtime] Fix TOCTOU with FastKeyAccumulator::may_have_elements_ and GSABs
  (crbug 567169222, 585407017).
- `cc9a2672c3` [M156] [regalloc] Check split bounds in LiveRange::SplitAt (crbug 561995888,
  585801890).
- `5787048537` [M156] [compiler] Revisit in-place updates in JSCallReducer::Finalize (crbug
  577323082, 586067214).
- `46c1404ef1` [M156] [compiler] Forbid JumpThreading across frame transitions (crbug 581561827,
  587226465).
- `b18f156b50` [M156] [regexp] Propagate Trace::Flush errors (crbug 573263262, 575704671).
- `c9afe36f5b` [M156] [regexp] Clear padding after trimming in replace (crbug 576957750, 583015153).
- `fdbb7b1891` [M156] [runtime] Walk literal NameDictionary properties in enum order (crbug
  577314726, 585406957).
- `229a53b537` [M156 Merge] [api] Add v8::Object::TryGetWithNoSideEffects (crbug 574749469).
- `d68cecd900` [M156] [debug] Invalidate kNotAssigned assumptions on debugger context stores (crbug
  583479274, 587681789).
- `020b95fe6d` [M156] [test] Speed up regress-584005343 under --gc-stress (crbug 584005343,
  585801119).
- `ceb90d38eb` [M156] [snapshot] Ship --code-cache-source-hash-sha256 by default (crbug 568907349,
  582260175, 582651043, 587680873).
- `01a299bf4c` [M156] [compiler] Preserve control inputs on non-cell context operations (crbug
  585625642, 587680540).
- `c37ab55c4a` [M156] [sandbox] Bound length in String::ToStdString and ToCString (crbug 579314138,
  585869521, 587681388).
- `df4a1dd5f5` [M156] [turbofan] Check FrameState and locals for DeadValue in TryReuseDispatch
  (crbug 585614985, 588740103).
- `070a86e8e5` [M156] [compiler] Use TruncateFloat64ToInt64 when input may be minus zero (crbug
  585624828, 588203626).
- `5dde7daf0a` [M156] [compiler] Preserve 64-bit GP sources in mixed-width move cycles (crbug
  585624832, 587681266).
- `4db782064e` [M156] [regalloc] Handle multi-slot stack aliasing in move optimization (crbug
  581962456, 587682266).
- `7b49ecf357` [M156] [turbofan] Avoid hoisting TypeGuard in CommonOperatorRed::ReducePhi (crbug
  585625640, 587681267).
- `34e1c83643` [M156] [turboshaft] Check Load rep when folding map loads (crbug 585625644,
  588196584).
- `7be38d96f9` [M156] [turbofan] Update max_id before each reducer step in GraphReducer (crbug
  585624821, 589981130).
- `2401f5f28b` [M156] [intl] Use ToStdString for Intl.Locale tag to bound UTF-8 length (crbug
  585869521, 587681388).
- `474a6307ce` [M156] [builtins] Enforce no-JS execution scopes in InvokeApiFunction (reland) (crbug
  576333024, 584997097).
- `7ef85e6153` [M156] [maglev] Keep single-input Phis tagged in phi untagging (crbug 587040688,
  588740578).
- `4faa529e55` [M156] [fastapi] Use fp() when comparing against BackupIncumbentScope (crbug
  587455884, 590347928).
- `6d5d7dc23a` [M156] [debug] Reject hoisting var/function into modules or lexical bindings (crbug
  589433702, 590347087).
- `2a154b5db9` [M156] [compiler] Respect kTaggedPointer in SimplifiedLowering (crbug 585624825,
  588740156).
- `1941d806d2` [M156] [turbofan] Add a checkpoint before the comparefn call in inlined sort (crbug
  585624824, 586790592).
- `a2c4c5c9dd` [M156] [*lev] Retain enumerator map across VisitForInNext enum cache load (crbug
  590253989, 590971898).
- `f869a0911b` [M156] [debug] Add TDZ checks for module bindings in lookup slots (crbug 587035145,
  590972148).
- `b1f20fbcab` [M156] [objects] Propagate AddImpl failure in StringWrapperElementsAccessor (crbug
  586978794, 591216615).
- `5d8ebf07bf` [M156] [compiler] Guard JSToObject unwrap in fast for..in optimizations (crbug
  585624823, 590699549).
- `b4a35d7eec` [M156] [execution] Skip building error messages on termination (crbug 588253942,
  591215705).
- `873b104cd0` [M156] [turbofan] Bail out on DeadValue FrameState in spread reduction (crbug
  589436704, 591216228).
- `c6795b2de3` [M156] [wasm][streaming] Always defer WasmStreaming::Finish (crbug 590127500,
  591422046).
- `32277c89ab` [M156] [regexp] Initialize capture_name_map once (crbug 587212489, 588740435).
- `ddfc97705d` [M156] [heap] Handle ThinStrings in EvacuateShortcutCandidate (crbug 585624822,
  590971902).

V8's public headers changed only by additions: `v8::Object::TryGetWithNoSideEffects` (`v8-object.h`),
a comment on `SideEffectType::kHasNoSideEffect` constructors (`v8-function.h`) and
`include/v8-version.h`. The bindings don't use the new method, and no class layout changed. The
read-only heap guard of `denext.3` is unchanged.

V8's `DEPS` did not change, and the `denext/patches/v8` series applies unchanged. The crate is
`156.0.0+denext.7`.

## `v156.0.0-denext.6`: V8 15.6.75.63

A patch-level move on `branch-heads/15.6`, at its head on 2026-11-16: the `v8` submodule moves from
15.6.75.57 (`5e51e9c607`) to 15.6.75.63 (`0c5649e53a`). The merges between them:

- `913311524c` [M156] [turboshaft] Invalidate load elimination on CatchBlockBegin (crbug 583997430,
  581361633).
- `95b829dd78` [M156] [ic] Fix cross-context Object.create(..) and prototype access checks (crbug
  582276825, 577336108).
- `fc84cf914b` [M156] [parser] Fix heritage scope handling when reparsing class initializers (crbug
  585801119, 584005343).
- `7fd7b396c0` [M156] [objects] Clear cached ObjectCreateMap on JSGlobalProxy map migration (crbug
  582276825, 583109107, 577336108).

`af144bc8d4` [M156] [builtins] Enforce no-JS execution scopes in InvokeApiFunction is in the range
too, but `a62636bc52` reverts it on the branch, so the two cancel out.

V8's public headers did not change apart from `include/v8-version.h`. The read-only heap guard of
`denext.3` is unchanged.

V8's `DEPS` did not change, and the `denext/patches/v8` series applies unchanged. The crate is
`156.0.0+denext.6`.

## `v156.0.0-denext.5`: V8 15.6.75.57

A patch-level move on `branch-heads/15.6`, at its head on 2026-11-10: the `v8` submodule moves from
15.6.75.38 (`96c8e217cf`) to 15.6.75.57 (`5e51e9c607`), by tools/denext_patch_bump.py. The merges
between them:

- `afdae2c4a4` [M156] [maglev] Don't reuse outer kReceiver call feedback in reduced apply (crbug
  581669316, 579313083).
- `5973dddf82` [M156] [maglev] Do not unwrap lossy conversions in KNA (crbug 579236223, 578322433).
- `35c381facb` [M156] [maglev] Fix bailouts messing up non-escaping use counting (crbug 582139269,
  577242082).
- `b269433434` [M156] [wasm] Check value type before i8/i16 load elimination (crbug 581669522,
  579313193).
- `6d48417787` [M156] [maglev] Merge dead subgraph loops on early abort (crbug 582139364,
  577305517).
- `467188466b` [M156] [maglev] CreateObjectLiteral and CreateArrayLiteral can write (crbug
  582593299, 575525282, 574059463).
- `5efaafcabd` [M156] [compiler] Ensure deopt literal is object before comparing to closure (crbug
  578796230, 577327383).
- `3c1ccfb529` [M156] [ic] Use StoreGlobalProxy handler for non-contextual stores to global (crbug
  580877484, 574222006).
- `ff4fec63d1` [M156] [arm64] Use MacroAssembler::Add in PopTempStackSlots (crbug 582138612,
  578656106).
- `c3b6d0db44` [M156] [wasm] Fix exception propagation check on secondary stacks (crbug 582594131,
  575939904).
- `9318a91878` [M156] [turbolev] Return kRevisit when overwriting nodes in place (crbug 568633429).
- `9eeab36fc5` [M156] [ic] Fix handling of detached globals (crbug 580836455, 575524702).
- `34ad0107f8` [M156] [turbofan] Fix self-referential DeadValue in EscapeAnalysisReducer (crbug
  582593756, 579278668).
- `9ba5fcd3c9` [M156] [interpreter] Only track eval ScopeInfos within closure scope (crbug
  582138459, 577453560).
- `fceab3ac1c` [M156] [regalloc] Fix off-by-one deferred-region clamp in AllocateBlockedReg (crbug
  583015431, 560620348).
- `dfe5a31fd8` [M156] [maglev] Use an explicit resume_mode_ handshake to skip IteratorResult (crbug
  583947034).
- `58707c0ea5` [M156] [objects] Disallow JSObject modifications during GC and GC callbacks (crbug
  584119868, 577366752).
- `52dff94f2f` [M156] [compiler] Mark string-keyed ordered hash lookups as writing (crbug 582138456,
  577461556).
- `197b819859` [M156] [maglev] Check that SubgraphBase::Label is bound before destruction (crbug
  584118747, 580867734, 558240761).

V8's public headers did not change apart from `include/v8-version.h`. `58707c0ea5` adds a
`DisallowJSObjectModification` scope around GC callbacks, weak callbacks and Oilpan finalizers; it
is a `DCHECK` only, so release builds behave as before, and a debug build reports an embedder
callback that changes an object's shape during GC. The read-only heap guard of `denext.3` is
unchanged.

V8's `DEPS` did not change, and the `denext/patches/v8` series applies unchanged. The crate is
`156.0.0+denext.5`.

## `v156.0.0-denext.4`: V8 15.6.75.38

A patch-level move on `branch-heads/15.6`, which was at its head on 2026-11-03: the `v8` submodule
moves from 15.6.75.33 (`292c5548f4`) to 15.6.75.38 (`96c8e217cf`). The five merges between them:

- `32bb3bf0bb` "[M156] [modules] Do not cache star exports after linking" (crbug 576122160,
  574038247).
- `0ae4806f48` "[M156] [fastapi] Don't catch uncatchable exceptions after deopt" (crbug 578797801,
  577627207).
- `0113334b37` "[debug][wasm] Defer debugger break in optimized Wasm frames" (crbug 577352626,
  579732376).
- `a78a00bf57` "[M156] [scopes] Fix private name resolution in catch scopes and heritage eval"
  (crbug 576947634).
- `0ac55dd376` "[M156] [scopes] Restore synthetic eval heritage skip bit from inner scope" (crbug
  576947634, 572988453, 573962535).

V8's `DEPS` and public headers did not change between them (only `include/v8-version.h`), and none
of the merges touches a file the `denext/patches/v8` patches change, so no other submodule, patch or
binding moved. The read-only heap guard of `denext.3` is unchanged. The crate is
`156.0.0+denext.4`.

## `v156.0.0-denext.3`: V8 15.6.75.33, read-only heap guard

V8 is unchanged (15.6.75.33, `292c5548f4`); the crate is `156.0.0+denext.3`. The binding's guard
on V8's shared read-only heap (`snapshot::read_only_heap_guard`) now covers the two cases the
`denext.2` guard missed, both described under [Snapshot creators and concurrent
isolates](#snapshot-creators-and-concurrent-isolates): a snapshot creator that joins an isolate
group V8 has emptied and set up anew, and isolates of snapshots with different read-only images
alive at the same time (a deterministic abort in `Deserializer::ReadReadOnlyHeapRef`). Creating and
disposing an isolate now takes the guard's mutex (about 46 ns per create and dispose,
uncontended). A process whose isolates all come from one snapshot never waits. The release notes
now carry a summary of the release's changes (`denext/release-notes/<tag>.md`).

## `v156.0.0-denext.2`: V8 15.6.75.33

A patch-level move on `branch-heads/15.6`: the `v8` submodule moves from 15.6.75.32 to 15.6.75.33
(`292c5548f4`), which adds the security merge `e1c709282e` "[M156] [builtins] Track Promise.any
reject closure state in the errors array". V8's `DEPS` and public API did not change between them,
so no other submodule, patch or binding moved. The crate is `156.0.0+denext.2`. The release notes
now state the V8 version, the Windows SDK bootstrapper and the conda-forge LLVM packages.

## `v156.0.0-denext.1`: V8 15.6.75.32 (phase 2)

Branch `v8-15.6-denext`, cut from `denext/v152.2.0-v8.15.2.124.45` (upstream `v152.2.0` plus
phase 0). V8 is Chrome **Extended Stable 156**'s branch: Chromium Dash's Extended channel ships
156.0.8078.80 (2026-10-29) with V8 15.6.75.27; this line takes `branch-heads/15.6` at its head on
2026-10-30, **15.6.75.32**, which adds five more `[M156]` security merges that the next Chrome 156
update ships.

| | `v152.2.1-denext.1` | this line |
|---|---|---|
| V8 | 15.2.124.45 | **15.6.75.32** (`5d6b2c77e4`) |
| `v8` submodule | denoland/v8 `15.2-lkgr-denoland` | chromium.googlesource.com/v8/v8 at the release commit |
| `build` submodule | denoland/chromium_build | chromium.googlesource.com/chromium/src/build at V8's DEPS pin (`bc0661cf80`) |
| embedder patches | commits of those two repositories | `denext/patches/{v8,build}/*.patch`, applied by `tools/denext_patches.py` |
| crate version | `152.2.1+denext.1` | `156.0.0+denext.1` |

### Source

- **The patches.** denoland keeps rusty_v8's embedder patches as commits on denoland/v8
  (`<ver>-lkgr-denoland`, 4 patches) and denoland/chromium_build (8 patches). Neither has a 15.6
  branch, so the submodules now point at Chromium's own repositories and the patches live here as
  `git format-patch` files: `python3 tools/denext_patches.py` applies them (idempotent; `--check`
  verifies). The 4 V8 patches apply cleanly to 15.6. Of the 8 build patches, "Disable TARGET check
  in rust/run_bindgen.py" was ported by hand (upstream reformatted the block); the others apply
  cleanly. `release-denext.yml` runs the script after checkout.
- **The other submodules** moved to V8 15.6's `DEPS`: `buildtools`, `tools/clang`, `tools/win`,
  icu, abseil-cpp, libc++, libc++abi, libunwind, llvm-libc, fast_float, partition_alloc and
  `third_party/rust`. jinja2, markupsafe, fp16, simdutf, highway and dragonbox did not move.
- **metagen off.** V8 15.6 generates its instance types with `metagen`, which needs a separately
  downloaded libclang package (`third_party/llvm-libclang`, a GCS entry in `DEPS`), `gn` and a
  bare `python` on `PATH`. `build.rs` passes `v8_use_metagen_instance_types=false`, the
  configuration of V8's own "no metagen" builders: Torque emits the instance types instead (it runs
  either way), and the metagen action leaves the build graph. `GN_ARGS` can override it.

### API changes (V8 15.2 → 15.6)

C++ (`src/binding.cc`):

- `SetNativeDataProperty` takes only `AccessorNameSetterCallbackV2`
  (`PropertyCallbackInfo<Boolean>`), for both `ObjectTemplate` and `Object`.
- `Object::GetPrototypeV2` / `SetPrototypeV2` are `GetPrototype` / `SetPrototype` again.
- `PropertyCallbackInfo::HolderV2` is `Holder` again.
- `CppHeap::Terminate` is gone (a `CppHeap` tears down when destroyed);
  `v8__CppHeap__Terminate` is a no-op, so `cppgc::Heap::terminate` stays.
- `Isolate::GetContinuationPreservedEmbedderData` returns `Local<Data>`; the binding casts it back
  to `Value` (only values are ever stored, and the unset default is `undefined`).
- `MicrotaskQueue` is always garbage collected: the queue handle always holds a
  `cppgc::Persistent`.

Rust (public API):

- **Breaking:** `AccessorNameSetterCallback` (`ObjectTemplate::set_accessor_with_setter`,
  `Object::set_accessor_with_setter`, `AccessorConfiguration::setter`) callbacks take
  `ReturnValue<Boolean>` instead of `ReturnValue<()>`. `rv.set_bool(false)` reports a failed set
  (a `TypeError` in strict mode); leaving it unset reports success.

Behaviour:

- `SyntheticModule` evaluation steps must return a Promise (V8 `CHECK`s it since 15.3).
- **JavaScript in interrupt callbacks.** V8 15.6 builds with
  `v8_disallow_js_in_api_interrupts_is_checked` on (except for Node), which runs every
  `Isolate::RequestInterrupt` callback under `DisallowJavascriptExecution` and aborts the
  process if one runs JavaScript ("Invoke in DisallowJavascriptExecutionScope"). Embedders
  dispatch inspector messages from interrupts (the Deno fork's inspector does), and the fork's
  `--trace-sigint` captured its stack there (`specs::node::trace_sigint::*_busy` aborted), so
  `build.rs` passes `v8_disallow_js_in_api_interrupts_is_checked=false`, V8's configuration for
  Node (test `request_interrupt_callback_runs_javascript`). `GN_ARGS` can override it.
- **Live edit is gone** from V8: `Debugger.setScriptSource` always fails ("setScriptSource
  functionality no longer available") and `--inspector-live-edit` is no longer a flag. Not a
  binding change, but embedders that hot-replace modules must restart or reload instead.

### Build fixes

- **ICU headers.** V8 15.6 no longer forwards ICU's public config to its dependents, so
  `binding.cc`'s `#include "unicode/locid.h"` found a *system* ICU (Ubuntu's ICU 74) and the
  tests failed to link (`icu_74::Locale::getDefault()` undefined). `BUILD.gn` adds
  `//third_party/icu:icu_config` to `rusty_v8_config`.
- **`binding.cc` compile errors**, found by the build rather than predicted: besides the API list
  above, the untagged `Context::{Get,Set}AlignedPointer…EmbedderData` are gone; the binding passes
  `v8::kEmbedderDataTypeTagDefault`, which is what the untagged forms used, and the Rust API stays
  untagged.
- **Out-of-range embedder data reads.** V8 15.2's untagged `GetAlignedPointerFromEmbedderData`
  was an inline read with no bounds check; the checked getter 15.6 leaves aborts the process
  (`Fatal error in v8::Context::GetAlignedPointerFromEmbedderData(): Index too large`) for a slot
  past the context's embedder data. The Deno fork's `node:vm` code reads such a slot on its main
  context to tell vm contexts apart (its `specs::node::vm_wasm_streaming` aborted).
  `Context::get_aligned_pointer_from_embedder_data` now returns null for a slot past the
  context's embedder data (test `context_aligned_pointer_out_of_range_is_null`), which is how an
  unset slot already reads.

### Snapshot creators and concurrent isolates

`tests/slots.rs` aborted intermittently under a plain `cargo test` (8 of 60 runs on 15.2, 2 of 60
on 15.6, Linux x86_64) with `vector.h:415: libc++ Hardening assertion __n < size() failed:
vector[] index out of bounds` in `Deserializer::ReadReadOnlyHeapRef`, or V8's `Check failed:
IsFreeSpaceOrFiller(filler)`, or a SIGSEGV. Its tests run on parallel threads of one process, and
one of them (`clear_all_context_slots`) makes a snapshot. Skipping that test: 0 of 60.

The cause is in V8's design, not in concurrent deserialization: every isolate of a process shares
one read-only heap (the isolate group's), set up by the first isolate created. When that is a
`SnapshotCreator`, V8 leaves the heap writable (`--extensible-ro-snapshot`, on by default) until
`CreateBlob` (or the creator's destructor) promotes objects into it and seals it, which detaches
its pages into the shared space and **deletes** the space the creator started with
(`ReadOnlyHeap::InitFromIsolate` → `Heap::ReplaceReadOnlySpace`). An isolate created in that
window attaches to the creator's writable space: on another thread it reads the page vector while
the creator appends to it, or allocates into it (the creator's own `ReadOnlySerializer` then
crashed walking the pages), and on any thread it keeps `Heap::read_only_space_` pointing at the
space V8 deletes (a use-after-free). V8's comment on that path expects it only in `mksnapshot`.

The binding now enforces the window (`snapshot::read_only_heap_guard`): while a snapshot creator
is the isolate group's only isolate and has not created its blob, `Isolate::new` and another
`snapshot_creator` wait for it on other threads and panic on the creator's own thread (where
waiting would never end). Snapshots are unchanged (the creator still extends read-only space).
Test `test_snapshot_creator_concurrent_isolates` (its own binary, so the creator is the first
isolate) failed 9 of 20 runs without the guard and 0 of 60 with it; `tests/slots.rs` 0 of 100.

**The window reopens** (fixed in `denext.3`). The guard took the heap to be sealed for
good once a regular isolate had existed. V8 frees it when the group's last isolate is disposed
(`IsolateGroup::RemoveIsolate`), and the next isolate sets up a new one, so a snapshot creator
created after the process ran out of isolates had a writable heap and no guard, and regular isolates
on other threads attached to it: the guard only helped when a creator was the very first isolate.
Whether this explains the aborts of `deno_core`'s lib tests on parallel threads
(`vector.h:419: libc++ Hardening assertion __n < size() failed`, 3 of 33 runs) is not established.

The guard now counts the group's isolates. Whether a creator joins an empty group is only known
while no isolate is being created or disposed, so a creator is constructed alone, while regular
isolates and disposals may still overlap each other; creating or disposing an isolate takes a mutex
where it used to take one atomic load. Beside a live regular isolate the heap is sealed, and a
creator holds nothing up. Test `test_snapshot_creator_after_last_isolate` empties the group before
each creator.

**Isolates of another snapshot** (fixed in `denext.3`). The shared read-only heap is set up from the
snapshot of the isolate that joins the empty group, and V8 attaches every later isolate to it
whatever its own snapshot holds. A snapshot whose creator extended the heap has a read-only image
of its own, and its startup data refers to read-only objects by page and offset in that image. An
isolate made from it while the group holds V8's built-in image reads past the heap's pages:
`vector.h:419: libc++ Hardening assertion __n < size() failed` in
`Deserializer::ReadReadOnlyHeapRef`, deterministically and on one thread (default isolate alive,
then `Isolate::new` from such a blob: 5 of 5 aborts on 15.6.75.33, the same on 15.2.124.45 at
`vector.h:415`). The reverse order resolves references to the wrong objects without a crash. V8
checks this only in debug builds (`ReadOnlyArtifacts::VerifyChecksum`: "make sure it's always the
same snapshot"). This, and the reopened window above, are what `deno_core`'s lib tests hit on
parallel threads: its snapshot tests load the snapshots they make while other tests hold built-in
isolates.

The guard now also tracks the group's read-only image, by the read-only checksum in the snapshot
blob's header (`kReadOnlySnapshotChecksumOffset`, byte 12; V8's built-in snapshot is its own
image, never equal to a blob's). An isolate of another image waits until the group is empty and
then sets the heap up from its own; isolates of the group's image are held back for up to 5 s
meanwhile so the group drains, unless their thread already owns an isolate. Where the wait could
never end (the thread owns an isolate of the other image) or outlasts 120 s, creation panics with
the cause. A process whose isolates all come from one snapshot, as Deno's do (`CLI_SNAPSHOT`),
never waits. A creator that joins a sealed heap cannot extend it, so the guard records the blob it
makes as that heap's image (rusty_v8's `test_api` makes such snapshots beside live isolates).
Test `test_snapshot_read_only_image`: 5 of 5 aborts on the released guard, 20 of 20 passes here;
the whole suite passes (Linux x86_64, prebuilt 15.6.75.33 archive; `test_api` 5 of 5).

**Review before release.** Three changes. (1) The guard removes an isolate from its owners before
V8 disposes it: it used to remove the entry by address afterwards, so when V8 created another
isolate at the same address meanwhile, the entry of the new isolate could go instead, and the
disposing thread then looked as if it still owned an isolate (and would panic on its next isolate
of another image). (2) Once the group has drained, an isolate that waited to set up another image
goes first: isolates of the drained image are held back from an empty group too, within their 5 s,
where any thread that took the mutex first could set the old image up again and send the waiting
one into another drain, up to its 120 s panic. (3) The bookkeeping is one `Guard` value, so the
unit tests in `src/snapshot.rs` drive it with stand-in isolates and short timeouts, and owners are
kept in a map instead of a list. The unit tests cover both fixes (each fails without its fix), a
single image never waiting under 8 threads, the hold-back running out, and both panics.

Waits that can still last: an isolate waits without a limit while another thread's snapshot creator
holds the heap open, and a creator waits without a limit for creations and disposals in flight (one
that V8 runs embedder code in, such as a backing store's deleter, must not wait for a thread that is
creating a creator). A thread that waits for the group to drain while it holds a lock that the other
image's disposal needs waits for its 120 s, then panics. An isolate used on another thread than the
one that created it (through a `Locker`) is counted for its creating thread. None of these happens in
Deno, whose runtime creates every isolate from `CLI_SNAPSHOT` on the thread that runs it.

Cost, `Isolate::new` + drop on Apple M-series (aarch64-apple-darwin, release, one isolate kept
alive): about 150 us per isolate on one thread and 49 us per isolate on 8 threads, with and without
the guard (the runs differ by less than their noise, 2 %); the guard alone, measured with stand-in
isolates, costs 46 ns per create and dispose on one thread and 193 ns on 8 contending threads.

Deno is not exposed: `JsRuntimeForSnapshot` and `create_runtime_snapshot` are reached only from
`build.rs` processes and tests, not from the runtime, `deno compile` or desktop packaging (which
embed the prebuilt `CLI_SNAPSHOT`), and its workers are created from a sealed heap (9,600 concurrent
`new Worker` on runtime 3.0.0-denext.6: no failure).

### bindgen

The phase-0 spike's open blocker. Two separate causes:

1. **`reference to unresolved using declaration` in libc++** is not the libclang version (it
   reproduces with libclang 21 and 23 alike). bindgen (clang-sys) also runs a `clang` executable
   to learn the default include paths and takes the first one on `PATH` unless `CLANG_PATH` names
   one, so a libclang 23 parse got another Clang's builtin headers. `build.rs` now sets
   `CLANG_PATH` to the `clang` beside `LIBCLANG_PATH` (`<llvm>/bin/clang[.exe]`) when it is unset.
2. **bindgen 0.72 panics `Not an item: ItemId(..)`** in `compute_bitfield_units`, on libc++'s new
   `std::aligned_union` (`__type_traits/aligned_union.h`: a recursive variadic `union __union`).
   Nothing bindgen reads uses it (it is deprecated, and only `<type_traits>` includes it), so
   `build.rs` predefines its include guard (`-D_LIBCPP___TYPE_TRAITS_ALIGNED_UNION_H`) for the
   bindgen parse only; the C++ build is unaffected.

With both, libclang **23.1.4** generates `src_binding.rs`. Its items are the same as 15.2's apart
from nested classes losing their enclosing-class prefix in the generated names (for example
`v8_String_WriteFlags` is now `WriteFlags`), which no Rust code refers to (it uses the `v8__*`
aliases of `binding.hpp`). `release-denext.yml` pins libclang 23 on every host: apt.llvm.org's
`llvm-toolchain-jammy-23` on Linux, Homebrew's `llvm` (checked to be 23) on arm64 macOS, conda-forge's
osx-64 packages of 23.1.4 (each SHA-256 pinned) on Intel macOS, and LLVM's own
`clang+llvm-23.1.4-x86_64-pc-windows-msvc.tar.xz` (SHA-256 pinned) on Windows, instead of
Chromium's libclang package. Intel macOS takes conda-forge because LLVM's 23.1.x releases carry no
x86_64 macOS tarball and Homebrew's `llvm` has no Intel bottle past 22.

### Windows SDK

V8 15.6's `build` pins `SDK_VERSION = 10.0.28000.0` in `toolchain/win/setup_toolchain.py`, passed to
`vcvarsall`, and `gn gen` fails if that SDK's directories are missing. GitHub's `windows-2022` image
stops at 26100 ([runner-images#14198](https://github.com/actions/runner-images/issues/14198)), so
`release-denext.yml` installs 10.0.28000 first, with the installer pinned by the SHA-256 in
`microsoft/winget-pkgs`, and its Authenticode signature checked. Remove the step once the image
ships this SDK.

### Verified (biscuits, Linux x86_64)

`V8_FROM_SOURCE=1 cargo build --release --lib` (2385 ninja steps, about 30 min at nice 10;
`librusty_v8.a` 204 MB) and `cargo test --release`: every suite passes (386 tests, 14 ignored),
including the updated `synthetic_module`, the new `object_set_accessor_setter_reports_failure`
(a V2 setter's `rv.set_bool(false)` throws a `TypeError` in strict mode only),
`context_aligned_pointer_out_of_range_is_null` and `request_interrupt_callback_runs_javascript`.

## `v152.2.1-denext.1`: V8 15.2.124.45 (phase 0)

Branch `denext/v152.2.0-v8.15.2.124.45`, cut from upstream tag `v152.2.0`.

| | upstream `v152.2.0` | this line |
|---|---|---|
| V8 | 15.2.124.1 | **15.2.124.45** |
| `v8` submodule | denoland/v8 `c4ca1eccb9` | denoland/v8 `7d033dd9d2` (`15.2-lkgr-denoland`, 2026-10-29) |
| crate version | `152.2.0` | `152.2.1+denext.1` |

What changed, and nothing else:

- **The `v8` submodule** moved to denoland/v8 `7d033dd9d2`. That is V8's `branch-heads/15.2` at
  15.2.124.45 (2026-10-14, the last 15.2 release) with denoland's 4 embedder patches already
  rebased on top. It carries the 44 merges Google made to 15.2 after 15.2.124.1, among them the
  fixes for two V8 bugs exploited in the wild: **CVE-2026-85046** (type confusion, fixed in
  15.2.124.21) and **CVE-2026-87491** (OOB write, crbug 543557673).
- **No other submodule moved.** V8's `DEPS` is identical between the two commits except for a
  `-vpython-spec` argument in one gclient hook, so `tools/update_deps.py` has nothing to update and
  the `build` (denoland/chromium_build) pin still contains Chromium's revision. The V8 public
  headers differ only in `include/v8-version.h`, so the Rust and C++ bindings are unchanged.
- **The crate version** is `152.2.1+denext.1`. It is a patch above upstream so it satisfies every
  `^152.2.0` requirement (the Deno fork's `libs/deno_v8` asks for `152.2.0`) when supplied through
  `[patch.crates-io]`. The `+denext.1` build metadata names the fork's build and is ignored by
  Cargo's version matching. A pre-release (`152.2.0-denext.1`) would not do: it sorts *below*
  `152.2.0` and does not satisfy `^152.2.0`.

## Release assets

`.github/workflows/release-denext.yml` (dispatch only, never scheduled) builds the release profile
with default features from source on GitHub-hosted runners for the six targets the Deno fork
ships:

- `x86_64-unknown-linux-gnu`, `aarch64-unknown-linux-gnu`
- `x86_64-apple-darwin`, `aarch64-apple-darwin`
- `x86_64-pc-windows-msvc`, `aarch64-pc-windows-msvc`

Each target runs rusty_v8's own test suite where it can execute. Each release (`v<crate>-denext.<n>`)
carries, per target, `librusty_v8_release_<target>.a.gz` (`rusty_v8_release_<target>.lib.gz` on
Windows) and `src_binding_release_<target>.rs`, plus `SHA256SUMS` and a build-provenance
attestation (`gh attestation verify <file> -R Brainwires/rusty_v8`).

## How the Deno fork consumes it

- The crate comes from the `crate` branch of this repo by git rev, through `[patch.crates-io]`.
  That branch holds only the `cargo package` output (no submodules), so Cargo never clones V8.
- The prebuilt library and binding come from this repo's release, checked against a SHA-256
  manifest in the Deno fork, then handed to `build.rs` through `RUSTY_V8_ARCHIVE`,
  `RUSTY_V8_ARCHIVE_SHA256` and `RUSTY_V8_SRC_BINDING_PATH`. Nothing is fetched from denoland's
  releases.

## Next

Patch-level bumps on `branch-heads/15.9` are a `v8` submodule move plus a release (the patches
apply unchanged within a branch). 15.9.128.65 is the branch's head on 2026-12-08.

**The patch bump is automated, by hand.** `.github/workflows/v8-patch-bump.yml` (dispatch only on
the line branch, never scheduled) runs `tools/denext_patch_bump.py`, upstream's
`tools/auto_update_v8.ts` pointed at the pinned branch:

- it moves `v8` to the `v8_tag` input or, by default, the newest tag of
  `branch-heads/<major>.<minor>`, and exits cleanly when the pin already is that tag (another
  major/minor, or an older tag, is refused);
- every other submodule whose pin V8's `DEPS` moves between the two tags moves with it (`tools/win`
  also moves `release-denext.yml`'s `TOOLS_WIN_REV`);
- the `denext/patches/v8` and `denext/patches/build` series must still apply, patch by patch;
- it bumps the crate's `+denext.<n>`, the release workflow's default tag and the README, writes the
  release notes and a section here listing the merges between the tags with their crbug ids, and
  opens a pull request into the line branch with the workflow token.

It reports how long a newer tag than the pin has been on the branch: the Deno fork's engine
staleness gate fails a runtime tag past 14 days, and also once Chrome Stable's V8 major.minor is
newer than the pin's. After the merge, dispatch `release-denext.yml` with the new tag. Locally,
`python3 -I tools/denext_patch_bump.py --dry-run` prints the bump without writing anything
(`--tag x.y.z.w` picks a tag; the fetches go to a temporary directory, never to the submodules);
`python3 -I tools/denext_patch_bump_test.py` tests its pure parts.

The next major is V8 16.0 (Chrome 160): move the submodules to its `DEPS` (as for
[15.9](#v1590-denext1-v8-159128650-chrome-stable-159), new `DEPS` entries V8's GN files reach
become submodules), re-apply or re-export the patches (`git format-patch` from a rebased checkout,
or denoland's next `-lkgr-denoland` series) and follow the binding changes. 16.0 is expected to
remove the APIs 15.9 deprecated that the binding still calls (`Context::SetEmbedderData`,
`Context::SetAlignedPointerInEmbedderData`, `RegExp::Exec`), whose replacements behave
differently; see the 15.9 section.
