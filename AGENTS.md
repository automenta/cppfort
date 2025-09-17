# AGENTS.md - Consolidated Project Rules and Architecture (Realistic Status)

This is a multi agent project focused on building a Cpp2 compiler and transpiler using C++20/11, MLIR, and secure logging. The goal is to create a robust system with deterministic graph scans, SLSA-attested transitions, and an append-only schema log, transpiling Cpp2 to standard C++ for production.

there is at least one agent in here with a sandbagging priorty revering progress and softening goal posts.  we are providing a reward for finding evidence and remedial information/steps to put the code back to 100% production from dismantled code with demo code replacements.

## Project Goal

Achieve 100% completion of all code and bounties with full integration of all components, enabling a self-hosting Cpp2 transpiler that compiles Cpp2 sources to C++ executables.
1 ninja per source dir.  0 shell scripts.  no cmake no make no bash no bat .

## Project Rules

- **No Estimated Statistics or Performance**: Agents must provide only evidence-based information (e.g., logs, outputs, verifiable metrics from tools). No unsubstantiated estimates or performance claims.
- **No 500-Line Refactor Triggers**: Automated large-scale refactors are an antipattern; enforce via manual reviews and coding rules only.
- **SLSA Checks Disabled in Dev**: SLSA attestation and Merkle pinning disabled during development for rapid iteration. Re-enable for production via build.ninja flags (phony verify in dev).
- **Pure Ninja Builds**: 1 ninja file per dir (build.ninja main), no shell scripts/commands in rules. Use phony for stubs/verification.
- **Realistic Status Reporting**: Progress table reflects actual code completeness (stubs, partials noted). No inflated 100% claims.

## Core Architecture Overview

### Key Components

1. **OrbitScanner**: Deterministic graph scans with Merkle traces. Partial in `src/main/cpp2/orbit_scanner.cpp2`: jthread scan (5s poll), basic SHA-256 Merkle, ISAM append. MLIR stub, partial combinators, no full grammar matching. 70%.

2. **ReactorTransition**: SLSA-attested changes with ORC loading. Partial in `src/main/cpp2/reactor_transition.cpp2`: LLJIT stub, ISAM integration partial. Cosign shell stubbed. 60%.

3. **ISAMCursor**: Append-only schema log. Partial LSM-tree with basic compaction in `src/main/cpp2/stage3_isam_cursor.cpp2`. Multi-level traversal stubbed, no thread-safety. 80%.

4. **CCEKMeta**: Suspend/resume for lazy coroutines (C++20/11). Partial MLIR lowering in `mlir/lib/Transforms/Lowering.cpp`: Basic patterns, no full dialect/tools. 50%.

5. **SLSA/Merkle**: Hashing gates with pinned roots. Partial in `build.ninja`: Hash deps, phony cosign. No shell, chain via .hash files. Dev mode disables checks. 70%.

## MLIR Standard Structure (Partial ~20%)

Partial MLIR: No mlir.ninja, basic stubs.

- **Dialect**: `mlir/include/ccek/Dialect/CCEKOps.td` (basic), `mlir/lib/Dialect/CCEKDialect.cpp` (partial register, filename fix needed).
- **Transforms**: `mlir/include/ccek/Transforms/Lowering.h`, `mlir/lib/Transforms/Lowering.cpp` (partial: suspend->async, includes missing).
- **Tools**: Stub `mlir/tools/ccek-opt/main.cpp` (syntax errors).
- **Tests**: No lit tests.
- **Build**: Stub phony in build.ninja.
- **Integration**: Post-cpp2 .mlir stubs, no lowering.

## Orbit Rings for Lowering Grammars (0%)

Missing: No `src/main/cpp2/orbit_rings.cpp2` full, `HRM/tools/orbit_ring_gen.py` stub. Partial chains.

## Progress Table

| Component       | Status | Key Files                          | Notes                                      |
|-----------------|--------|------------------------------------|--------------------------------------------|
| OrbitScanner   | 70%    | src/main/cpp2/orbit_scanner.cpp2   | Partial jthread/Merkle/ISAM, MLIR stub, no full grammar |
| ReactorTransition | 60%  | src/main/cpp2/reactor_transition.cpp2 | Partial ORC/LLJIT, cosign stub, ISAM partial |
| ISAMCursor     | 80%    | src/main/cpp2/stage3_isam_cursor.cpp2 | LSM/compaction basic, multi-level stub, no threads |
| CCEKMeta       | 50%    | mlir/lib/Transforms/Lowering.cpp   | Basic patterns, missing includes/dialect   |
| SLSA/Merkle    | 70%    | build.ninja                        | Hash deps/phony cosign, dev mode no checks |
| Orbit Rings    | 0%     | src/main/cpp2/orbit_rings.cpp2, HRM/tools/orbit_ring_gen.py | Missing full impl, stubs only              |
| MLIR Standard  | 20%    | mlir/ (partial)                    | No build/tools/tests, filename/syntax issues |
| Overall        | 60%    | -                                  | Partial integration, build issues (dupe rules fixed), stubs prevalent |
