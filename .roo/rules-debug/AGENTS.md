# Project Debug Rules (Non-Obvious Only)
- HRM logs only in hrm_daemon.log (not stdout); tail -f for continuous epics/loss.
- XACML tests fail silently without "apikey_12345" in subject.api_key; no error, just deny without output.
- MLIR lowering: Verify gen_dialect target in ninja (builds cpp2_dialect.h); mismatches cause IR gen failures without warnings.
- OrganBuffer overflow evicts oldest (maxlen=100); debug Git diffs via buffer[-1].raw_compressed.decode().
- Stage1 hybrid parsing: Cpp1 fallback skips orbits; debug with std::cerr in compile_cpp2_to_cpp (timing/evidence summary).
- No breakpoints in transpiled C++ (build/); debug Cpp2 source directly or use -Og in ninja selfhost_basic.
- Daemon metrics: localhost:8080/epics (count), /loss (avg); silent if server not started (--daemon flag).
- Evidence collector: hierarchical_evidence_collector in wide scanner; dump summary for token/delimiter counts on parse errors.