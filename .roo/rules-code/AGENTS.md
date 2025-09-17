# Project Coding Rules (Non-Obvious Only)

- Always use IntegratedWideScanner from src/main/cpp2/orbit_scanner.cpp2 for evidence-driven parsing (hierarchical_evidence_collector required for orbits).
- Orbit management: open_orbit(ORBIT_FUNCTION) on "function:", close on "}"; mismatches cause silent parsing failures (in orbits.cpp2).
- Evidence arrays [counts] post-class (e.g., [1,1] for fields); ignored in transpile but essential for MLIR lowering verification (ccek_lowering_pass.cpp).
- Includes must use .h2 extensions (e.g., #include "trikeshed.h2"); .h triggers Cpp1 fallback in cppfront (partial).
- Hybrid parsing: Cpp2 (:=, ->) uses wide_scanner_combinators in wide_scanner_fanout.cpp2; Cpp1 falls back to basic parser (no orbits).
- XACML gates mandatory in tests: subject.add_attribute("api_key", {"apikey_12345"}); deny without exact match (e.g., cas_tests.cpp2).
- SLSA metadata in comments: origin/timestamp/sig format; required for CAS/IPFS integration in stage3_ipfs_integration.cpp2.
- Naming: `stageX_*` for modules (e.g., stage3_* in src/main/cpp2/), `orbit_*` for protocols; `wide_scanner_*` for combinators.
- No raw SQL; use isam_core in stage3_isam_cursor.cpp2 for persistence (LSM-tree only, no rollback).
- Git diffs fed to evidence collector in HRM/tools/ (planned zlib + Huffman); circular maxlen planned, evicts on overflow.