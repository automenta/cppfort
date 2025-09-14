# Project Documentation Rules (Non-Obvious Only)
- src/main/cpp2/ contains experimental modules (stages/orbits), but core compiler is stage1k.cpp2 (not obvious from dir name).
- HRM/ is ML training harness for Cpp2 artifacts (Git diffs + wiki), not build tool; dogfoods via continuous epics, not core syntax docs.
- tests/ minimal (only selfhost_basic.cpp2, cas_tests.cpp2); canonical examples in src/main/cpp2/noop_module_docs.cpp2 (outdated but referenced).
- MLIR resources in src/main/resources/ (cpp2_dialect.mlir for orbits); not in src/main/cpp2/ as expected.
- Evidence arrays [counts] in classes are for MLIR verification, not runtime (hidden in comments, no docs).
- XACML/SLSA patterns in tests/selfhost_basic.cpp2 are canonical for licensing/metadata; no separate docs folder for them.
- OrganBuffer in HRM/harness/train_hrm_cpp2.py assumes Git polling; wiki mixing 75/12.5/12.5 undocumented in README.
- Stage1 hybrid fallback for Cpp1 in cppfront_main.cpp2; no explicit docs, inferred from if(source.find(":=")).