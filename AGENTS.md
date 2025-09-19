# Stage1 Parser & Regression Plan

## Current Baseline
- Stage0 (C++): segment-based transpiler with tokenizer in `stage0::syntax`; emits forward declarations and includes fallback `#include <bits/stdc++.h>`.
- Stage1 (Cpp2): mirrors segment logic but still string-slices declarations and statements; relies on regex for rewrites.
- Regression harness: `scripts/ci_test_harness.sh` plus JSON report in `build/regression_results.json`; current results show 7 execution passes, 2 expected compile-fail tests, and 117 compile failures due to unsupported syntax/runtime macros.

## Immediate Objectives
1. **Tokenizer Parity** – Port `stage0::syntax::Tokenizer` to Stage1 so both stages consume identical token streams.
2. **Namespace Parsing** – Introduce `NamespaceDecl` nodes (recursive) to keep braces contained and enable inner parsing.
3. **Template & Macro Declarations** – Parse template heads (`<Args...: type>`, `type`, `_`) and whitelist `@struct`, `@union`, `i32`, `type` aliases. Emit C++ equivalents and inject `<cstdint>` when needed.
4. **Statement AST** – Replace `convert_statement_line` with concrete nodes (VarDecl, ForLoop, RangeFor, UnsafeBlock, UFCS rewrite) to eliminate string heuristics.
5. **Runtime Shim** – Provide minimal headers or inline replacements for cppfront macros (UFCS helpers, safety intrinsics) so regenerated C++ builds without full `cpp2util.h`.
6. **Regression Loop** – Re-run full suite after each stage, capturing deltas in `build/regression_results.json` and CI harness output.

## Medium-Term Targets
- Contracts & Inspect: parse `requires`, `ensures`, `inspect` patterns; lower to C++ `if`/`switch` or asserts.
- String Interpolation: convert to `std::format`/ostringstream once expression tree is available.
- Reverse Translation Parity: migrate regex reverse pass to shared AST so we can round-trip Stage1 output reliably.
- MLIR/Staged Lowering: expose AST/IR channel for eventual tblgen/MLIR stage (Stage2) with deterministic Merkle DAG checkpoints.

## Deliverables Checklist
- [ ] Shared tokenizer/AST core (`Token`, `Parser`, `Node` hierarchy) living under `stage0::syntax` and imported by Stage1.
- [ ] Namespace-aware parser returning nested `TranslationUnit` tree.
- [ ] Macro + template translation layer (with header injection strategy).
- [ ] Updated regression harness run documenting pass/fail delta and expected compile-fail keepers.
- [ ] Documentation of DI hook for future MLIR lowering (Merklized artifact outline).

## Tooling Notes
- Build via `g++-13 -std=c++20` for both stage0 and stage1 binaries.
- Use `scripts/ci_test_harness.sh` for baseline/test comparisons; outputs stored in `build/test-results/` and JSON summary.
- Maintain logs of parser upgrades and regression improvements for eventual bounty verification.
