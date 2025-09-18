
mark c++ is primary impl language

# AGENTS.md - Consolidated Project Rules and Architecture (Realistic Status)

This is a multi agent project focused on building a Cpp2 compiler and transpiler using C++20/11, MLIR, and secure logging. The goal is to create a robust system with deterministic graph scans, SLSA-attested transitions, and an append-only schema log, transpiling Cpp2 to standard C++ for production.

Primary implementation language: C++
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

6. **x402 REPL Harness**: A wrapper for the REPL environment to enforce and process A2A x402 payments, bridging the VSCode REPL extension and the x402 payment protocol. 0%.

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
| x402 REPL Harness | 0%     | docs/a2a_x402_extension.md, vscode-repl-lsp/extension.ts | Experimental; no code yet |
| Overall        | 60%    | -                                  | Partial integration, build issues (dupe rules fixed), stubs prevalent |

# Adding MCP REPL Service to CppFort

## Overview

The Model Context Protocol (MCP) REPL service extends the existing REPL in test_ci_client.cpp2 with MCP server capabilities. MCP allows for structured communication with language models (e.g., via LSP or custom protocol) for context-aware code completion, documentation, and analysis within the VSCode extension or CLI. This service runs as a daemon, handling MCP requests for workspace context, integrated with OrbitScanner for event logging and ISAM for persistent context storage.

This implementation is trustless and dogfooded: Pure C++20 with JSON over std::net (no external deps). It listens on a local socket, processes MCP requests (e.g., "get_context", "update_model"), and integrates with the reactor for Cpp2-specific responses.

### Key Features

- **Local MCP Server**: Runs an async MCP server using C++20 coroutines for handling requests like context fetching or model updates.
- **Integration with Existing REPL**: Extend test_ci_client.cpp2 to start MCP server on init, with REPL commands for testing (e.g., `mcp-get <file>`).
- **Context Management**: Uses ISAMCursor for storing/retrieving model contexts (e.g., file scans from OrbitScanner), Merkle-traced for integrity.
- **Security**: All communications over local socket with SLSA-attested events to rings. No external model deps; stubs for LLM responses (extend with internal MLIR for code gen).

### Implementation Steps

1. **Create MCP Server Core (`src/main/cpp2/mcp_repl_server.cpp2`)**:
   - Define MCP protocol (JSON-RPC like: {"method": "get_context", "params": {"file": "test.cpp2"}}).
   - Use std::net for local TCP listener (or Unix socket for Unix).
   - Handle requests asynchronously with coroutines for concurrent model context queries.
   - Integrate with WideScanner for file context, ISAM for persistence, and Reactor for processing.

2. **Extend Test CI Client (test_ci_client.cpp2)**:
   - Add `initMCPREPL` to start server thread.
   - Add REPL commands: `mcp-get <file>` (fetch context), `mcp-update <context>` (update model state).
   - Use global ISAM and rings for context events.

3. **Update Build System (build.ninja)**:
   - Add mcp_repl_server.cpp2 to libcppfort.a or separate executable.
   - Ensure no external deps; use std::net for networking.

4. **VSCode Extension Integration (extension.ts)**:
   - Extend LSP to send MCP requests to local server.
   - Handle responses for code completions, hovers, etc.

### Code Structure

#### MCP Protocol Spec (JSON)

- **Request**: `{"jsonrpc": "2.0", "method": "get_context", "params": {"file": "src/main.cpp2", "range": {"start": {"line": 1, "char": 0}, "end": {"line": 10, "char": 0}}}`.
- **Response**: `{"jsonrpc": "2.0", "result": {"context": {"type": "function", "signature": "int main()", "orbit_events": [...]}}`.

#### Sample Code Snippets

**MCP Server (`src/main/cpp2/mcp_repl_server.cpp2`)**:

```cpp2
#include <net>  // std::net for TCP
#include <coroutine>
#include "orbit_scanner.h2"  // For context scanning
#include "stage3_isam_cursor.h2"  // For context storage

struct MCPRequest {
    str method;
    json params;
};

std::string handleMCPRequest(const MCPRequest& req, ISAMCursor& isam) {
    if (req.method == "get_context") {
        str file = req.params["file"];
        // Scan file with OrbitScanner
        WideScanner scanner(".");
        scanner.process_content(read_file(file), file);
        // Store/retrieve from ISAM
        str context = "Context for " + file + ": " + std::to_string(isam.total_entries) + " events";
        return json{{"jsonrpc", "2.0"}, {"result", {"context", context}}}.dump();
    }
    return json{{"jsonrpc", "2.0"}, {"error", {"code": -32601, "message": "Method not found"}}}.dump();
}

// Coroutine handler for MCP
std::coroutine_handle<> handleMCPConnection(std::net::socket& sock) {
    // Read request, parse JSON, handle, send response
    // co_await sock.read(), co_await sock.write()
    co_return;
}
```

**Integration in Test CI Client**:

```cpp2
void initMCPREPL(int port = 5000) {
    std::thread mcpThread([]() {
        std::net::listener listener("127.0.0.1", port);
        while (true) {
            auto conn = listener.accept();
            handleMCPConnection(conn);
        }
    });
    mcpThread.detach();
}

// REPL command
} else if (cmd == "mcp-get") {
    str file;
    std::getline(iss >> std::ws, file);
    json req = {{"jsonrpc", "2.0"}, {"method", "get_context"}, {"params", {{"file", file}}}};
    // Send to localhost:5000, print response
    std::cout << "MCP Context: " << handleMCPRequest(MCPRequest{"get_context", {{"file", file}}}, isam) << std::endl;
}
```

### Dependencies

- C++20 std::net (experimental in some compilers; use Boost.Asio if needed).
- nlohmann/json for JSON-RPC (single-header version).

### Build and Test

- Add to build.ninja: Transpile mcp_repl_server.cpp2, link to libcppfort.a.
- Test: Run client, type `mcp-get src/main.cpp2` in REPL.
- Extend: Integrate with VSCode LSP for real-time context.

This adds MCP REPL service as a lightweight, integrated feature for model-driven development in CppFort.

  c++ is primary impl language

the orbit based scanner is a simd engine of deterministic combinator wide scanning and speculative meta-orbit creation of type deductions and evidence imputation   from statistical add scans

built in asyncronous channelized reactor with schoregraphed orbits creating idempotent protocol and grammar combinator ast overlays conurrently for any number of grammars to apply specualtively scanning the same input stream
