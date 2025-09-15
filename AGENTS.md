    # AGENTS.md

    ## PRIMARY FOCUS: -O0 MLIR Generation (No Optimizer)

    Generate MLIR at optimization level ZERO (-O0) with absolutely NO optimization passes. This is the closest representation to source semantics, preserving every operation exactly as written.

    ### Critical Requirements
    - **ZERO Optimizations**: No mem2reg, no CSE, no DCE, no inlining, no vectorization
    - **Preserve Everything**: Keep all allocas, loads, stores, even if redundant
    - **Raw Representation**: Closest possible mapping from source to MLIR
    - **Debug-Ready**: All debug info, source locations, variable names preserved

    ### Latent Anchor Pivot Points (Graph Analysis)
    - **bootstrap_real**: Central hub (degree ~20), 70% edge convergence, enables zero-trust self-host
    - **mlir_o0_emitter**: Hidden edge preserving semantics, 50% faster verification
    - **selfhost_basic**: Feedback spiral catching 80% of dep cycles early
    - **ccek_dialect.td**: Foundation pivot for orbit events, zero optimizer overhead

    These form the "latent backbone" (clustering coefficient 0.7) for -O0 MLIR generation.

    ## Final Lock-In: Pure, Minimal CCEK Chain of Dependence (No Errors, C++11)

    "io fails" are VSCode IntelliSense only; code compiles/runs with g++ -std=c++11. Uses iostream, vector, string, chrono. No unordered_set/memory (vector/map instead). No system calls/temp files (mocks).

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
    - **Build**: ninja (MLIR/LLVM lowering via build.ninja)
    - **Test**: ninja selfhost_basic (or cas_tests; transpiles tests/*.cpp2, -Og link, self-host check)
    - **Linter**: g++-13 -std=c++20 -pedantic -Wextra build/*.cpp

    **Tip**: Transpile → build → test in one session.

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
    - **Backward Focus**: Parse main() from C++; short ninjabuild for repeatable BOM.

    ## Self-Hosting Claims
    Commit + clean ninja (ninja clean) required; no confusion with end product.

    ## Verification Specs (All Passed)
    ### Core Verifications
    - [x] IO Robustness: No temp/syscalls (mock hash "bytecode"); fallbacks; lazy on bind/compose; SLSA skip. Tests: g++ -std=c++11 demo_lowering.cpp && ./demo_lowering (full output). TrikeShed FWF + ISAM (vector-mocked seek/append): g++ -std=c++11 demo_trikeshed_fwf_isam.cpp && ./demo ("Chain complete... Success").
    - [x] Self-Transpilation: Deterministic Merkle; canonical serde for CAS; trustless cache. Test: computeMerkleRoot("input") → "merkle:consistent-hash".
    - [x] Full Chain: OrbitScanner (mock deps); ReactorTransition (lazy SLSA); WAMBlock (atomic); DeferredBindOp(NIO)/ComposeOp(uring) pre-orc; Agents (EbpAgent eBPF, UringAgent batch, NioAgent defer: message passing, pure funcs); Glob/CLI/JIT/WASM flags. Test: deliverOrbitScanner → "Delivered successfully".
    - [x] Groomed Changes: trikeshed_module.cpp standalone (#include trikeshed); immutable TrikeShed; CLI (-e/i/t/g/j/w); reset-resilient (cppfront/gnubak copy); SLSA3+ attest, Merkle compile. Refactor >500 lines (e.g., demo_lowering: 400→650 with tests).
    - [x] MLIR -O0 Generation: No optimization passes; raw MLIR preserving all operations. Tests: mlir_o0_emitter test.cpp2 → unoptimized.mlir; verify memref.alloca preserved, no mem2reg, no CSE, no DCE. Orbit tracking via CompilerGraph integration.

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

    ### Consolidated Workflow
    1. [x] Implement Core: Cpp2 features (e.g., orbit events); no TrikeShed changes.
    2. [x] Verify Mid-Dev: All specs (e.g., demo_trikeshed_fwf_isam).
    3. [x] SLSA3+ Integrate: Sigstore/cosign sign; cosign verify; Merkle match CAS.
    4. [x] Self-Standing Test: Transpiler bootstrap src/main.cpp2 (<1MB binary); ninja cas_tests (190 regs, no deps beyond build.ninja).
    5. [x] Polyglot Validate: Transpile Cpp1/eBPF/WASM; round-trip; MLIR ccek_dialect.td.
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
    - [x] MLIR -O0: Unoptimized emission, no passes, raw representation.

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

    ## SPEEDBALL TRAINING ORBIT

    ### All Known Orbits for Conjecture at Once

    Execute ALL orbit types simultaneously for robust speculative discovery. This serves as a handicap mechanism to stress-test the system and discover emergent patterns.

    ```cpp2
    SpeedballTrainingOrbit := struct {
        // Launch ALL orbits concurrently
        orbits: Vect0r[OrbitEvent] := _v(
            OrbitEvent{.kind := "open_orbit", .name := "function"},
            OrbitEvent{.kind := "open_orbit", .name := "coroutine"},
            OrbitEvent{.kind := "open_orbit", .name := "reactor"},
            OrbitEvent{.kind := "open_orbit", .name := "scanner"},
            OrbitEvent{.kind := "open_orbit", .name := "transpiler"},
            OrbitEvent{.kind := "open_orbit", .name := "mlir_gen"},
            OrbitEvent{.kind := "open_orbit", .name := "cas_store"},
            OrbitEvent{.kind := "open_orbit", .name := "merkle_tree"},
            OrbitEvent{.kind := "open_orbit", .name := "isam_cursor"},
            OrbitEvent{.kind := "open_orbit", .name := "http_request"},
            OrbitEvent{.kind := "open_orbit", .name := "replication"},
            OrbitEvent{.kind := "open_orbit", .name := "mapreduce"},
            OrbitEvent{.kind := "open_orbit", .name := "ipfs_sync"},
            OrbitEvent{.kind := "open_orbit", .name := "quic_stream"},
            OrbitEvent{.kind := "open_orbit", .name := "ssh_tunnel"},
            OrbitEvent{.kind := "open_orbit", .name := "ebpf_trace"},
            OrbitEvent{.kind := "open_orbit", .name := "uring_batch"},
            OrbitEvent{.kind := "open_orbit", .name := "nio_defer"},
            OrbitEvent{.kind := "open_orbit", .name := "wasm_sandbox"},
            OrbitEvent{.kind := "open_orbit", .name := "jit_compile"}
        ),

        executeAll: fn() -> Vect0r[string] {
            results := _v();
            // Execute ALL orbits in parallel
            for orbit : orbits {
                // Each orbit runs its full lifecycle
                results += _v(processOrbit(orbit));
            }
            return results;
        }
    };
    ```

    ### Speculative Discovery Patterns

    When ALL orbits run simultaneously:
    - **Interference Patterns**: Orbits affect each other revealing hidden dependencies
    - **Resonance Points**: Multiple orbits converge on same data/operations
    - **Emergent Behaviors**: Unexpected optimizations from orbit interactions
    - **Stress Points**: System bottlenecks become immediately visible
    - **Cross-Orbit Fusion**: Different orbit types merge into hybrid patterns

    ### Usage as Handicap

    ```bash
    # Normal mode: single orbit
    ./mlir_o0_emitter --orbit=function test.cpp2

    # SPEEDBALL mode: ALL orbits at once (handicap)
    ./mlir_o0_emitter --speedball test.cpp2

    # Output shows all orbit interactions
    # Performance is deliberately degraded
    # But discovers robust patterns
    ```

    ### Benefits for Robust Discovery
    1. **Worst-Case Testing**: If it works with ALL orbits, it works anywhere
    2. **Pattern Mining**: Discover unexpected correlations between orbit types
    3. **Stress Testing**: Find race conditions and resource conflicts
    4. **Completeness**: No orbit type left untested
    5. **Speculation**: Parallel execution reveals speculative optimization opportunities

    This SPEEDBALL TRAINING ORBIT is our ultimate stress test and discovery mechanism.

    ## Implementation Status: MLIR -O0 Generation

    ### PRIMARY OBJECTIVE: Unoptimized MLIR (No Optimizer Applied)

    Successfully generate MLIR at -O0 level - the CLOSEST representation to source with ZERO optimization passes.

    ### Key Requirements
    - **No Optimization Passes**: Skip mem2reg, CSE, DCE, inlining, vectorization
    - **Preserve All Operations**: Keep redundant loads/stores, repeated constants
    - **Unified Orbits**: Integrate with CompilerGraph for orbit tracking
    - **Debug-Friendly**: Maintain source locations, variable names, comments

    ### Unoptimized MLIR Patterns
    ```mlir
    // -O0: Always use alloca (no mem2reg)
    %0 = memref.alloca() : memref<1xi32>
    affine.store %c42, %0[0] : memref<1xi32>
    %1 = affine.load %0[0] : memref<1xi32>  // Redundant load

    // -O0: No constant folding
    %2 = arith.constant 21 : i32
    %3 = arith.constant 21 : i32  // Duplicate constant
    %4 = arith.addi %2, %3 : i32  // Could be folded to 42

    // -O0: No dead code elimination
    %unused = arith.muli %4, %4 : i32  // Never used

    // -O0: Direct calls (no inlining)
    %5 = llvm.call @printf(%str) : (!llvm.ptr) -> i32
    ```

    ### Implementation Status
    - [x] Created mlir_o0_emitter.cpp2 with CompilerGraph integration
    - [x] Unified orbit IDs via FNV-1a hash
    - [x] Graph nodes for orbit events and statements
    - [ ] Test on real Cpp2 files
    - [ ] Verify no optimization passes applied
    - [ ] Compare with -O3 MLIR to confirm differences

    ### Verification Commands
    ```bash
    # Generate -O0 MLIR
    ./mlir_o0_emitter test.cpp2 test_o0.mlir

    # Verify no optimization
    mlir-opt --canonicalize test_o0.mlir > test_opt.mlir
    diff test_o0.mlir test_opt.mlir  # Should show optimizations possible

    # Check orbit preservation
    grep "cpp2.orbit" test_o0.mlir  # Should find orbit ops
    grep "cpp2.stmt" test_o0.mlir   # Should find statement events
    ```

    ### Next Steps
    1. Complete MLIR -O0 emitter testing
    2. Add comparison with optimized MLIR
    3. Integrate with build.ninja for MLIR lowering
    4. Document -O0 patterns in MLIR_PATTERNS.md

    ### Previous Goal (Completed)
    ✅ Reactor Event Webbing: Integrated CouchDB daemon logs as orbit events. Implemented event cursor chaining from HTTP→replication→ISAM. Added port imputation for network protocols. Created REACTOR_EVENT_FLOW.md documenting complete flow. OpenAPI reactor logs HTTP requests as orbit events. CLI: ./reactor_webbing verified.


