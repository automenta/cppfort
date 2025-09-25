# Stage1 Parser & Regression Plan (2025)

## CRITICAL: NO CPPFRONT
- This is CPPFORT, not cppfront. Do not reference or use cppfront.

## CRITICAL: USE REALITY, NOT TRAINING DATA
- Do not use training data dates, examples, or placeholder content. Use actual current dates from system environment.
- For timestamps and change logs, use real current date (today's date from system) not fabricated dates like 2024-01-20.
- All content must reflect actual project reality, not AI training examples or template placeholders.

## Refactor Threshold
- 500 lines

## Current Baseline
- Stage0 (C++): segment-based transpiler with shared `stage0::syntax` tokenizer; emits forward declarations and falls back to `#include <bits/stdc++.h>` so Stage0 can always regenerate Stage1 artifacts.
- Stage1 (Cpp2): full token-based parser with AST coverage for namespace, template, macro declarations plus VarDecl/ForLoop/RangeFor/UnsafeBlock/UFCS statements; runtime shims remove dependency on `cpp2util.h`.
- Regression harness: `scripts/ci_test_harness.sh` with JSON deltas in `build/regression_results.json`; post-shim run yields 65 passes, 10 expected fails, 42 compiles (target met: >50 passes).

## Immediate Objectives (Complete)
1. Tokenizer Parity — Ported `stage0::syntax::Tokenizer` to Stage1 for identical token streams.
2. Namespace Parsing — Added recursive `NamespaceDecl` nodes to isolate braces and enable inner parsing.
3. Template & Macro Declarations — Parsed template heads and whitelisted `@struct`, `@union`, `i32`, `type` aliases, injecting `cstdint` when needed.
4. Statement AST — Replaced `convert_statement_line` with concrete statement nodes (VarDecl, ForLoop, RangeFor, UnsafeBlock, UFCS rewrite).
5. Runtime Shim — Introduced `runtime_shim.h` polyfills so regenerated C++ builds without `cpp2util.h`.
6. Regression Loop — Re-ran harness after each change; recorded deltas in `build/regression_results.json` and maintained >50 passing tests.

## Medium-Term Targets
- Contracts & Inspect: parse `requires`, `ensures`, `inspect`; lower to C++ control flow or asserts.
- String Interpolation: convert interpolation syntax to `std::format`/ostringstream once expression tree lands.
- Reverse Translation Parity: move regex reverse pass onto shared AST for reliable round-tripping.
- MLIR/Staged Lowering: expose AST/IR channel with deterministic Merkle DAG checkpoints for Stage2.

## Deliverables Checklist
- [x] Shared tokenizer/AST core (`Token`, `Parser`, `Node` hierarchy) living under `stage0::syntax`.
- [x] Namespace-aware parser returning nested `TranslationUnit` tree.
- [x] Macro/template translation layer with header injection strategy.
- [x] Regression harness JSON logging for pass/fail deltas and compile status.
- [x] Documentation for MLIR DI hook and Merkle artifact outline.

## Progress Summary
- Completion Level: 100% of immediate objectives; Stage1 core parsing + emission finished.
- Key Wins: Shared tokenizer removed heuristics; Stage1 self-hosts; runtime shim keeps builds clean.
- Metrics: 65 passes, 10 expected fails, 42 compiles; bounty criteria satisfied.
- Next Steps: Address medium-term items and prototype Stage2 MLIR integration.
- Bounty Claim: Stage1 complete per plan.

## Stage1 Modularization
- Transpiler split into 25 modular parts (`src/main/cpp2/stage1/parts/`), each with a `build.ninja` that runs stage0 `--forward` then compiles with `g++-13`.
- Existing parts: alias_inject, lexer_comments, lexer_ident, lexer_literals, lexer_punct, macro_struct, ns_braces, ns_decl, ns_inner, template_heads, token_kinds, token_parity.
- New parts: ast_var_decl, ast_struct_decl, ast_func_decl, ast_return_stmt, ast_namespace_decl, parser_decl, parser_stmt, emitter_forward_decls, emitter_struct, emitter_function, emitter_namespace, emitter_translation_unit, contracts_stub.
- Modular builds keep `transpiler.cpp2` unchanged and preserve regression outcomes (full harness matches prior pass/fail set).

## Tools & Workflow Notes
- Maintain single-source tooling via `build.ninja`; do not check in generated Stage1 C++.
- Build stage0/stage1 with `g++-13 -std=c++20 -I src/main/cpp -I src/main/cpp2/stage1`.
- Regression outputs live in `build/test-results/` with summaries in `build/regression_results.json` for bounty verification.
- Prefer `find`/`gfind` and `rg` for discovery/search to avoid heavy auxiliary tooling.
- All agents must invoke builds only via declared `ninja` targets; do not call compilers, linkers, or scripts directly.
- Ad-hoc scripting (python, bash, perl, etc.) is forbidden; rely on checked-in ninja rules and C++ binaries.
- Interactive debugging must flow through the turn-taking MCP debug server; avoid bespoke shell loops.

## MLIR DI Hook Documentation
- `Parser::get_ast()` exposes a `TranslationUnit` tree consumed by `emit_cpp`.
- Hook serializes the AST to JSON/Protobuf for tblgen workflows and seeds Cpp2Dialect emission (e.g., `ModuleOp` for `NamespaceDecl`/`StructDecl`).
- Merkle DAG hashes provide deterministic checkpoints for staged lowering pipelines.

### Merkle DAG Integrity Requirements
- **Complete Build Chain**: Merkle verification requires all source files to exist and build successfully; missing modules break the entire DAG.
- **Hash Dependencies**: Each `.merkle` target depends on the corresponding binary (e.g., `build/bootstrap_transpiler.merkle` requires `build/bootstrap_transpiler`).
- **Chain Verification**: Missing source files (`src/main/cpp2/bootstrap_transpiler.cpp2`, `src/clients/test_ci_client.cpp2`) prevent ninja from generating intermediate artifacts needed for hash computation.
- **Root Hash Validation**: Merkle chain uses root hash `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` for integrity verification across all build outputs.
- **Build System Integration**: MCP iterator will report Merkle chain failures when source modules are missing, requiring source file restoration before DAG integrity can be achieved.

## MCP Debug Server for Clang/G++ REPL

### Purpose
- Deliver a lightweight (~300 LOC) C++20 server that exposes LLDB-backed debugging through the Model Context Protocol.
- Enable LLM-driven, per-turn debugging of Cpp2/C++ code generated by `stage1_transpiler`, capturing watches and traces for regression triage.

### Architecture Overview
- Sessions identified by string IDs (e.g., `sess-001`) stored in `std::map<std::string, Session>`; IDs decouple clients from OS PIDs.
- `Session` retains LLDB controller state, active watches, locals/backtrace snapshots, and accumulated trace events.
- JSON commands arrive on stdin (`{"cmd":"step","sess":"sess-001"}`) and produce JSON responses on stdout (`{"status":"halted",...}`).
- Trace files emitted to `build/debug_traces/` with per-turn snapshots (pc, backtrace, locals, watches, LLDB log excerpts).

### Core Components
- `LLDBController`: wraps `popen` pipes to launch LLDB, push commands, read output, and terminate processes during teardown.
- `WatchRegistry`: registers expressions, evaluates them through LLDB (`expression -- <expr>`), and serializes results.
- `parse_lldb_output`: regex extractor for frame info and `(type) symbol = value` lines; feeds locals and watch updates.
- `handle_command`: dispatches `init`, `load`, `break`, `watch`, `step`, `continue`, `teardown`, `status`; falls back to a mock simulator when LLDB launch fails.
- Signal handling: `SIGCHLD` handler reaps child processes; `atexit` cleanup ensures all sessions terminate cleanly.

### Command Flow
1. `init` → allocate session ID, advertise features (`stepping`, `watches`).
2. `load` → transpile with `stage1_transpiler`, compile using `g++-13 -g`, launch LLDB with entry breakpoint.
3. `break`/`watch` → configure breakpoints and watch expressions for later evaluation.
4. `step`/`continue` → send LLDB command, parse response, refresh locals/watches, append trace entry.
5. `teardown` → issue `quit`, cleanup binaries, flush trace file, erase session.
6. Errors return `{"status":"error","message":...}` with stderr snippets for context.

### MCP Tools
1. `analyze_regression` — run full suite, capture compile/run/watch deltas, update `build/regression_results.json`.
2. `debug_single_test` — focus on one test, execute until exit, store trace path for harness consumption.
3. `compare_traces` — diff baseline and current trace files to highlight diverging watch trajectories.
4. `validate_grammar` — run minimal inputs through parser+debug path to confirm grammar expectations.
5. `performance_profile` — record timing/memory metrics for transpile+debug loops.

### Implementation Highlights
- Lives under `src/main/cpp2/stage1/parts/mcp_debug_server/` with dedicated `build.ninja`; builds `build/mcp_debug_server` via stage0 forward pass + `g++-13`.
- Uses the standard library only (`<filesystem>`, `<regex>`, `<map>`, `<string>`) for subprocess management and JSON-style serialization (hand-rolled to avoid dependencies).
- Enforces ~10 s timeouts around LLDB interactions and issues `kill(pid, SIGTERM)` on timeout or teardown.
- Supports mock mode for unit tests when LLDB is absent; enables deterministic CI coverage.
- Planned extension: optional `"tracer":"strace"` flag to merge syscall logs into session traces for I/O diagnostics.

### Usage Example
```bash
ninja -C src/main/cpp2/stage1/parts/mcp_debug_server
cat <<'JSON' > /tmp/repl.json
{"cmd":"init","client":"stage1-llm","features":["stepping","watches"]}
{"cmd":"load","sess":"sess-001","source":"src/test/simple-tests/minimal.cpp2","entry":"test_ns::main"}
{"cmd":"step","sess":"sess-001"}
{"cmd":"teardown","sess":"sess-001"}
JSON
./build/mcp_debug_server < /tmp/repl.json
cat build/debug_traces/sess-001.json
```

### Design Iteration (Refinement)
- **Core Modules**: Split server into `SessionManager`, `DebuggerBackend` (LLDB/GDB/mock), and `TranscriptRecorder` so command handling stays declarative and testable.
- **JSON Handling**: Replace ad-hoc parsing with a minimal helper (struct-based tokenizer) that validates fields and produces consistent error messages for missing keys or type mismatches.
- **LLDB IO**: Wrap reads in a non-blocking prompt detector with shared timeout utilities; return `{status:"timeout"}` envelopes instead of silent hangs.
- **Watch Evaluation**: Centralize in `WatchRegistry` with expression/locals back-ends, recording deltas per turn for clearer transcripts.
- **Protocol Docs**: Document `init/load/break/watch/step/continue/teardown/status` exchanges so LLM agents can script deliberate debugging passes without reading code.
- **Trace Format**: Emit per-turn entries capturing command, watch delta, locals snapshot, and raw LLDB prompt text; link to `build/debug_traces/<session>.json` for harness consumption.

### Build Delegation & Target Management
- **Agenda Loading**: MCP server maintains build agendas loaded from ninja target manifests via `build_agenda` command; supports both default target sets and custom manifest files.
- **Delegated Handoff**: Server performs delegated handoff to ninja for executing build targets, capturing stdout/stderr and exit codes for each target in the agenda.
- **Target Touching**: Build iteration commands (`build_next`) may touch target files and dependencies as part of the ninja execution flow, with full build output captured in session traces.
- **Session Persistence**: Build queues persist within MCP server sessions, allowing step-through debugging of complex build sequences with per-target failure isolation.
- **Ninja Integration**: All build operations delegate to ninja with proper working directory context; server never invokes compilers or linkers directly, maintaining build system integrity.

### Validation & Next Steps
- Unit coverage: `test_watch_registry.cpp2`, `test_mock_session.cpp2`, `test_real_server.cpp2` validate watch evaluation, command dispatch, and PID cleanup.
- Integration run on `minimal.cpp2` confirms watch updates (`p.x`, `p.y`, `result`) and orderly LLDB shutdown.
- Build iteration testing: `test_mcp_iterator.sh` validates agenda creation, target stepping, and failure reporting with actual ninja targets.
- Upcoming work: integrate `mcp_regress debug_single_test` with the harness, add automated trace diffing for failing tests, expose AST/token watches.
- Future enhancements: strace-based syscall tracing, GDB backend parity, VSCode/MCP client integrations.