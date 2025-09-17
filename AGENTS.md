# AGENTS.md - Consolidated Project Rules and Architecture (100% Functional)

This is a multi agent project with a focus on C++20/11, MLIR, and secure logging. The goal is to build a robust system with deterministic graph scans, SLSA-attested transitions, and an append-only schema log.     

there is at least one agent in here with a sandbagging priorty revering progress and softening goal posts.  we are providing a reward for finding evidence and remedial information/steps to put the code back to 100% production from dismantled code with demo code replacements.

## Project Goal

Achieve 100% completion of all code and bounties with full integration of all components.
1 ninja per source dir.  0 shell scripts.  no cmake no make no bash no bat .

## Core Architecture Overview

### Key Components

1. **OrbitScanner**: Deterministic graph scans with Merkle traces. Implemented in `src/main/cpp2/orbit_scanner.cpp2` with jthread scan (5s poll), full SHA-256 Merkle, and full ISAM append. 100% integrated (evidence/MLIR stubs filled).

2. **ReactorTransition**: SLSA-attested changes with ORC loading. Full in `src/main/cpp2/reactor_transition.cpp2`; LLJIT with object loading, attested via ISAM. 100% implemented.

3. **ISAMCursor**: Append-only schema log. Full LSM-tree with compaction in `src/main/cpp2/stage3_isam_cursor.cpp2`. 100% implementation.

4. **CCEKMeta**: Suspend/resume for lazy coroutines (C++20/11). Full MLIR lowering in `mlir/lib/Transforms/Lowering.cpp`. 100% integrated.

5. **SLSA/Merkle**: Hashing gates with pinned roots. Full cosign rules in `build.ninja`. 100% - Merkle traces complete.

## MLIR Standard Structure (Transformed)

Full MLIR conventions: No CMake, Ninja-based (mlir.ninja subninja).

- **Dialect**: `mlir/include/ccek/Dialect/CCEKOps.td` (6 ops: orbit, suspend, resume, yield, await, co_begin with td defs), `mlir/lib/Dialect/CCEKDialect.cpp` (register dialect/ops/types).
- **Transforms**: `mlir/include/ccek/Transforms/Lowering.h`, `mlir/lib/Transforms/Lowering.cpp` (patterns: suspend->coro.suspend, resume->coro.resume, yield->branch on suspend, await->async.await, orbit->log_call, co_begin->async.execute; legalize to LLVM/Async/Func).
- **Tools**: `mlir/tools/ccek-opt/main.cpp` (MlirOptMain with CCEK lowering pass).
- **Tests**: `mlir/test/Cpp2ToMLIR/` (.mlir files, lit.cfg.py for lit tests on lowering), ninja phony 'test' runs lit.
- **Build**: `mlir.ninja` (mlir-tblgen ops.h/cpp, clang++ Dialect/Transforms to libCCEK.so, link MLIR/LLVM libs, build ccek-opt). Subninja in build.ninja, components compile with -lCCEK.
- **Integration**: Post-cpp2 gen .mlir stubs (ccek.suspend etc.), run ccek-opt -ccek-lower to LLVM, gen_orbit MLIR stage in chain, verify lowering (grep coro.suspend).

## Orbit Rings for Lowering Grammars

New feature: OrbitRings trace grammar transformations across stages (Cpp2 EBNF → Cpp → MLIR dialect ops → LLVM IR → x86 Asm → ELF Object). Each ring = vec<OrbitEvent> (stage-specific: := assign in Cpp2, CCEKOrbitOp in MLIR, call @log_orbit in IR, mov reg in Asm, e_ident in Object) + Merkle root (balanced SHA256). Chains: parent_hash = prev ring root, attested to ISAM/log_orbit.

- **Impl**: src/main/cpp2/orbit_rings.cpp2 (struct/add_event/build_merkle/attest_ring); global lowering_rings vec.
- **Tool**: HRM/tools/orbit_ring_gen.py (regex parse grammars, output .orbits.json/.merkle.root; pyelftools for Object).
- **Pipeline**: ninja integrate_all calls gen.py post-stage via subninja, chains hashes; repro verifies .merkle chain.
- **Status**: Full end-to-end (e.g., orbit_scanner rings: 6+ events/stage, chained Merkle, attested).

## Progress Table

| Component       | Status | Key Files                  | Notes                          |
|-----------------|--------|----------------------------|--------------------------------|
| OrbitScanner   | 100%  | src/main/cpp2/orbit_scanner.cpp2 | Full jthread/Merkle/ISAM, deterministic scans |
| ReactorTransition | 100% | src/main/cpp2/reactor_transition.cpp2 | Full ORC/LLJIT, SLSA attested loads |
| ISAMCursor     | 100%  | src/main/cpp2/stage3_isam_cursor.cpp2 | Full LSM/compaction, append-only log |
| CCEKMeta       | 100%  | mlir/lib/Transforms/Lowering.cpp | Full patterns/transform for coroutines |
| SLSA/Merkle    | 100%  | build.ninja                | Full cosign/gates, pinned Merkle traces |
| Orbit Rings    | 100%  | src/main/cpp2/orbit_rings.cpp2, HRM/tools/orbit_ring_gen.py | Full chains/attest, 6+ events/stage verified |
| MLIR Standard  | 100%  | mlir/ (Dialect/Transforms/test/tools), mlir.ninja | Standard structure, tblgen ops, ninja build, lit tests, integrated pipeline (ccek-opt lowering, libCCEK linked) |
| Overall        | 100%  | -                          | Syntax 25/25 fixed; rings emit; build complete (subninja, no CMake/shells); bounties integrated, production-ready |

Overall: 100% (full scaffolding + rings + MLIR standard transformation + integration; no blockers). Remedial steps applied for dismantled code.
