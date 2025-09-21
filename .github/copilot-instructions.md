# Cppfort AI Coding Guidelines

## Project Overview
Cppfort is a multi-stage C++ transpiler that converts cpp2 (a C++ syntax extension) to standard C++20. The project emphasizes self-hosting (stage1-self-hosting branch), modular architecture, and integrity via Merkle DAG with SLSA provenance. BMAD-METHOD™ agents in `bmad-agents/` coordinate AI-driven development using FSM workflows for planning, implementation, and testing.

## Architecture Fundamentals

### Multi-Stage Transpiler Design
- **Stage0**: Segment-based transpiler (C++ implementation) with shared `stage0::syntax` tokenizer for basic cpp2-to-cpp20 conversion.
- **Stage1**: Token-based parser (cpp2 source) building AST for declarations (VarDecl, StructDecl, FunctionDecl, NamespaceDecl) and statements (ReturnStmt, ForLoop); supports mixed Cpp1/Cpp2 via PassthroughNode to avoid silent deletion.
- **Stage2/3**: Planned MLIR integration for advanced lowering; current stubs in `stage3_isam_cursor.cpp2`, `reactor_transition.cpp2`.
- **Self-Hosting**: Stage1 transpiles its own `bootstrap_transpiler.cpp2` and verifies via `build/bt_self_output.cpp`; critical for regression parity.
- **Modular Parts**: 25+ independent modules in `src/main/cpp2/stage1/parts/` (e.g., `ast_var_decl/`, `emitter_function/`, `parser_stmt/`, `lexer_comments/`, `ns_decl/`); each has dedicated `build.ninja` for isolated stage0 transpile + g++-13 compile.

### Key Components
```cpp
// Shared tokenizer and AST core
#include "syntax/tokenizer.h"  // stage0::syntax::Tokenizer, Token, TokenKind
#include "syntax/runtime_shim.h"  // Removes cpp2util.h dependency
ASTNode hierarchy  // TranslationUnit, NamespaceDecl, FunctionDecl, PassthroughNode (for unparsed C++)

// BMAD Agents Coordination
bmad-agents/orchestration/bmad_orchestrator.cpp2  // FSM-driven agent activation (analyst, architect, dev, QA)
bmad-agents/fsm/agent_workflows.yaml  // States: planning_phase, development_phase, transitions on prd_approved
bmad-agents/core/bmad_agents.json  // Roles: transpiler-analyst (requirements), parser-scrum-master (stories), debug-engineer (MCP)
```

### Data Flows
- **Parsing Pipeline**: Tokenizer → Parser (modular parts) → AST → Emitter (cpp20 output); unparsed Cpp1 via PassthroughNode preserves original tokens.
- **Build Integrity**: Source (.cpp2) → Transpile (stage0/stage1) → Hash (.hash) → SLSA (.slsa) → Cosign (.sig) → Merkle (.merkle) with root `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`.
- **Agent Workflow**: Orchestrator loads FSM yaml → Activates agents (e.g., transpiler-dev implements stories) → Integration.sh runs ninja + harness → Debug via MCP server.
- **Why Modular?**: Isolates features (e.g., `ufcs/` for UFCS support); enables parallel development, easy regression isolation; avoids monolithic transpiler.cpp2 changes.

## Critical Issues Awareness
- **Silent Code Deletion Bug**: Stage1 parser returns `nullptr` on parse failure (e.g., `parse_decl()` in transpiler.cpp2:186-192), consuming tokens but emitting nothing—results in lost structs/classes. Fix: Implement PassthroughNode fallback in all decl/stmt parsers.
- **Mixed-Mode Preservation**: Cpp1/Cpp2 side-by-side (no nesting); use PassthroughNode for unrecognized Cpp1 to prevent deletion.
- **Regression Parity**: Target >50 passes in `build/regression_results.json`; track deltas via `ci_test_harness.sh`; BMAD iterators (marathon_regression_iterator.sh) auto-debug failures.

## Build System Patterns (Ninja-Only, No Manual Mods)

### Core Rules (from build.ninja)
```ninja
rule transpile_cpp2
  command = $cppfront $in -o $out  # Stage0 bootstrap; Stage1 uses self
  depfile = $out.d

rule cxx
  command = g++-13 $cxxflags -MD -MF $out.d -c -o $out $in  # C++20, includes src/main/cpp{,2}/stage1
  depfile = $out.d

rule gen_hash
  command = openssl dgst -sha256 -binary $in | xxd -p -c 256 > $out

rule gen_slsa_provenance
  command = echo '{"_type": "https://in-toto.io/Statement/v0.1", ...}' > $out  # Full metadata

rule verify_merkle_chain
  command = echo "Merkle chain verified: root $root_hash for $in"  # Integrity check
```

### Key Targets
```bash
ninja -C build full_build  # Lib + bootstrap + self-host test + SLSA/Merkle/Cosign + x402 harness
ninja -C build sandbox     # test_ci_client + x402_repl_harness (MCP REPL)
ninja -C src/main/cpp2/stage1/parts/ast_var_decl  # Modular part build
ninja clear-sandbox        # rm build/*.{o,d,cpp,h,hash,slsa,sig,merkle}; mkdir build sandbox
```

- **Integrity Chain**: Every binary (.exe, .a) generates .hash → .slsa → .sig → .merkle; verify via `ninja verify_chain`.
- **Dependencies**: Headers (.h2 → .h) hashed; orbit gen for AST events (stubbed).
- **No Direct Invokes**: Always ninja targets; g++-13 via rules; no ad-hoc scripts/compiles.

## Developer Workflows

### Builds & Self-Hosting
- Full: `ninja full_build` (includes self-transpile `bootstrap_transpiler.cpp2` → `bt_self_output.cpp`).
- Modular: `ninja -C src/main/cpp2/stage1/parts/<part>` (transpile + compile isolated).
- Clean: `ninja -t clean` or `ninja clear-sandbox` for quick resets.

### Testing & Regression
- Harness: `./scripts/ci_test_harness.sh full` (transpile + compile + run; JSON in regression_results.json; >50 passes target).
- Baseline Update: `./scripts/ci_test_harness.sh baseline`.
- Iterators: `bmad-agents/marathon_regression_iterator.sh` (auto-fixes patterns like SILENT_DELETION); `rapid_regression_iterator.sh` (MCP debug + watches).
- Punctuated: `bmad-agents/punctuated_build_iterator.sh` (step targets, interrupt on fail, options: continue/retry/stop/deep-debug).

### Debugging
- MCP Server: `./build/mcp_debug_server < debug_commands.json` (init/load/step/break/watch/continue; sessions in build/debug_traces/).
- Script: `./scripts/mcp_regress debug_single_test --test <path.cpp2> --watch tokens.size(),passthrough --trace`.
- Integration: `bmad-agents/integration.sh` (activates agents: analyst → architect → dev → QA; runs harness + MCP).
- Traces: `cat build/debug_traces/session-*.json`; watches for AST vars (e.g., tokens, node_type).

### BMAD Agent Workflows
- Orchestrate: `./bmad-agents/integration.sh` (FSM: planning → development; agents from bmad_agents.json).
- Stories: Scrum-master generates .md with context (e.g., fix-silent-deletion); dev implements via modular parts.
- Monitoring: `cat build/bmad_architecture.md`, `build/regression_results.json`; agents track metrics (passes, deltas).
- Demo: `./bmad-agents/demo_punctuated_build.sh` (simulates interrupt/debug).

## Cpp2 Syntax Extensions & Patterns
```cpp
// Declarations (order-independent in pure Cpp2)
main: () -> int = { print("Hello"); }  // Function expr body
MyStruct: @struct type = { name: std::string; value: i32; }  // @struct for POD
my_var: std::string = "hello";  // Init safety checks

// Features: UFCS, Inspect, Contracts, Interpolation
N::func.call(arg);  // UFCS chaining
inspect (x) { when (int) { ... } }  // Pattern match
requires (x > 0) { ... }  // Contracts (stubbed to asserts)
print("Hello, (name)$!");  // Interpolation to std::format

// Mixed: Side-by-side, no nesting; PassthroughNode for Cpp1
#include <iostream>  // Cpp1 passthrough
N: namespace = { func: () = print("Cpp2"); }  // Cpp2
int main() { N::func(); }  // Cpp1 calls Cpp2
```

- **Safety**: Bounds/lifetime checks (e.g., mixed-bounds-check.stderr); assert on null/optional.
- **Regression Examples**: `src/test/regression-tests/` (pure2-*, mixed-*); expect .stderr for fails.
- **Avoid**: Nesting Cpp1 in Cpp2; direct cppfront refs (use stage0); manual builds.

## Conventions & Anti-Patterns
### ✅ DO
- Modular parts for features (add `build.ninja` with stage0 transpile + g++-13).
- Shared includes: "syntax/tokenizer.h", "stage1/mcp_debug.h"; namespace `stage0::syntax`.
- BMAD integration: Use orchestrator for multi-agent tasks; embed context in stories.
- Tests: `./scripts/ci_test_harness.sh`; update baselines; use iterators for auto-debug.
- Integrity: Always full chain (hash/slsa/sig/merkle); verify root hash.

### ❌ AVOID
- Silent deletion: Always fallback to PassthroughNode on parse fail.
- Direct g++-13/cppfront: Use ninja rules/targets only.
- Monolithic changes: Edit transpiler.cpp2 minimally; prefer parts/.
- Ad-hoc scripts: No python/bash loops; use checked-in ninja/MCP.
- Generic C++: Focus cpp2 extensions (UFCS, inspect, contracts); preserve mixed-mode.

## Integration Points
- **External**: g++-13 (C++20), openssl (hash), cosign (sig), ninja (build), clang++ (link).
- **Cross-Component**: AST visitor for emit (e.g., emit_namespace → nested braces); MCP for parser/emitter debug.
- **BMAD**: Agents call ninja (`full_build`), harness (`ci_test_harness.sh`), MCP (`mcp_regress`); output to build/bmad_*.md, debug_traces/.

## Key Files/Dirs
- `src/main/cpp2/stage1/transpiler.cpp2`: Core parser (fix silent deletion here).
- `build.ninja`: All rules/targets (transpile, cxx, integrity).
- `scripts/ci_test_harness.sh`: Regression (g++-13, JSON results).
- `bmad-agents/integration.sh`: Agent coord (FSM, ninja delegation).
- `build/regression_results.json`: Metrics (>50 passes).
- `src/test/regression-tests/`: Tests (mixed-*, pure2-*; .stderr for analysis).
- `build/debug_traces/`: MCP sessions (watches, steps).

This captures discoverable patterns for immediate productivity; focus on modular fixes, BMAD orchestration, and integrity chains.