# Project Architecture Rules (Non-Obvious Only)

- Stages interdependent: bootstrap_transpiler.cpp2 partial core precedes stage3 orbits (no independent build); MLIR lowering (ccek_lowering_pass.cpp) assumes evidence from wide scanner.
- Orbits partial stateless by design (orbits.cpp2); planned caching in evidence_collector assumes no side-effects.
- HRM planned OrganBuffer forward-only: Git epics non-rollbackable (circular eviction planned); couples ML training to cpp2 changes without explicit hooks. (HRM/ only tools/)
- XACML gates architectural enforcer: All test flows assume permit (apikey_12345); deny breaks self-host without error propagation (cas_tests.cpp2).
- Evidence arrays [counts] required for MLIR verification (gen_dialect target in ninja); omitted causes lowering mismatches (no runtime error).
- Hybrid parsing couples Cpp1/Cpp2: Fallback in cppfront skips orbits for non-Cpp2, breaking partial MLIR orbit ops.
- Torch/MLX isomorph planned: HRM/tools/ exports to CoreML ANE (quant int8 latents); no separate backend.
- CAS/IPFS in stage3_ipfs_integration.cpp2 assumes SLSA metadata in comments; missing sig fails distribution without warning.