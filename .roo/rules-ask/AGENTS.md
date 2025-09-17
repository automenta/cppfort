# Project Documentation Rules (Non-Obvious Only)

- src/main/cpp2/ contains experimental modules (stages/orbits), but core transpiler in bootstrap_transpiler.cpp2 (partial, not full stage1).
- HRM/ is planned ML training harness for Cpp2 artifacts (Git diffs + wiki), not build tool; dogfoods via continuous epics planned, not core syntax docs. (Only tools/ dir exists)
- tests/ has mixed files (20+ cpp/cpp2, e.g., bounty_criteria_test.cpp2, ccek_test.cpp2); canonical examples in src/main/cpp2/ (e.g., noop_module_docs.cpp2 outdated).
- MLIR resources in build/ (ccek_dialect.td for orbits); partial in src/main/cpp2/mlir_channelized_scanner.cpp2.
- Evidence arrays [counts] in classes are for MLIR verification, not runtime (hidden in comments, no docs).
- XACML/SLSA patterns in tests/cas_tests.cpp2 are canonical for licensing/metadata; no separate docs folder for them.
- Planned OrganBuffer in HRM/tools/ assumes Git polling; wiki mixing 75/12.5/12.5 undocumented in README.
- Partial hybrid fallback for Cpp1 in cppfront (inferred from source.find(\":=\")); no explicit docs.