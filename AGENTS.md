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

    ### CCEK Metaclasses & MLIR SLSA3+ Integration
    - **CCEK Metaclasses**: Suspended continuations via CCEKMeta template (bool suspended, lambda/coroutine_handle continuation) for lazy handler graphs in orbits/reactors. Integrates with CCEQGraph nodes: suspend/resume on mid-orbit (e.g., yield in logOrbitEvent). C++20 coroutines (std::coroutine_handle) or C++11 lambda fallback; jthreads for async (detach in HTTP/replicate).
    - **MLIR SLSA3+ Bottleneck**: Export contracts in mlirExportOrbits to build/ccek_contract.mlir: SLSA3 attrs (slsa3_key), coroutine_key_factory op for CCEK Key access (create/verify keys/elements). Contract: Verify key match before emit (add contract_verified attr). Ties to ORC JIT: Load verified IR for factories.
    - **Kotlin Coroutines Bridge**: Multi-lang CCEK via JNI (stub /kotlin/CoroutineScope.kt: suspend fun orbitHandler). Log 'kotlin_bridge' in reactor.run() for cross-lang orbits. Build: kotlinc -include-runtime CoroutineScope.kt -o ccek_kotlin.jar; JNI call from C++.
    - **Test**: ninja ccek_test (runs demo_couchdb, verifies contract in logs: "SLSA3+ Key: ccek_key:...", metaclasses suspend/resume, jthread complete). Compile: g++ -std=c++20 stage3_couchdb_reactor.cpp -o demo_couchdb (httplib.h).

    ### Compile & Run
    ```bash
    g++ -std=c++20 stage3_couchdb_reactor.cpp httplib.h -o demo_couchdb  # Updated for C++20
    ./demo_couchdb  # Logs: CCEK Meta suspended/resumed, SLSA3 contract verified, jthread async
    ```

    Clean, minimal implementation. Frameworks as classes for reset.

    This guides agents: Follow strictly for error-free progress.

    ## Build and Test Commands
    - **Transpile**: cppfort src/**/*.cpp2 -o build/
    - **Build**: ninja (MLIR/LLVM lowering via build.ninja) — generates Mermaid report on compile (semantic/structural scans with taxonomic aliases).
    - **Test**: ninja selfhost_basic (or cas_tests; transpiles tests/*.cpp2, -Og link, self-host check)
    - **Linter**: g++-13 -std=c++20 -pedantic -Wextra build/*.cpp
    - **Mermaid Report**: On every compile, outputs `build/scan_report.mmd` (Mermaid MD) from parse events: Graphs semantic scans (orbit events keyed by Merkle from OrbitScanner captures like "open_orbit"), structural (AST deps via compiler_graph_transpiler), prevailing ontological taxonomic type aliases (IETF RFC-inspired, e.g., "RFC9110_HTTP" for protocol types). Visualize in VSCode Mermaid extension or online renderer.

    ### ORC-Based -O0g ELF Generation
    - **Purpose**: Before "orc" phase, generate unoptimized (-O0) ELF binaries with debug info (-g) using LLVM ORC JIT for deferred ops. Preserves raw orbit events and MLIR structures at -O0 for traceability; ORC enables lazy loading/JIT of lowered modules without optimization regressions. Ties to MLIR lowering: mlir_o0_emitter → ORC JIT → ELF output for self-hosting verification.
    - **ORC Integration**: Use ORC JIT (LLVM's dynamic compiler) to load MLIR-lowered IR as ELF sections. Ensures -O0g preserves semantic/structural scans (orbits, AST deps) for backward reconstruction; no temp files, direct to ELF.
    - **Commands**:
      - **MLIR Lower to ORC-IR**: `mlir-opt -o0-emit-ir build/*.mlir -o build/orc_ir.ll` (from mlir_o0_emitter.cpp2; preserves orbit ops as JIT entrypoints).
      - **ORC JIT to ELF**: `llc -O0 -relocation-model=pic build/orc_ir.ll -o build/orc_ir.s; g++ -O0 -g -c build/orc_ir.s -o build/orc_ir.o; ld -o build/orc_elf -r build/orc_ir.o` (links ORC JIT sections to ELF; -O0g for debug orbits).
      - **Ninja Rule**: Add to build.ninja: `rule ORC_ELF $out $in | mlir_o0_emitter $in -o $temp_ir; llc -O0 $temp_ir -o $s; g++ -O0 -g $s -o $out` (generates -O0g ELF per module; input: .mlir, output: .elf).
      - **Test**: `ninja orc_elf_test` (loads ELF via ORC JIT, verifies orbit events match scan_report.mmd; checks -O0 preservation: no optimized-away mid-orbits).

    - **Orbit Round-Trip Formats (.o, .a, .so)**: Enable full round-trip verification of orbit events through compilation/linking/JIT loading. Compile MLIR-lowered IR to object (.o), static archive (.a), or shared library (.so) at -O0g, then load via ORC JIT to confirm mid-orbit chains and semantic events (e.g., "open_orbit" → "persist_transition") survive without loss. Supports ReactorTransition attestation: JIT-loaded modules re-emit scans for CCEK chain validation. Ensures idempotent self-hosting (pin format Merkle roots); taxonomic aliases (e.g., "ORC_O0G_OBJECT") preserved in symbols.
      - **Build Commands**:
        - **Object (.o)**: `g++ -O0 -g -c build/orc_ir.s -o build/orbit_module.o` (single module; preserves debug orbits).
        - **Static Archive (.a)**: `ar rcs build/orbit_lib.a build/orbit_module.o` (archives multiple .o; for static linking in reactor).
        - **Shared Library (.so)**: `g++ -O0 -g -shared -fPIC build/orbit_module.o -o build/orbit_module.so` (dynamic lib; ORC loads for lazy JIT).
      - **Round-Trip Verification**: Load via ORC JIT: `llvm-orc-jit-link build/orbit_module.o -o loaded_module; ./verify_orbits loaded_module` (compares loaded symbols/events to scan_report.mmd; checks mid-orbit chains match). Ninja rule: `rule ORC_ROUNDTRIP $out $in | orc-jit-link $in -o $temp; verify_orbits $temp -match scan_report.mmd` (input: .o/.a/.so, output: verified ELF; flags: --slsa-attest for ReactorTransition).
      - **Test**: `ninja orc_roundtrip_test` (builds .o/.a/.so from MLIR, JIT-loads each, verifies 100% orbit preservation: e.g., "mid_orbit_scan" events re-emitted identically; no -O0 loss in chains). Ensures traceability: objdump -t build/orbit_module.o | grep orbit (shows unoptimized symbols).
      - **AGENTS.md Tie-In**: Round-trip formats bridge MLIR lowering to "orc" phase: JIT .so for deferred reactor ops (e.g., load orbit functions lazily → SLSA attest → commit to ISAM). Pin Merkle roots per format (e.g., "ORC_O0G_SO_MERKLE"); update taxonomic aliases in events (e.g., "ORC_ROUNDTRIP_OBJECT"). Gap: Integrate ORC loading in CouchDBReactor::run() for dynamic module attestation (prioritize post-bootstrap).

    - **MLIR TableGen Dialect Round-Trip (.td <-> .o/.a/.so)**: Enable full round-trip verification of MLIR dialects through TableGen (.td) definitions, compilation to object formats (.o/.a/.so), and ORC JIT loading. Preserves orbit operations and semantic events in dialect definitions for runtime extension and validation. Supports dynamic schema evolution in the reactor by loading updated .so dialects. Ties to MLIR lowering: orbit IR → tblgen → formats → JIT re-emit for CCEK chain attestation.
      - **Generate .td from MLIR**: `mlir-tblgen -gen-op-decls -I build/mlir build/orbit_dialect.mlir -o build/ccek_dialect.td` (creates TableGen defs for orbit ops like "persist_transition"; input: MLIR with custom dialect attributes).
      - **Compile .td to C++**: `mlir-tblgen build/ccek_dialect.td -gen-op-defs -o build/ccek_ops.cpp` (generates C++ impl from .td for LLVM integration).
      - **Test**: `ninja mlir_tblgen_roundtrip_test` (generates .td from orbits, compiles to formats, loads via ORC, verifies op re-emission matches original MLIR; checks no loss in mid-orbit chains).

          - **Full Workflow (.td Generation → Formats → Verification)**: Complete round-trip from MLIR IR/orbits to TableGen (.td) → compile to .o/.a/.so → ORC JIT load → re-emit/verify events. Supports schema evolution: Update .td with new orbit kinds (e.g., "replication_transition" op), recompile formats, load in reactor for attested ops.
            - **.td from MLIR/Orbits**: `mlir-tblgen -gen-op-decls -I build/mlir orbit_dialect.mlir -o build/ccek_ops.td` (generates .td with ops like orbit_func from events; input: MLIR with orbit attributes).
            - **Compile .td to Formats**:
              - **.o**: `g++ -O0 -g -c build/ccek_ops.cpp -o build/ccek_module.o` (.td → .cpp via tblgen → object).
              - **.a**: `ar rcs build/ccek_lib.a build/ccek_module.o` (static archive for linking).
              - **.so**: `g++ -O0 -g -shared -fPIC build/ccek_module.o -o build/ccek_module.so` (shared for dynamic load).
            - **ORC Load & Verify**: `llvm-orc-jit-link build/ccek_module.so -o loaded_ops; ./verify_orbit_ops loaded_ops` (loads .so, re-emits ops like "mid_orbit_scan", compares Merkle to original IR; checks chain preservation). Ninja rule: `rule MLIR_TBLGEN_FORMAT $out $td_in | g++ -O0 $td_in -o $o; ar rcs $a $o; g++ -shared $o -o $so` (input: .td, output: formats; then ORC link with --slsa-attest).
            - **Test**: `ninja mlir_tblgen_format_test` (tblgen → formats → load .so → re-emit 100% orbits; verifies "persist_transition" op matches via mid-orbit scan). Traceability: `nm build/ccek_module.so | grep orbit_func` (unoptimized symbols preserved).
            - **Reactor Integration**: In CouchDBReactor::run(), load .so dialects dynamically (e.g., orcLoadFormat("ccek_module.so")) for runtime op appends (e.g., evolve "view_scan" from events). Supports ISAMCursor: Append new ops to schema during reactor loop.

              - **ISAM Persistence**: ISAMCursor::append persists loaded ops (e.g., 'replication_transition') to schemaLog (map: op_name → Merkle-attested verbatim) during dynamic .so loads. Triggers 'dialect_append' + mid-orbit events for schema evolution (SLSA attested). Stubbed with cout/map (real: CouchDB doc). Test: Run `./demo_couchdb` → check logs for "ISAM append: replication_transition" and "Schema log size after append: 1" (demo in main() verifies >0).

      - **AGENTS.md Tie-In**: MLIR TableGen round-trip extends ORC formats for dialect-level preservation: Generate .td from orbit events → compile/load .so in reactor for SLSA-attested op extension (e.g., add "conflict_resolution" during replication). Pin Merkle per .td (e.g., "CCEK_TD_MERKLE"); update events with taxonomic aliases (e.g., "MLIR_TBLGEN_SO"). Gap Closed: Full llvm::orc::LLJIT in reactor.run() for dynamic dialects (load .so/.mlir → execute key_factory post-ISAM, CCEK graph ties). Stubs fallback; real: cmake -DLLVM=ON. Test: ninja lljit_test (verifies JIT ops in schemaLog, size++).

    **Tip**: Transpile → MLIR lower → ORC ELF → test in one session; view ELF symbols (objdump -t build/orc_elf) for orbit traceability.
