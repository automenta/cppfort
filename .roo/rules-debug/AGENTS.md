# Project Debug Rules (Non-Obvious Only)

- HRM logs only in hrm_daemon.log (not stdout); tail -f for continuous epics/loss. (HRM/ partial, only tools/ dir)
- XACML tests fail silently without "apikey_12345" in subject.api_key; no error, just deny without output. (In tests/ like cas_tests.cpp2)
- MLIR lowering: Verify gen_dialect target in ninja (builds ccek_ops.h from ccek_dialect.td); mismatches cause IR gen failures without warnings.
- Evidence collector overflow evicts oldest (planned maxlen=100); debug Git diffs via wide scanner in orbit_scanner.cpp2.
- Partial hybrid parsing: Cpp2 (:=, ->) uses wide_scanner_combinators in mlir_channelized_scanner.cpp2; Cpp1 falls back (no orbits).
- No breakpoints in transpiled C++ (build/); debug Cpp2 source directly or use -Og in ninja (e.g., selfhost_basic.cpp2).
- Daemon metrics: localhost:8080/epics (count), /loss (avg); silent if server not started (--daemon flag in stage3_couchdb_reactor.cpp2).
- Hierarchical_evidence_collector in wide scanner (wide_scanner_fanout.cpp2); dump summary for token/delimiter counts on parse errors.