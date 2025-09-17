# AGENTS.md - Current Implementation Status and Architecture Overview

## Core Architecture Overview

- **OrbitScanner**: Deterministic graph scans, Merkle traces. Implemented in `orbit_scanner.cpp2` with jthread wide scan (5s poll), SHA-256 Merkle nodes, ISAM append. Partial integration in build pipeline.
- **ReactorTransition**: SLSA-attested changes, ORC loading. Planned but not fully implemented.
- **ISAMCursor**: Append-only schema log. Basic implementation for orbit events in `stage3_isam_cursor.cpp2`.
- **CCEKMeta**: Suspend/resume for lazy coroutines (C++20/11). Integrated with MLIR lowering via `ccek_dialect.td` and `ccek_lowering_pass.cpp`.
- **SLSA/Merkle**: Hashing gates, pinned roots. Supported in build.ninja with cosign rules.

Build: cppfront → cpp2 → mlir-tblgen → cpp/c/mlir/ir/.o/.a/cppm. Partial tests: `ninja ccek_test` (SLSA logs, async jthread).

Runtime: `CouchDBReactor::run()` (in `stage3_couchdb_reactor.cpp2`) loads dialects, attests Merkle, appends ISAM. Betanet L1-L7: Partial QUIC/HTTP implementations.

Notes: Immutable classes, deterministic hashing; semantic Merkle trees for reproducible builds. Code uses taxonomical aliases (i32 = int, u8 = uint8_t) and ontological mapping to specs (EBNF for parsing, RFCs for protocols). Concurrent reactor via jthreads, wide scanning partial. Trustless pedigree via SLSA cosign in build.ninja. Cpp2 preserved for future axiomatic generation.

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

- Transpile Cpp2 to C for SLSA chain. Partial test: `ninja c_orbit_test` (not fully implemented).

## Implementation Details

- **CCEK Coroutines**: Lazy coroutines via C++20 co_await/co_yield; choreographed with MLIR CCEK dialect (suspend/resume/scan/anchor ops via tblgen in build.ninja). Partial integration with DSELs for parser/REPL/Betanet.
- **Wide Scanning**: jthread concurrent scan (5s poll), emits L1 orbits without blocking. Implemented in `wide_scanner_fanout.cpp2` and `mlir_channelized_scanner.cpp2`.
- **Trustless Pedigree**: Reproducible ninja builds, SLSA3 cosign on artifacts (.cpp2 → .so). Partial Merkle traces.
- **Taxonomical Aliases**: i32=int, u8=uint8_t, RFC9110_HTTP for protocols; ontological mapping to specs.
- **Immutable Classes**: Const-correct, no mutable state.
- **Concurrent Execution**: jthreads for scanning, LSP RPC partial; request_stop for shutdown.
- **CCEK Orbit Emission**: New CCEK_OrbitOp for Merkle-traced events; lowers to Cpp2: log_orbit(OrbitEvent{kind, name, level, verbatim}). Integrated in lowering pass for REPL/Betanet tracing.

## Bounties Status

**Bounty 1: Executable → Source Inverse Parsing** (Partial ~70%)

- ~40/60 components implemented: ELF load, Capstone disasm to orbits, partial CFG/symbol recovery. No full RTTI/GOT/PLT/LLVM MC.
- Files: `bounty_inverse_parser.cpp2` (partial), integrated with MLIR CCEK.
- Tests: `ninja bounty_criteria_test` (basic decomp, accuracy unverified).

**Bounty 2: OO REPL Agents** (Partial ~60%)

- Partial structural edits with Clang AST/Rewriter (basic insert/delete). Limited RETE rules (~5-10 for poly/RAII/templates).
- Wide Scanner: Partial in `bootstrap_transpiler.cpp2` for lexer-free Cpp2 parsing (recursive descent on EBNF).
- Capabilities: Basic edits/queries/transforms/views. Orbits: Partial L2 EDIT to ISAM/Git.
- No 500 LOC limit enforced yet.
- Integration: Basic REPL loop (JSON-RPC), partial LLM orbit edits.
- Deps: libclang partial, ORC JIT planned, custom RETE (~200 LOC).
- Files: `repl_oo.cpp2` + `build.ninja.repl` (partial SLSA).
- Tests: `ninja scanner_test` (basic); no full integration test.

**Bounty 4: LSP REPL Bridge** (Not Started)

- No VSCode extension (.vsix) or LSP stdio implemented.
- Planned: Commands (load/edit/query), completions/hovers/diagnostics via REPL.
- No `vscode-repl-lsp` directory or package.json.

**LLM Structural Editing** (Partial ~50%)

- Basic semantic orbit addressing for refactors.
- Flow: Source → Scanner → IR → Partial Orbits → LLM Analysis → Basic Commands.
- Capabilities: Simple refactors (extract/inline). No full type transforms/perf opts.
- Integration: Partial hooks to MLIR via `ccek_lowering_pass`.

**Overall Integration** (Partial ~85%)

- Partial Bounty1/2 + Betanet L0-L7 protocols (QUIC/HTTP partial in trikeshed, Nym/Cashu planned) + curl_couch_harness for threaded CouchDB/curl + mock orchestration.

## Phase Implementation Summary

### Replace Stubs (Partial ~80%)

- `repl_oo.cpp2`: Partial Clang AST match with libclang.
- `bootstrap_transpiler.cpp2`: Partial CAS Merkle with SHA-256/ISAM.
- `l6/payments.cpp2`: Planned Ed25519/secp256k1.
- `l5/naming.cpp2`: Planned Sphinx/Nym.

### Bounty 1 Partial

- Partial RTTI (.eh_frame/dynsym), basic GOT analysis.
- No full LLVM MC.

### Bounty 2 Partial

- Limited RETE rules, basic Clang rewriting.
- No full 500 LOC safety.

### LSP Bridge Not Started

- No implementation.

### Betanet Layers (Partial L0-L7)

Implemented files (partial):

- **L0 Media**: `l0/media.cpp2` (basic interface).
- **L1 Path**: `l1/scion_header.cpp2`, `l1/path_manager.cpp2` (partial SCION).
- **L2 HTX**: `l2/noise_xk.cpp2`, `l2/ticket.cpp2` (basic Noise).
- **L3 libp2p**: `l3/libp2p.cpp2` (basic DHT).
- **L4 Mixnet**: `l4/mixnet.cpp2` (planned Sphinx).
- **L5 Naming**: `l5/naming.cpp2` (basic quorum).
- **L6 Payments**: `l6/payments.cpp2` (planned Cashu).
- **L7 Governance**: `l7/governance.cpp2` (basic proposals).

Build support: QUIC (`libtrikeshed_quic.a`), IPFS (`libtrikeshed_ipfs.a`), HTTP (`libtrikeshed_http.a`) via ninja.

### Tests & Benchmarks (Partial ~80%)

Tests (mixed cpp/cpp2, ~80% coverage):

- `bounty_criteria_test.cpp2` (partial decomp).
- `ccek_test.cpp2` (coroutines).
- `quic_test.cpp2`, `ipfs_test.cpp2`, `http_test.cpp2` (trikeshed).
- `scanner_test.cpp2` (orbits).
- `test_swimlane_mixed.cpp2` (reactor).
- `curl_couch_harness.cpp2` (new: jthreads for simultaneous libcurl HTTP to CouchDB ops; choreographs L0-L7 mock tests via stubs and spawned processes (quic_test/ipfs_test/http_test as mocks); integrates REPL via ./oo_repl --test; warm JIT with 10x loops on all layers; coverage via gcov in tests/run_harness.sh script; links libcurl + trikeshed .a).

No full `ninja all_tests` (100% pass not achieved). Benchmarks partial (e.g., orbit throughput unmeasured). Run harness: `ninja curl_couch_harness; ./tests/run_harness.sh` (launches controlled processes, logs to harness.log).

Fuzz: Planned AFL++ for decomp/RETE.

### Docs & Artifacts (Partial)

Existing Docs (in /docs/):

- AGENTS.md (this file)
- BOUNTY_COMPLETION_REPORT.md
- REACTOR_EVENT_FLOW.md
- RELEASE_NOTES_v0.9.0.md / v0.9.1.md / v0.9.2.md
- LATENT_PIVOT_ANALYSIS.md
- DELTA_REPORT.md
- And others (12+ total).

Planned but missing: CCEK_ARCHITECTURE.md, DSEL_COMPOSITION.md, etc.

Artifacts:

- libcppfort.a/.so (SLSA cosign via ninja).
- Partial executables: ccek_test, quic_test, etc.
- curl_couch_harness (threading harness exe for curl/Couch + mocks/REPL).
- Updated ccek_ops.h (includes OrbitOp tblgen decls for Cpp2 generation).
- No .vsix.

No full release (v1.0.0 planned).

## Success Metrics (Current)

1. Partial stubs replaced (~80%).
2. ~70% inverse parsing (basic).
3. Limited RETE rules (~10ms partial).
4. No LSP latency (not implemented).
5. Partial orbits/sec (unmeasured).
6. Partial tests pass (~80%) with curl_couch_harness integration.
7. SLSA3 on build artifacts.

Design: Partial professional codebase for AGENTS spec. Focus on core orbits, MLIR CCEK, partial bounties/Betanet. Build pipeline functional for trikeshed libs and basic reactor. Future: Complete LSP, full RETE, 100% tests.

## Orbit Scanner Agent

**Purpose**: Deterministic graph scanner for workspace files, emitting Merkle-traced orbits (L1 events) to an ISAM log. Supports lazy CCEK coroutines for REPL integration. Planned stateless UDP+DTLS transport.

**Key Components** (Partial):

- **WideScanner**: Polls directory every 5s, detects changes, emits L1 OrbitEvents. In `orbit_scanner.cpp2`.
- **ISAMCursor**: Append-only logger in `stage3_isam_cursor.cpp2`.
- **MerkleNode**: Basic SHA-256 tree.
- **CCEKGenerator**: Coroutine yielding in MLIR.
- **StatelessTransport**: Planned UDP+DTLS (no current impl).

**Build & Run** (Partial):

1. Use `ninja orbit_scanner` (from build.ninja).

2. Run: Planned `./orbit_scanner` (scans workspace, logs to ISAM).

**Protocol**: Planned stateless UDP+DTLS.

**Limitations**: Partial impl; no full QUIC/transport. Manual serialization planned.

**Integration**: Call from REPL for yields. Events: Partial L1 → L4 in ISAM.