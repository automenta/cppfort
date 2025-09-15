# Reactor Stem Cell → Parse Events → ISAM Recording Flow

## Complete Event Webbing Architecture

### 1. **Reactor Stem Cell** (`bootstrap_transpiler.cpp2`)
- **Location**: `src/main/cpp/bootstrap_transpiler.cpp2:375-414`
- **Entry Point**: `Reactor::processWorkspace()` line 381
- **Flow**:
  ```cpp2
  Reactor r{ .rootDir := fs::current_path().string() + "/src" };
  r.processWorkspace();  // Line 631
  ```
- **Process**:
  1. Finds all `.cpp2` files in workspace
  2. Computes content hash for deduplication
  3. Creates `ForwardParser` for each file
  4. Calls `parser.parseCpp2Main()` (line 395)
  5. Stores IR in CAS via `ISAMCursor_from_file("global_cas.isam")` (line 413)
  6. Builds Merkle tree from all hashes

### 2. **Orbit Scanner Integration** (`orbit_scanner.cpp2`)
- **Parser**: `MainOrbitParser` struct (lines 31-207)
- **Core Method**: `parseMainOrbit(bool useISAM = true)` line 36
- **Event Collection**:
  ```cpp2
  events: Vect0r[OrbitEvent] := _v();  // Line 34
  ```

### 3. **Parse Event Generation**
- **Statement Parsing** (lines 58-65):
  ```cpp2
  optional[OrbitEvent] stmtEv := parseStatement();
  if stmtEv {
      events := events + _v(*stmtEv);  // Collect in-memory
      if useISAM { /* log to tblgen */ }
  }
  ```

- **Event Types Generated**:
  - `open_orbit`: Main function entry (line 73)
  - `stmt_if`, `stmt_for`, `stmt_print`, `stmt_return`: Statement events
  - `close_orbit`: Main function exit (line 76)

### 4. **Event Cursor Creation** (`createEventCursor`, lines 141-171)
- **Structure**: Creates 5-column cursor:
  1. `kind`: Event type (open_orbit, stmt_*, close_orbit)
  2. `name`: Function/statement name
  3. `params_size`: Parameter count
  4. `verbatim_len`: Source length
  5. `orbit_id`: Event hash for Merkle

### 5. **ISAM Recording** (lines 163-169)
- **Method**: `Cursor.writeISAM(filename)`
- **Format**: CSV append to `orbit_events.isam`
  ```csv
  open_orbit,main,1,50,hash123
  stmt_print,print,1,20,hash456
  close_orbit,main,0,5,hash789
  ```

### 6. **Integration Points**

#### A. **OpenAPI Bootstrap Reactor** (`openapi_bootstrap_reactor.cpp2`)
- **Server State**: Lines 31-38
  ```cpp2
  event_log := ISAMCursor_from_file("couchdb_events.isam");  // Line 48
  ```
- **Request Logging**: Lines 66-71
  ```cpp2
  OrbitEvent event;
  event.kind := "http_request";
  event.name := method + " " + path;
  ```

#### B. **Wide Orbit Scanner** (`WideOrbitScanner::parseStream`, lines 225-239)
- **Usage**: 
  ```cpp2
  MainOrbitParser parser{ .stream := input };
  optional[OrbitEvent] evOpt := parser.parseMainOrbit(useISAM);
  ```
- **Returns**: Cursor with all collected events

### 7. **Backward Generation** (`generateCppFromOrbit`, lines 210-222)
- **Purpose**: IR → Cpp2 source reconstruction
- **Input**: OrbitEvent + MainOrbitIR
- **Output**: Valid Cpp2 code
  ```cpp2
  main : (params) -> i32 = {
      // Reconstructed from events
      print("...");
      return 42;
  }
  ```

### 8. **Test Verification** (`testOrbitEvents`, referenced)
- Parses test C++ input
- Sets `useISAM=true`
- Verifies `orbit_events.isam` created
- Checks ≥3 lines (open, statement, close)

## CouchDB Daemon Log Integration

### Integration in `stage3_couchdb_reactor.cpp2`
- **Daemon Logging**: Uses `logDaemonEvent(level, operation, details)` to capture logs as `OrbitEvent` (kind: "daemon_log", name: operation, params: [timestamp, level, hash, details]).
- **Key Operations Logged**:
  - Replication: `replicate()` calls `logDaemonEvent("INFO", "replication_start", ...)` and warns on conflicts.
  - Views: `queryView()` logs query results.
  - Documents: `putDocument()` and `getDocument()` log with Merkle roots.
- **Persistence**: `logOrbitEvent(event)` appends to "daemon_events.isam" or global CAS.
- **Test**: Integrate in `reactor.processWorkspace()`; verify events in ISAM after daemon ops.

## Event Cursor Chaining

### ChainedCursor in `bootstrap_transpiler.cpp2`
- **Structure**: `ChainedCursor` holds sequences of `OrbitEvent` (chains) with Merkle proofs.
- **Linking**: Events linked via `parentHash` (e.g., http_request → replication → isam_append).
- **Methods**:
  - `addChain(seq)`: Computes hashes, links parent-child, generates chain Merkle proof.
  - `persistToCAS(cas)`: Serializes chains to global_cas.isam.
  - `verifyChain(idx)`: Recomputes proof to validate integrity.
- **Usage in Reactor**: `chainEvents()` simulates chains per .cpp2 file, calls `eventChains.addChain()` and persists/verifies.
- **Trustless**: Merkle proofs ensure tamper-proof linking across OpenAPI → CouchDB → ISAM.

## Port Imputation (Litrebike/Litebike)

### In `wide_scanner_fanout.cpp2`
- **ProtocolPortMap**: Deterministic map for IETF ports (HTTP/80, QUIC/443 per RFC 9000, IPFS/4001, SSH/22 per RFC 4251).
- **Imputation**: `imputePort(protocol)` looks up/adds to `WAMBlock.imputedPort` for network events (e.g., if name contains "http").
- **RFC Comments**: Orbit taxonomy surrounds code:
  ```
  // open_orbit(rfc_9110_http_semantics)
  ... port imputation for HTTP ...
  // close_orbit
  ```
- **Integration**: Added to event cursor (column 4: port), used in fanout/reduce for protocol-aware parsing.
- **Deterministic**: Fixed map ensures reproducible hashes for Merkle.

## OpenAPI HTTP Logging

### In `openapi_bootstrap_reactor.cpp2`
- **Request Logging**: `logHTTPRequest(method, path, body)` creates `OrbitEvent` (kind: "http_request", name: method_path, params: [timestamp, method, path, bodyHash, headers_size, merkle_root]).
- **Response Logging**: `logHTTPResponse(response, status, requestEv)` chains as "http_response" with status/response hash.
- **RFC Compliance**: 
  ```
  // open_orbit(rfc_9110_request_logging)
  ... logging code ...
  // close_orbit
  ```
- **Persistence**: Appends to `event_log` ISAMCursor (couchdb_events.isam).
- **Chaining**: Response params include partial request verbatim for linking.

## Backward Reconstruction & Merkle Verification

### In `inverse_transpiler.cpp2`
- **generateCppFromEvents(events, ir)**: Reconstructs Cpp2 from event sequence (open_orbit → stmts → close_orbit).
  - Parses events for structure (e.g., stmt_print → print("...")).
  - Integrates IR children for additional details.
  - Handles http_request/replication as comments with ports.
- **Merkle**: `computeMerkleRoot(code)` hashes reconstructed code; verifies against original from events[0].params or ir->merkle_root.
- **Unit Test**: `testBackwardReconstruction()`: Sample Cpp2 → mock events/IR → reconstruct → check equality & hash match.
- **SLSA Comments**:
  ```
  // open_orbit(merkle_verification)
  ... reconstruction code ...
  // close_orbit
  ```
- **Usage**: Called in `transpileInverse()` after event collection.

## Reactor Webbing CLI

### In `bootstrap_real.cpp`
- **CLI Mode**: `./bootstrap_real --reactor-webbing [workspace_path] [--verbose]`
  - Parses args: workspace defaults to ".".
  - Creates `Reactor`, calls `processWorkspace(verbose)`: finds .cpp2, generates chains (HTTP→repl→ISAM with ports), persists/verifies.
  - Reconstructs from first chain via `reconstructCpp2()`, verifies Merkle.
  - Outputs: "Reactor events webbed; Backward reconstruction verified"
- **Verbose**: Prints processing steps, chain counts, hashes.
- **Integration**: Uses portMap for events, mirrors Cpp2 ChainedCursor in C++.

## Full Data Flow Diagram (Mermaid)

```mermaid
graph TD
    A[Reactor.processWorkspace] --> B[Find .cpp2 files]
    B --> C[ForwardParser.parseCpp2Main]
    C --> D[SemanticAnalyzer.analyze & rewrite]
    D --> E[Generate OrbitEvents: open_orbit, stmts]
    E --> F[OpenAPI: logHTTPRequest/response<br/>RFC 9110 orbit]
    F --> G[CouchDB: logDaemonEvent replication/views<br/>stage3_couchdb_reactor]
    G --> H[WideScanner: port imputation<br/>ProtocolPortMap RFC comments]
    H --> I[ChainedCursor.addChain: HTTP → repl → ISAM<br/>Merkle proofs]
    I --> J[persistToCAS global_cas.isam]
    J --> K[Inverse: generateCppFromEvents<br/>Reconstruct Cpp2 + Merkle verify]
    K --> L[CLI Output: Success verified]
    L --> M[REACTOR_EVENT_FLOW.md: Full chain documented]

    style A fill:#f9f,stroke:#333
    style L fill:#bbf,stroke:#333
```

## Updated Key Files & Compile/Run

- **Reactor**: `src/main/cpp/bootstrap_transpiler.cpp2` (ChainedCursor, chainEvents)
- **Scanner**: `src/main/cpp/wide_scanner_fanout.cpp2` (portMap, imputePort)
- **OpenAPI**: `src/main/cpp/openapi_bootstrap_reactor.cpp2` (logHTTP*)
- **CouchDB**: `src/main/cpp2/stage3_couchdb_reactor.cpp2` (logDaemonEvent)
- **Inverse**: `src/main/cpp/inverse_transpiler.cpp2` (generateCppFromEvents, test)
- **CLI**: `bootstrap_real.cpp` (--reactor-webbing mode)
- **Output**: `global_cas.isam`, `couchdb_events.isam`, `inverse_reconstructed.cpp2`

### Compile & Run CLI
```bash
# Transpile components first
./bootstrap_real src/main/cpp/bootstrap_transpiler.cpp2 build/bootstrap_transpiler.cpp
g++ -std=c++17 -I src/main/cpp/trikeshed build/bootstrap_transpiler.cpp -o build/bootstrap_transpiler

# Run reactor_webbing
./bootstrap_real --reactor-webbing src --verbose  # Processes src/, verbose output
# Output: "Reactor events webbed; Backward reconstruction verified"

# Test full chain
g++ -std=c++17 test_couchdb_comprehensive.cpp -o test_comprehensive
./test_comprehensive  # Runs CLI, checks ISAM/diff/Merkle
```

The complete flow enables trustless, verifiable reactor event webbing from Cpp2 parse to backward Cpp2 reconstruction via chained ISAM events.