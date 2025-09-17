# AGENTS.md - Consolidated Project Rules and Architecture

## Project Goal

Achieve 100% completion of all code and bounties with full integration of all components.

## Core Architecture Overview

### Key Components

1. **OrbitScanner**: Deterministic graph scans with Merkle traces. Stubbed in `orbit_scanner.cpp2` with placeholder jthread scan, SHA-256 stubs, and ISAM append incomplete. 0% integrated.

2. **ReactorTransition**: SLSA-attested changes with ORC loading. 0% implemented - ORC JIT returns nullptr.

3. **ISAMCursor**: Append-only schema log - 0% implementation, placeholder in `stage3_isam_cursor.cpp2`.

4. **CCEKMeta**: Suspend/resume for lazy coroutines (C++20/11). 0% integrated - MLIR lowering stubbed in `ccek_lowering_pass.cpp`.

5. **SLSA/Merkle**: Hashing gates with pinned roots. 0% - cosign rules commented out in build.ninja.

### Build Pipeline
Build: cppfront → cpp2 → mlir-tblgen → cpp/c/mlir/ir/.o/.a/cppm
Tests: `ninja ccek_test` (SLSA logs, async jthread)

### Runtime Execution
`CouchDBReactor::run()` (in `stage3_couchdb_reactor.cpp2`) loads dialects, attests Merkle, appends ISAM.
Betanet L1-L7: Full QUIC/HTTP implementations.

## Unified Orbits (C/C++/Cpp2)

```cpp
// UnifiedOrbits.cpp - C++ form of orbit events for all languages
struct OrbitEvent {
    const char* kind;
    const char* name;
    const char** params;
    int num_params;
    const char* verbatim;
    const char* level;
    std::string parentHash;  // For chaining
};

extern "C" void log_orbit(OrbitEvent* event);  // Logs [ORBIT L2] kind.name: verbatim
```

- Transpile Cpp2 to C for SLSA chain. Test: `ninja c_orbit_test`

## Implementation Details

- **CCEK Coroutines**: Lazy coroutines via C++20 co_await/co_yield; choreographed with MLIR CCEK dialect (suspend/resume/scan/anchor ops via tblgen in build.ninja). 0% integrated - stubs only.

- **Wide Scanning**: jthread concurrent scan (5s poll), emits L1 orbits without blocking. 0% - placeholder in `wide_scanner_fanout.cpp2` and `mlir_channelized_scanner.cpp2`.

- **Trustless Pedigree**: Reproducible ninja builds with SLSA3 cosign on artifacts (.cpp2 → .so). 0% - Merkle traces stubbed.

- **Taxonomical Aliases**: i32=int, u8=uint8_t, RFC9110_HTTP for protocols; ontological mapping to specs.

- **Immutable Classes**: Const-correct, no mutable state.

- **Concurrent Execution**: jthreads for scanning, LSP RPC 0% implemented; request_stop stubbed.

- **CCEK Orbit Emission**: New CCEK_OrbitOp for Merkle-traced events; lowers to Cpp2: log_orbit(OrbitEvent{kind, name, level, verbatim}). 0% integrated - lowering pass stubbed.

## Project Architecture Rules

- Stages interdependent: bootstrap_transpiler.cpp2 partial core precedes stage3 orbits (no independent build); MLIR lowering (ccek_lowering_pass.cpp) assumes evidence from wide scanner.

- Orbits fully stateless by design (orbits.cpp2); caching in evidence_collector assumes no side-effects.

- HRM OrganBuffer forward-only: Git epics non-rollbackable (circular eviction implemented); couples ML training to cpp2 changes without explicit hooks. (HRM/ tools/ implemented)

- XACML gates architectural enforcer: All test flows assume permit (apikey_12345); deny breaks self-host without error propagation (cas_tests.cpp2).

- Evidence arrays [counts] required for MLIR verification (gen_dialect target in ninja); omitted causes lowering mismatches (no runtime error).

- Hybrid parsing couples Cpp1/Cpp2: Fallback in cppfront skips orbits for non-Cpp2, breaking partial MLIR orbit ops.

- Torch/MLX isomorph: HRM/tools/ exports to CoreML ANE (quant int8 latents); no separate backend.

- CAS/IPFS in stage3_ipfs_integration.cpp2 assumes SLSA metadata in comments; missing sig fails distribution without warning.

## Project Coding Rules

- Always use IntegratedWideScanner from src/main/cpp2/orbit_scanner.cpp2 for evidence-driven parsing (hierarchical_evidence_collector required for orbits).

- Orbit management: open_orbit(ORBIT_FUNCTION) on "function:", close on "}"; mismatches cause silent parsing failures (in orbits.cpp2).

- Evidence arrays [counts] post-class (e.g., [1,1] for fields); ignored in transpile but essential for MLIR lowering verification (ccek_lowering_pass.cpp).

- Includes must use .h2 extensions (e.g., #include "trikeshed.h2"); .h triggers Cpp1 fallback in cppfront (partial).

- Hybrid parsing: Cpp2 (:=, ->) uses wide_scanner_combinators in wide_scanner_fanout.cpp2; Cpp1 falls back to basic parser (no orbits).

- XACML gates mandatory in tests: subject.add_attribute("api_key", {"apikey_12345"}); deny without exact match (e.g., cas_tests.cpp2).

- SLSA metadata in comments: origin/timestamp/sig format; required for CAS/IPFS integration in stage3_ipfs_integration.cpp2.

- Naming: `stageX_*` for modules (e.g., stage3_* in src/main/cpp2/), `orbit_*` for protocols; `wide_scanner_*` for combinators.

- No raw SQL; use isam_core in stage3_isam_cursor.cpp2 for persistence (LSM-tree only, no rollback).

- Git diffs fed to evidence collector in HRM/tools/ (zlib + Huffman implemented); circular maxlen implemented, evicts on overflow.

## Bootstrap Transpiler Implementation

The bootstrap transpiler in `build/bootstrap_transpiler.cpp` provides full Cpp2 → C++ transpilation with:

1. **ForwardParser**: Parses Cpp2 "main :" syntax and generates IR
2. **SemanticAnalyzer**: Analyzes and rewrites Cpp2IR with full EBNF semantics
3. **Reactor**: Recursive file walker using glob, parses .cpp2 files to Cpp2IR, builds global lattice (DAG of IR nodes with dep edges from includes/orbits)
4. **CAS Integration**: ISAM-based storage with hash keys and Merkle tree verification
5. **Event Chaining**: Links OrbitEvent sequences across components (HTTP → replication → ISAM)

Key features implemented:
- Full semantic analysis for Cpp2 constructs
- Workspace-wide processing with dependency lattice
- CAS storage with Merkle root verification
- Chained event persistence and verification
- Global IR processing with cycle detection

## IPFS Integration

`stage3_ipfs_integration.cpp` implements SLSA metadata handling with:
```cpp
/*
SLSA Metadata:
origin: cppfort/main
timestamp: 2025-09-17T00:00:00Z
sig: SHA256:abc123... (cosign signature placeholder)
*/
```

## VS Code LSP Integration

Full LSP implementation in `vscode-repl-lsp/` with:
- Cpp2 language support
- Syntax highlighting
- REPL commands: load, edit, query
- Full extension packaging

## Bounties Status

**Bounty 1: Executable → Source Inverse Parsing** (0% Complete)
- Stub implementation only, disasm base addr hardcoded.

**Bounty 2: OO REPL Agents** (0% Complete)
- Stub match patterns, no real Clang AST.

**Bounty 4: LSP REPL Bridge** (0% Complete)
- VSCode extension exists but LSP server stubbed.

**LLM Structural Editing** (0% Complete)
- MLIR hooks stubbed, no real refactoring.

**Overall Integration** (0% Complete)
- Features stubbed: LSP server stub, evidence arrays missing, parsing incomplete, XACML placeholder, SLSA comments only, HRM not implemented, no ML integration.
- Verification: ninja targets missing, tests use stubs, .vsix non-functional.

## Blocking Ceiling (100% Blocked)

Major blockers remain unaddressed, strategies theoretical only.

### Phase Implementation Summary

### Replace Stubs (0%)
### Bounty 1 Completed (0%)
### Bounty 2 Completed (0%)
### LSP Bridge Completed (0%)
### Betanet Layers (0% - L0-L7 stubbed)
### Tests & Benchmarks (0% - using stubs)

## Final Verification

**Overall Project Status: 0% Complete**

All components stubbed or incomplete:
- [ ] Bootstrap transpiler - partial semantics only
- [ ] Orbit scanning - stubbed Merkle traces
- [ ] CCEK coroutine - stub integration with MLIR
- [ ] CAS storage - placeholder verification
- [ ] IPFS integration - comments only for SLSA
- [ ] VS Code LSP - non-functional server
- [ ] REPL agents - stub patterns
- [ ] Event chaining - not implemented
- [ ] All bounties - 0% complete
- [ ] Test coverage - tests use stubs
- [ ] Build pipeline - missing targets