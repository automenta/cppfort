# Project Architecture Rules (Non-Obvious Only)
- Stages interdependent: stage1k.cpp2 core must precede stage2 orbits (no independent build); MLIR lowering (MLIRLoweringModule.cpp2) assumes stage1 evidence.
- Orbits stateless by design (orbit_protocol.cpp2); hidden caching in evidence_collector assumes no side-effects.
- HRM OrganBuffer forward-only: Git epics non-rollbackable (circular eviction); couples ML training to cpp2 changes without explicit hooks.
- XACML gates architectural enforcer: All test flows assume permit (apikey_12345); deny breaks self-host without error propagation.
- Evidence arrays [counts] required for MLIR verification (gen_dialect target); omitted causes lowering mismatches (no runtime error).
- Hybrid parsing couples Cpp1/Cpp2: Fallback in cppfront_main.cpp2 skips orbits for non-Cpp2, breaking MLIR orbit ops.
- Torch/MLX isomorph intentional: HRM train_hrm_cpp2.py exports to CoreML ANE (quant int8 latents); no separate backend.
- CAS/IPFS in cas_module.cpp2 assumes SLSA metadata in comments; missing sig fails distribution without warning.