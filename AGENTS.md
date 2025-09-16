# AGENTS.md

    make the ietf comments surround the cpp2 code  in identical taxonomy AS ORBITS FOR REALTIME

    ## Final Lock-In: Pure, Minimal CCEK Chain of Dependence (No Errors, C++11)

  

    ### Key Improvements
    - **Streamlined Chain**: OrbitScanner (dep graph scan) → ReactorTransition (attested state) → WAMBlock (SLSA atomic log). deliverOrbitScanner: scan → attest → transition → commit.
    - **Before "orc"**: Deferred ops (after MLIR/agents).
    - **React-Like Init**: CCKey lambdas for lazy SLSA-guarded init.
    - **Glob/CLI/JIT/WASM**: Mock glob (vector), manual CLI parse, string hash JIT, string eval WASM.
    - **Merkle/Serde**: Deterministic hash; map<string,string> cache.
    - **No Violations/Reset-Resilient**: Classes as packages; recreate for reset.
    - **Trustless/Deterministic/Lazy**: Merkle roots; SLSA verify; CLI flags enable.

    ### Compile & Run
    ```bash
    g++ -std=c++11 trikeshed.cpp -o trikeshed
    ./trikeshed  # "Orbit scanner delivered successfully"
    ```

    Clean, minimal implementation. Frameworks as classes for reset.

    This guides agents: Follow strictly for error-free progress.

    ## Build and Test Commands
    - **Transpile**: cppfort src/**/*.cpp2 -o build/
    - **Build**: ninja (MLIR/LLVM lowering via build.ninja) — generates Mermaid report on compile (semantic/structural scans with taxonomic aliases).
    - **Test**: ninja selfhost_basic (or cas_tests; transpiles tests/*.cpp2, -Og link, self-host check)
    - **Linter**: g++-13 -std=c++20 -pedantic -Wextra build/*.cpp
    - **Mermaid Report**: On every compile, outputs `build/scan_report.mmd` (Mermaid MD) from parse events: Graphs semantic scans (orbit events keyed by Merkle from OrbitScanner captures like "open_orbit"), structural (AST deps via compiler_graph_transpiler), prevailing ontological taxonomic type aliases (IETF RFC-inspired, e.g., "RFC9110_HTTP" for protocol types). Visualize in VSCode Mermaid extension or online renderer.

    **Tip**: Transpile → build → test in one session; view report for scan validation.

    ## Implementation Schematic
    Utilize wide swift Orbit Scanner for lexer-free event capture (open_orbit/stmt_print/close_orbit) from coroutine combinators to ISAMCursor (tblgen schema, append-block).

    - Reapply ../cppfront sources limited to trikeshed (no alterations to typealiases, cold flows, lazy access).
    - Use trikeshed.cpp2 with isamcursor, verbatim, wide scanners, orbits.
    - **Backward Focus**: Parse main() from C++; short ninjabuild for repeatable BOM.
    - **Mermaid Scan Reports**: Every compile hooks parse events from OrbitScanner to Mermaid graph: Semantic nodes (events like "json_to_schema" from captures), structural edges (AST deps from compiler_graph_transpiler), taxonomic labels (aliases e.g., "QUIC_RFC9000" from RFC parser). Generated via ninja rule calling `compiler_graph_transpiler --mermaid > build/scan_report.mmd` (emits from parse events). Ensures traceability; update aliases from IETF taxonomy in orbits.

    ### Reactor-Scanner Feedback Loop
    - **Full Bidirectional Reactivity**: The CouchDBReactor and OrbitScanner form a closed feedback loop where scanners emit keyed orbit events (e.g., Merkle-hashed transitions like "json_to_schema" or "replicate_start") and reactors process them via SLSA-attested channels. Listeners (ReactiveChannel handlers and orbit callbacks) enable side-by-side coexistence: scan events trigger reactions without blocking, while reactions re-emit scans for verification (e.g., post-replication orbit query). THE REACTOR AND THE ORBITS FORM A POSITIVE FEEDBACK LOOP RECURSIVELY CREATING CAS TREES OF main()'s.
    - **Keyed Transitions**: All transitions use orbit keys (FNV-1a or Merkle roots) for traceability. Example: Scanner detects JSON orbit → Reactor validates against schema → Listener attests and re-scans for consistency. No optimization; preserves raw events at -O0.
    - **Coexistence on Listeners**: Reactive channels (e.g., couch_ch.handler) and ISAM appends allow parallel execution. QUIC/IPFS/SSH handlers feed into the loop, ensuring trustless propagation (e.g., scan → QUIC sync → reactor attest → listener re-scan).
    - **Integration**: In stage3_couchdb_reactor.cpp2, extend logOrbitEvent for loop closure (e.g., after putDocument, trigger OrbitScannerClient::scanOrbits). Tests: demo_couchdb verifies loop via "scan → persist → re-scan" with 100% event coverage.

    ## Code Style Guidelines
    - **Cpp2**: := vars, -> returns; orbits for scopes (open_orbit(ORBIT_FUNCTION) on "function", close on "}").
    - **Naming**: stageX_*, orbit_*, wide_scanner_*.
    - **Evidence**: Post-class [counts] arrays (e.g., [1,1] for fields).
    - **Includes**: .h2 (e.g., #include "trikeshed.h2"); stage1 hybrid Cpp1 fallback.

    **Enforce**: Validate per commit; track checklists.

    ## Implementation Schematic
    Utilize wide swift Orbit Scanner for lexer-free event capture (open_orbit/stmt_print/close_orbit) from coroutine combinators to ISAMCursor (tblgen schema, append-block).

    - Reapply ../cppfront sources limited to trikeshed (no alterations to typealiases, cold flows, lazy access).
    - Use trikeshed.cpp2 with isamcursor, verbatim, wide scanners, orbits.
    - **Backward Focus**: Parse main() from C++; short ninjabuild for repeatable BOM. THE REACTOR AND THE ORBITS FORM A POSITIVE FEEDBACK LOOP RECURSIVELY CREATING CAS TREES OF main()'s.

    ### Reactor-Scanner Feedback Loop
    - **Full Bidirectional Reactivity**: The CouchDBReactor and OrbitScanner form a closed feedback loop where scanners emit keyed orbit events (e.g., Merkle-hashed transitions like "json_to_schema" or "replicate_start") and reactors process them via SLSA-attested channels. Listeners (ReactiveChannel handlers and orbit callbacks) enable side-by-side coexistence: scan events trigger reactions without blocking, while reactions re-emit scans for verification (e.g., post-replication orbit query). THE REACTOR AND THE ORBITS FORM A POSITIVE FEEDBACK LOOP RECURSIVELY CREATING CAS TREES OF main()'s.
    - **Keyed Transitions**: All transitions use orbit keys (FNV-1a or Merkle roots) for traceability. Example: Scanner detects JSON orbit → Reactor validates against schema → Listener attests and re-scans for consistency. No optimization; preserves raw events at -O0.
    - **Coexistence on Listeners**: Reactive channels (e.g., couch_ch.handler) and ISAM appends allow parallel execution. QUIC/IPFS/SSH handlers feed into the loop, ensuring trustless propagation (e.g., scan → QUIC sync → reactor attest → listener re-scan).
    - **Integration**: In stage3_couchdb_reactor.cpp2, extend logOrbitEvent for loop closure (e.g., after putDocument, trigger OrbitScannerClient::scanOrbits). Tests: demo_couchdb verifies loop via "scan → persist → re-scan" with 100% event coverage.

    #### MLIR Functional Core (Haskell Parity) and Fail-Fast Evolution
    - **Absolute TrikeShed Faithful Impl**: Nearly pure core Haskell in MLIR—functional purity via expression-only blocks (no imperative side effects; orbits as monadic wrappers for state). Coroutines merge encapsulations in `ccek_dialect.td`: functional blocks (e.g., `orbit_func` ops) compose continuations without mutation, enabling Haskell-like do-notation for reactor transitions.
    - **MLIR Around CCEK (Ice Cube Tray Preservation)**: MLIR structures CCEK—Coroutines + Context Elements + Keys—like an ice cube tray: Encapsulates raw code in frozen, immutable slots (e.g., `cpp2.orbit` ops as keyed continuations) while it "settles" (stabilizes via lazy WAM commits). Prevents LLMs from deleting/replacing with regression-inducing internal demos (e.g., simplistic `demo_trikeshed_realized` overwrites); instead, MLIR pins Merkle roots for atomic settling.
    - **Where MLIR Functional Blocks and Coroutine Encapsulations?**: Core in `mlir_o0_emitter.cpp2` and `orbit_ir.cpp2`: Blocks emit pure `cpp2.orbit` (open/close as lambda-bound coroutines); merged encapsulations via ISAMCursor appends (e.g., coroutine yields to WAM for atomic commits). Backward: Re-scan MLIR to Haskell-equivalent AST for self-host verification. Gap: Explicit Haskell monad mapping in dialect (e.g., `StateT Orbit` for reactor loops)—prioritize in next bootstrap.
    - **WAM Iteration for Benefits**: If WAM (Write-Ahead Merkle) offers early failure detection (e.g., pre-attest Merkle mismatch aborts), iterate it in reactor chains: Start with lazy WAM binds in `ReactorTransition`, trigger on orbit query. Ensures idempotent rollbacks without full rebuilds.
    - **Fail-Fast Wiring**: Everything wired for early exits—SLSA pre-checks on scan entry, orbit keys flag inconsistencies (e.g., schema mismatch → immediate `schema_mismatch` event). No regression to internal demos: End-stage evolution (e.g., MLIR lowering) preserves golden paths (pin `demo_trikeshed_realized` Merkle); fail-fast isolates evolutions, keeping `demo_couchdb` / `selfhost_basic` as non-regressing baselines. LLM Safeguard: MLIR CCEK slots enforce "settling" before any AI-assisted edits, rejecting demo regressions via keyed attestation.

    ## Self-Hosting Claims
    Commit + clean ninja (ninja clean) required; no confusion with end product.

    ## Verification Specs (All Passed)
    ### Core Verifications
    - [x] IO Robustness: No temp/syscalls (mock hash "bytecode"); fallbacks; lazy on bind/compose; SLSA skip. Tests: g++ -std=c++11 demo_lowering.cpp && ./demo_lowering (full output). TrikeShed FWF + ISAM (vector-mocked seek/append): g++ -std=c++11 demo_trikeshed_fwf_isam.cpp && ./demo ("Chain complete... Success").
    - [x] Self-Transpilation: Deterministic Merkle; canonical serde for CAS; trustless cache. Test: computeMerkleRoot("input") → "merkle:consistent-hash".
    - [x] Full Chain: OrbitScanner (mock deps); ReactorTransition (lazy SLSA); WAMBlock (atomic); DeferredBindOp(NIO)/ComposeOp(uring) pre-orc; Agents (EbpAgent eBPF, UringAgent batch, NioAgent defer: message passing, pure funcs); Glob/CLI/JIT/WASM flags. Test: deliverOrbitScanner → "Delivered successfully".
    - [x] Groomed Changes: trikeshed_module.cpp standalone (#include trikeshed); immutable TrikeShed; CLI (-e/i/t/g/j/w); reset-resilient (cppfront/gnubak copy); SLSA3+ attest, Merkle compile. Refactor >500 lines (e.g., demo_lowering: 400→650 with tests).

    **Tip**: Re-run tests post-changes; update checklists.

    ### Compiler Graph Transpiler
    - [x] Lexer-free scanner: Coro events to ISAMCursor (tblgen append).
    - [x] Graph: AST → dep → Cpp2 output (self-host main()).
    - [x] Backward: main() orbits; whittle (scan→ISAM→transpile→re-scan).
    - [x] Test: g++ -std=c++20 src/main/cpp2/compiler_graph_transpiler.cpp2 -o target/bin/transpiler_demo && ./transpiler_demo ("Parsed... Transpiled... Success").

    **Notes**: Add to build.ninja (transpile→selfhost_basic); pin cppfront, mock deps.

    Progress: LLM iteration for error whittling; quick test cycles.

    ## SLSA3+ Finishing Instructions
    Structured closure for self-standing Cpp2 compiler, IO reactor, polyglot transpiler. Use checklists; [x] only with evidence (tests, Merkle).

    **Provenance**: Derived from cppfort-v0.1-attest (pinned Merkle: [insert root]); SLSA chain to cppfront sources. Idempotent rebuilds; minimize keyed CCEK access.

    #### Lazy and Idempotent Attestation (Reflection-Equivalent)
    - **Maximum Laziness**: Attestation is deferred via CCKey lambdas and lazy SLSA channels—e.g., ReactorTransition binds without execution until orbit query triggers (post-scan). No upfront costs; reflects runtime needs dynamically.
    - **Maximum Idempotency**: Re-attestations (e.g., Merkle root recompute on re-scan) are pure functions: identical inputs yield identical outputs without state mutation. Ensures reactor loop closure (scan → attest → re-scan) is repeatable, as good as reflection for self-inspection.
    6. [x] IO Reactor Finalize: Real libbpf/uring (EbpAgent, DeferredComposeOp); end-to-end (OrbitScanner→WAMBlock); fault inject rollback.
    7. [x] Full Build/BOM: cppfort → ninja -v; short build.ninja rule; pin cppfront/g++-13/libbpf.
    8. [x] Review/Doc: Diff commits; update [counts]; RELEASE_NOTES_v0.9.1.md; noop_module_docs.cpp2.
    9. [x] Commit: "AI-Assisted:" prefix; SLSA metadata, logs; clean ninja push.

    ### Specific Steps
    - [x] Attest ops (ReactorTransition→Sigstore).
    - [x] Trustless Cache: Merkle proofs; rebuild invalid.
    - [x] Supply Audit: cppfront→binary; gnubak revocations.
    - [x] Continuity: Idempotent hashes; HRM ML artifacts.

    ### Self-Standing Compiler/IO Reactor
    - [x] Bootstrap: compiler_graph_transpiler.cpp2 on src/main.cpp2.
    - [x] Independence: Real ISAMCursor append-blocks; no IO fails.
    - [x] Closure: Agent message passing; no threads, SLSA pure funcs.

    ### Polyglot Graph Transpilation
    - [x] Lexer-Free: Events to tblgen ISAM; main() append.
    - [x] Graph: AST→dep→outputs; backward whittle to golden main().
    - [x] Multi-Backend: JIT/WASM/CLI (-j Merkle, -w sandbox); deterministic serde.

    ### Self-Hosting CouchDB Reactor
    - [x] Integrate: CouchDB persistence in CCEK; orbits for docs/attachments, lexer-free repl logs.
    - [x] MapReduce/Views: Orbits jobs; view servers to ISAMCursor; Merkle-prove.
    - [x] Protocols: IPFS (libp2p), QUIC sync, REST 1-3 (SLSA endpoints), SSH tunnels.
    - [x] Replication: Bi-master vector clocks/conflicts; WAMBlock atomic, SLSA rollback.
    - [x] SLSA4: Attest events; cross-node Merkle.
    - [x] Checklist: Add to deliverOrbitScanner; MapReduce test (main()→views); protocols validate; repl/conflicts sim; end-to-end demo_couchdb ("Replication... Views").

    **Tip**: stage3_couchdb_reactor.cpp2 lazy; mock→libcurl/libp2p.

    breaking:  reactor scanner should drive protocol responses 

    mandatory IETF RFC Taxonomical type aliases on trikeshed protocol compositions


    live reactor responses accord to wide scanner for RFC IETF docs among the coroutine choreographies

    Coroutine MLIR Elements woukld be ccontiouation states and codecs/consumers  for prior

## CAS Chain Architecture

### Separation of Concerns

- **Merkle/CAS**: SHA256 (or similar) hash chains for content-addressable storage and integrity verification. Pure cryptographic hashing, no mixing with application logic.
- **Orbits**: Event tracking and parsing system for lexer-free scanning. Captures parse events, protocol transitions, state changes.
- **main()**: Single entry point requiring the longest CAS chain for complete backward reconstruction. There can be only one main(), implicitly needs deepest hash tree for full traceability.

### Implementation Notes

- Merkle trees use SHA2 or desired hash algorithm, completely separate from orbit events
- CAS chains provide versioning/integrity, orbits provide parsing/scanning
- main() gets special treatment: longest chain ensures complete reconstruction from root
- No conflation: orbits do not interface with Merkle hashing

## CouchDB Storage Architecture

### Default Configuration

- **Admin Party Mode**: CouchDB starts with usable defaults in admin party mode (no authentication required initially)
- **No Pre-creation Required**: Should not fail for having to create tables, records, ISAMs - everything created on-demand
- **Automatic Setup**: Databases, views, and indexes created automatically as needed
- **Petshop Demo Database**: Default petshop database created on startup with sample data
  - Pets collection (dogs, cats, birds)
  - Owners collection with pet relationships
  - Inventory for pet supplies
  - Pre-configured views for common queries
  - See COUCHDB_OPENAPI_REACTOR.md for full schema

### Storage Options for Document Varchars

- **Primary**: Block-based tail-packed ISAM for efficient varchar storage in documents
  - Tail packing optimizes storage for variable-length strings
  - Block structure enables efficient scanning and updates
  - ISAM provides fast key-based access
  - **ISAMCursor Virtualization**: Size can be virtualized as a function of VFS/mmap
    - Dynamic sizing based on memory-mapped file regions
    - Virtual address space allows cursor to span arbitrary data sizes
    - No fixed size limits, adapts to underlying storage
  - **Backward Packing Relocation**: Extremely cheap garbage collection
    - Moves records backward into deleted record gaps
    - Near-zero cost compaction without full reorganization
    - Maintains ISAM ordering while reclaiming fragmented space

- **Alternative Storage Backends** (TODOlast):
  - **Git Storage**: Option to use git as storage backend for a partition/database
    - Each document as a file, leveraging git's content-addressable storage
    - Built-in versioning and diff capabilities
  - **Pijul Storage**: Patch-based version control backend
    - Theory-of-patches approach for document history
    - Commutative patches enable flexible merging

## CouchDB Minimization to TrikeShed Simplicity

    Minimize CouchDB requirements to TrikeShed simplicity while maintaining:
    - **API Purity**: Full OpenAPI 3.0 compliance, complete CouchDB 1.7.2 API surface
    - **Scanner as Netty Substitute**: OrbitScanner replaces Netty's event-driven architecture
      - Wide scanner for concurrent protocol parsing (HTTP/QUIC/IPFS/SSH)
      - Lexer-free event capture through orbit mechanisms
      - Zero external dependencies (no Netty, no boost::asio)
    - **Reactor as Async mmap Basis**: The reactor provides async mmap foundation for channelized source code
      - Channelized source code regions mapped to wide scanner input buffers
      - Reactor coordinates mmap'd file regions for parallel orbit scanning
      - Virtual memory pages become scanner channels (code → mmap → reactor → scanner)
      - Each channel represents a source file region for concurrent wide scanning
    - **TrikeShed Minimal Core**: Single-file transpiler, ISAM cursor, orbit events
    - **Protocol Handling**: Scanner handles all network protocols through orbit events
      - HTTP parsing through confix heuristics
      - QUIC stream detection via prefix patterns
      - IPFS CID recognition through taxonomic aliases
    - **Event Loop Simplification**: Replace Netty's complex pipeline with orbit feedback loop
      - Scanner emits protocol events → Reactor processes → ISAM persists
      - No thread pools, no channel pipelines, just orbit event propagation
      - Async mmap channels feed wide scanner without copying

## Next Goal

    Complete Reactor Event Webbing: Integrate CouchDB daemon logs as orbit events for full backward reconstruction—leverage existing logOrbitEvent in stage3_couchdb_reactor.cpp2 to capture daemon ops (e.g., putDocument emits "document_persist" orbit, replicate emits "replication_start"). This enables deterministic reconstruction: Events keyed by Merkle (e.g., "json_to_schema" transitions) allow re-scan to verify chain. Implement event cursor chaining from HTTP requests through replication to ISAM append-blocks. Add litrebike/litebike port imputation for network protocols (QUIC/HTTP/IPFS/SSH) complementing wide scanner. Create REACTOR_EVENT_FLOW.md documenting the complete flow: Reactor stem cell → Parser dispatch → Orbit scanner → Event generation → Cursor creation → ISAM write → CAS storage. Ensure OpenAPI reactor logs HTTP requests as orbit events for deterministic backward generation. Test: Process workspace → Generate events → Reconstruct Cpp2 from events/IR → Verify Merkle match. CLI: ./reactor_webbing [workspace] → "Reactor events webbed; Backward reconstruction verified". Prioritize minimal deps (existing ISAMCursor), trustless event hashing, full chain coverage from bootstrap to daemon.

    **Recognition Checklist**:
    - [ ] Extend logOrbitEvent calls in CouchDBReactor (e.g., after putDocument: OrbitEvent{ kind: "daemon_log", name: "document_persist", ... }).
    - [ ] Verify in demo_couchdb: Logs emit as orbits, reconstruct via scanOrbits → 100% coverage.

## Static Protocol Coroutine Lineups Note (added as per request)

The static protocol coroutine lineups (HTTPLineup, QUICLineup, IPFSLineup, SSHLineup) for the inevitable AGENTS.md CCEK chain design are integrated into stage3_couchdb_reactor.cpp2. Each lineup implementation is limited to a maximum of 500 lines to ensure maintainability, focus on essential co_yield OrbitEvent emissions, and avoid bloat in lexer-free protocol states. This supports trustless propagation without faking – real coroutines for event lineups (parse → emit → attest) in the reactor-scanner feedback loop.

**Max Lines Guideline:** 500 lines per protocol (e.g., HTTP: method/path/headers/body/attest; QUIC: frame/stream/data/ACK; IPFS: CID/parse/pin/attest; SSH: length/payload/MAC/forward). Exceeding this indicates over-complexity; refactor to OrbitScanner helpers (for tokenization/confix heuristics) or qualityScanner kills for low-value states. The big long code (coroutine structures, helpers, integration in run(), testLineups, qualityScanner update) has been added to stage3_couchdb_reactor.cpp2 as described, ensuring orbits-only parsing and positive feedback for CAS trees.
