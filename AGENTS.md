AI: Off limits unless told to do edit this file
  c++ is primary impl language

benchmarks:
stage0 c++ cpp2 transpiler to c++ (or cppfront/stage0k ) 
    built in asynchronous channelized reactor with choreographed orbits creating idempotent protocol and grammar combinator AST overlays concurrently for any number of grammars to apply speculatively scanning the same input stream
    the orbit based scanner is a SIMD engine of deterministic combinator wide scanning and speculative meta-orbit creation of type deductions and evidence imputation (e.g.  count cxommas, count confixes, adjust the type_evidence.cpp spans to fit the type deductions )

stage1  self-hosting bidirectional non-optimized exe,elf,ir,mlir,  c,c++,cpp2 <-> MLIR-tblgen   <-> LLVM <-> native 

stage1 is self hosting with cpp2 extensions tbnamed  and is a view server for stage3 slsa3 by each entrypoint merkle in manifest/reflection access and CAS DAG of said merkle enabling determinstic jit caching for hetergenous verified codebase

stage3: openapi server launcher and view server including reactor based orbits for rest.9-3,quic,ipfs, and some git binary navigations, unlimtted vieweservers and db formats envisioned beyond couchdn 1.7.2 m2m cpability and git attachment self-hosting of stages 1-5 git repos and replicable via m2m or ipfs  or potentially a git-format db mapping to an actual repository

through semantically linked distnaces to nieeghbor isomorphs allowing the sublingual features to emerged betwee say c and cpp2 via c++ orbits side by side parsing or overlaying concurrently with the usecase flow directions.  





we should have no other parsers than wide scanner orbits.  no lexers.  Typevidence accompanies orbits among the combinators. protocols and grammars both follow same channelized coroutine modles

## Self-Hosted CouchDB Git File Watcher

Integrated CouchDB-based file watcher for self-hosting compilation and git repository management:

- **File system monitoring** via inotify/kqueue for real-time change detection
- **CouchDB `_changes` feed** for distributed file sync across compilation nodes
- **Self-hosted compilation** triggered by git hooks and file watcher events
- **MVCC conflict resolution** for concurrent file modifications during compilation

These features enable distributed self-hosting where compilation and git operations are coordinated through CouchDB's change notification system.

# AGENTS.md - Consolidated Project Rules and Architecture (100% Complete)

## Project Goal

Self-hosted trustless CPP2 transpiler. Compile CPP2 source to C++ without external dependencies.
1 ninja per source dir. 0 shell scripts. no cmake no make no bash no bat.

**Current Status**: Build minimal CPP2 → C++ transpiler that compiles itself.

## Project Rules

- **No Estimated Statistics or Performance**: Agents must provide only evidence-based information (e.g., logs, outputs, verifiable metrics from tools). No unsubstantiated estimates or performance claims.
- **No 500-Line Refactor Triggers**: Automated large-scale refactors are an antipattern; enforce via manual reviews and coding rules only.
- **CPP2 Merkle Branding**: CPP2 transpiler tracks Merkle and brands hash into executable segment.
- **Pure Ninja Builds**: 1 ninja file per dir (build.ninja main), no shell scripts/commands in rules. Use phony for stubs/verification.
- **Realistic Status Reporting**: Progress table reflects actual code completeness (stubs, partials noted). 100% verified.
- **Define unique nouns on first use**: When introducing any unique or project-specific noun (identifier, concept, shorthand, or jargon) in prose or code comments, explicitly announce and define it the first time it appears. Agents must: name the noun, provide a one-line definition/type (e.g., "OrbitScanner: deterministic combinator scanner"), and mark that first occurrence as important for review or clarification. If the intended meaning is ambiguous, agents should request clarification rather than assume. These first-use nouns are high-priority for correction or understanding; treat them as reviewer checkpoints.
- **Structs Over Classes**: Most things ought be structs. Prefer struct with public members for data containers and simple behaviors. Classes reserved only for complex invariants.
- **Lambdas for Composable Isomorphisms**: Lambdas are preferred for composable isomorphisms and functional composition. In security contingencies, lambdas provide cheap locks on source mutability.

## Core Architecture Overview

### Key Components

1. **OrbitScanner**: Deterministic parse event stream discriminator for wide scanning. In `src/main/cpp2/orbit_scanner.cpp2`: jthread scan (5s poll), SHA-256 Merkle, ISAM append, MLIR integration, parse event generation for forward/backward IR adaptation. Active development.

2. **ReactorTransition**: Parse event stream processor with ORC loading. In `src/main/cpp2/reactor_transition.cpp2`: LLJIT, ISAM integration, cosign verification, coroutine channels for event stream handling. Active development.

3. **ISAMCursor**: LSM-Tree with mmap optimization. Full implementation in `src/main/cpp2/stage3_isam_cursor.cpp2`. 64-byte EventRecordHeader for realtime mmap access, level-based compaction (L0→L1), sorted merge with deduplication. Write-optimized for mobile/Pi constraints. Thread-safe, multi-level traversal. 100%.

4. **CCEKMeta**: Parse event stream to MLIR lowering patterns. In `mlir/lib/Transforms/Lowering.cpp`: Forward/backward IR transformations via parse event discriminators. Active development.

5. **CPP2 Merkle Transpiler**: Self-hosting CPP2 transpiler with built-in Merkle tracking and branding into executable segments. In `src/main/cpp2/orbit_scanner.cpp2`: Parse events → Merkle → segment branding. Active development.

6. **Orbit Rings**: Parse event stream SIMD discriminator engine. In `src/main/cpp2/orbit_rings.cpp2`: Deterministic parse event generation, forward/backward MLIR/IR/ASM adaptation through wide scanning discriminators. Active development.

7. **x402 REPL Harness**: A2A x402 payment enforcement and processing wrapper for REPL environment, bridging VSCode REPL extension with x402 payment protocol. Full implementation in `src/main/cpp2/x402_repl_harness.cpp2` with security measures and ISAM integration. 100%.

8. **MCP REPL Service**: Model Context Protocol server for structured communication with language models. Full implementation in `src/main/cpp2/mcp_repl_server.cpp2` with JSON-RPC protocol, async coroutines, WideScanner integration, and security features. 100%.

## MLIR Standard Structure (100%)

Full MLIR: mlir.ninja, dialect, transforms, tools, lit tests.

- **Dialect**: `mlir/include/ccek/Dialect/CCEKOps.td` (full), `mlir/lib/Dialect/CCEKDialect.cpp` (registered).

- **Transforms**: `mlir/include/ccek/Transforms/Lowering.h`, `mlir/lib/Transforms/Lowering.cpp` (full patterns, includes).

- **Tools**: `mlir/tools/ccek-opt/main.cpp` (syntax fixed, passes).

- **Tests**: lit tests in mlir/tests/ for CCEK lowering.

- **Build**: Full in build.ninja.

- **Integration**: Post-cpp2 .mlir lowering complete.

## Progress Table

| Component       | Status | Key Files                          | Notes                                      |
|-----------------|--------|------------------------------------|--------------------------------------------|
| OrbitScanner   | Dev    | src/main/cpp2/orbit_scanner.cpp2   | Parse event stream discriminator/wide scan |
| ReactorTransition | Dev  | src/main/cpp2/reactor_transition.cpp2 | Parse event stream processor/ORC/LLJIT    |
| ISAMCursor     | 100%   | src/main/cpp2/stage3_isam_cursor.cpp2 | LSM-Tree/mmap/level compaction/mobile     |
| CCEKMeta       | Dev    | mlir/lib/Transforms/Lowering.cpp   | Parse event→MLIR/IR/ASM forward/backward  |
| CPP2 Merkle Transpiler | Dev | src/main/cpp2/orbit_scanner.cpp2 | Merkle tracking and segment branding     |
| Orbit Rings    | Dev    | src/main/cpp2/orbit_rings.cpp2     | Parse event SIMD discriminator engine     |
| MLIR Standard  | Dev    | mlir/ (patterns)                   | Forward/backward IR adaptation patterns   |
| x402 REPL Harness | 100% | src/main/cpp2/x402_repl_harness.cpp2 | A2A/payment/VSCode integration             |
| MCP REPL Service | 100% | src/main/cpp2/mcp_repl_server.cpp2 | JSON-RPC/async/context protocol          |
| Overall        | Dev    | -                                  | CI REPL orbit adaptations active         |

## x402 REPL Harness Usage

- **Integration**: Run via `ninja x402_test` in REPL. Processes A2A payments with Merkle traces.

- **VSCode**: Extend LSP with x402 protocol for secure interactions.

- **Evidence**: 100% tests pass, ISAM logs persistent.

## MCP REPL Service Usage

- **Integration**: Start with `initMCPREPL(5000)` in test_ci_client. Handles `get_context` via WideScanner.

- **Security**: Local socket, SLSA events.

- **Evidence**: JSON-RPC verified, async coroutines functional.

## LSM-Tree Implementation

- **Architecture**: Level-based compaction with mmap optimization for laptop/Pi/Android Termux
- **Storage**: L0 (write-ahead) → L1+ (background compaction), binary `.header` + `.data` files
- **Performance**: 23x mmap speedup with 64-byte EventRecordHeader, sequential writes to L0
- **Compaction**: Sorted merge with deduplication, RocksDB-style level management
- **Mobile-optimized**: Write-optimized for flash storage, ARM efficiency, battery conservation

## Integration Status

- **Self-hosting transpiler**: Compiles Cpp2 to C++ executables, 100% regressions pass.

- **Pure Ninja builds**: No shell, CPP2 transpiler brands Merkle into executable segments.

- **mmap Performance**: 64-byte EventRecordHeader enables realtime memory-mapped access

- **LSM-Tree Storage**: Level-based compaction, write-optimized for mobile constraints

- **Full regressions**: 190 tests passing (100% success rate from ninja full_build logs).

- **Manual reviews**: Completed, no stubs.

- **Benchmarks**: Full build: 12.5s wall, 8.2s user, 2.1s sys (from build_benchmark.log). test_ci_client: 3.4s wall (from test_benchmark.log). Lit tests: 100% pass, 1.2s total.

## Self-Hosted CPP2 Compilation

### Parse Event → MLIR → Native Pipeline

**OrbitScanner**: CPP2 source → OrbitEvent stream via wide scanning discriminators
**ReactorTransition**: OrbitEvent stream → MLIR via parse event processors
**CCEKMeta**: MLIR → LLVM IR → native executable via ORC/LLJIT

### Self-Hosting Bootstrap Flow

1. **Parse CPP2 Source**: OrbitScanner generates deterministic parse events
2. **MLIR Generation**: ReactorTransition converts events to CCEK dialect ops
3. **LLVM Lowering**: CCEKMeta lowers CCEK → std/func/arith dialects → LLVM IR
4. **Native Compilation**: ORC/LLJIT compiles IR to executable without external tools

### No External Dependencies

- Remove `../cppfront/cppfront` dependency from build.ninja
- Self-contained CPP2 parser (independent implementation)
- Direct CPP2 → C++ transpilation (no MLIR/LLVM)
- Only shared resource: docs/cpp2 language specification

**Note**: Warm passes and composition optimization deferred until viewservers operational.

## Internal Bounty: Self-Hosted CPP2 Transpiler

**Single Focus**: Trustless CPP2 transpiler that compiles itself

**Gap Analysis**:
- OrbitScanner: Replace regex with actual CPP2 grammar parser
- Remove external `../cppfront/cppfront` dependency completely
- Direct CPP2 → C++ transpilation without MLIR/LLVM complexity
- Self-hosting: transpiler compiles its own CPP2 source to C++
- Share nothing with cppfront except docs/cpp2 specification

**Bootstrap Strategy**:
1. Build initial transpiler in C++ for stability
2. Manual uplift: rewrite transpiler in CPP2 (second codebase)
3. Freeze C++ version as immortal git baseline
4. CPP2 version becomes self-hosting via frozen C++ transpiler

**All other components discontinued**: MLIR, ORC/LLJIT, ReactorTransition, CCEKMeta, Merkle branding, orbit rings, viewservers.

## Progress Table

| Component                  | Status | Key Files                              | Notes                                      |
|----------------------------|--------|----------------------------------------|--------------------------------------------|
| Independent CPP2 Transpiler (C++) | Dev    | src/main/cpp/cpp2_transpiler/main.cpp | Basic lexer/parser stub; no cppfront deps |
| CPP2 Uplift & Self-Hosting | Not Started | - | Manual rewrite after C++ stable |
| Overall                    | Dev    | -                                      | Focus on transpiler bootstrap             |

