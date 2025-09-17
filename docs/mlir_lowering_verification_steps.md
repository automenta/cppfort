# 100 Steps for Verification and Recovery of C++ to MLIR Lowering Pipeline

This document outlines 100 detailed steps to verify the integrity of the C++ (cpp2) to MLIR lowering process in the project. Each step includes:
- **Verification**: Action to check correctness.
- **Recovery**: Steps to fix if verification fails.

The pipeline assumes: cpp2 parsing → AST → MLIR high-level dialect (e.g., custom CCEK) → transforms → LLVM dialect → codegen. Based on MLIR structure in mlir/ and cpp2 sources.

## Steps 1-10: Environment and Setup Verification/Recovery

1. **Verify MLIR installation**: Run `mlir-tblgen --version` in terminal. Expected: MLIR 18+ with CCEK dialect support.  
   **Recovery**: Install via `brew install llvm` (macOS) or build from source if missing dialects.

2. **Check cppfront/cpp2 compiler**: Compile a simple cpp2 file (e.g., `echo 'main() { }' > test.cpp2; cppfront test.cpp2`. Expected: No errors, generates C++.  
   **Recovery**: Update cppfront to latest; verify PATH includes bin/.

3. **Verify build.ninja**: Run `ninja -f src/main/cpp2/build.ninja mlir-lowering`. Expected: Builds without errors.  
   **Recovery**: Regenerate ninja with meson or fix deps in build.ninja.

4. **Check MLIR dialect registration**: Inspect `mlir/lib/Dialect/CCEKDialect.cpp` for `registerCCEKDialect()`. Expected: Called in `mlir/tools/ccek-opt/main.cpp`.  
   **Recovery**: Add missing register call; rebuild mlir/.

5. **Verify tblgen ops**: Run `mlir-tblgen -gen-op-decls mlir/include/ccek/Dialect/CCEKOps.td > check.txt`; diff with existing headers. Expected: Match.  
   **Recovery**: Update .td file; rerun tblgen in build.

6. **Test MLIR tools**: Run `ccek-opt --help`. Expected: Lists CCEK passes.  
   **Recovery**: Ensure mlir/tools/ccek-opt is built; add to PATH.

7. **Verify project MLIR path**: Check `mlir/include/ccek/` exists with Dialect/ and Transforms/. Expected: Full structure.  
   **Recovery**: Git pull or recreate dirs from template.

8. **Check Ninja MLIR build**: `ninja mlir.ninja` (if separate). Expected: Generates .so dialects.  
   **Recovery**: Add MLIR rules to build.ninja; no shell scripts.

9. **Verify C++20 support**: Compile `g++-13 -std=c++20 test.cpp`. Expected: Success.  
   **Recovery**: Install g++-13 via brew; set CXX= g++-13.

10. **Baseline hash check**: Compute SHA256 of key files (e.g., `shasum mlir/lib/Transforms/Lowering.cpp`). Expected: Matches committed Merkle root.  
    **Recovery**: Revert to last known good commit; rebuild.

## Steps 11-25: C++ (cpp2) Parsing and AST Generation Verification/Recovery

11. **Parse simple function**: Input `func() { }` to cppfront. Expected: AST with function node.  
    **Recovery**: Check cppfront logs; update grammar if syntax error.

12. **Verify cpp2 keywords**: Parse `main() : i32 = { return 0; }`. Expected: Typed AST.  
    **Recovery**: Ensure cpp2 EBNF rules for types/literals.

13. **Check template parsing**: `template<T> func(T x) { }`. Expected: Template param in AST.  
    **Recovery**: Fix template lexer in cppfront source.

14. **Namespace verification**: `ns : namespace = { var : i32 = 0; }`. Expected: Scoped AST.  
    **Recovery**: Add namespace walker if missing.

15. **Operator parsing**: `a + b` in expr. Expected: Binary op node.  
    **Recovery**: Update operator precedence in parser.

16. **Lambda AST**: `[&](i32 x) { return x; }`. Expected: Closure node.  
    **Recovery**: Implement lambda lowering stub.

17. **Inspect statement**: `inspect x -> i32 = { is 0 = { }; }`. Expected: Pattern match nodes.  
    **Recovery**: Add inspect to AST builder.

18. **Range for loop**: `for i in 0 .. 10 do { }`. Expected: Range expr node.  
    **Recovery**: Parse range literals correctly.

19. **Contract verification**: `pre(x > 0) func(x) { }`. Expected: Contract attrs in AST.  
    **Recovery**: Attach contracts to function node.

20. **This param check**: `func(out this, i32 y) { }`. Expected: Special param kind.  
    **Recovery**: Handle 'this' in param parser.

21. **UFCS expr**: `x.add(1)`. Expected: Method call node.  
    **Recovery**: Distinguish UFCS from member access.

22. **Capture expr**: `x $`. Expected: Capture node.  
    **Recovery**: Add postfix $ handler.

23. **Alias decl**: `T : i32 == 0`. Expected: Alias node.  
    **Recovery**: Resolve aliases in semantic pass.

24. **Metafunc**: `@size(T)`. Expected: Meta call node.  
    **Recovery**: Parse @ prefix.

25. **Full file parse**: Parse orbit_scanner.cpp2. Expected: Complete AST dump matches expected.  
    **Recovery**: Incremental parse fixes; log errors.

## Steps 26-40: Lowering to MLIR High-Level Dialect Verification/Recovery

26. **AST to MLIR entry**: Run lowering on simple func AST. Expected: module with func.op.  
    **Recovery**: Fix AST walker in Lowering.cpp.

27. **Type lowering**: i32 → !ccek.i32. Expected: Typed MLIR ops.  
    **Recovery**: Map cpp2 types to CCEK dialect.

28. **Function lowering**: main() → func.func @main(). Expected: Signature match.  
    **Recovery**: Handle param kinds (in/out).

29. **Block lowering**: { stmt; } → bb in func. Expected: Sequential blocks.  
    **Recovery**: Insert terminators if missing.

30. **Return stmt**: return x; → mlir.return. Expected: Value prop.  
    **Recovery**: Track return types.

31. **If lowering**: if cond { } → scf.if. Expected: Conditional branch.  
    **Recovery**: Lower cond to bool.

32. **For range**: for i in range → scf.for. Expected: Induction var.  
    **Recovery**: Lower range bounds.

33. **While loop**: while cond { } → scf.while. Expected: Loop body/yield.  
    **Recovery**: Add condition op.

34. **Binary op**: + → ccek.add. Expected: Dialect op.  
    **Recovery**: Op builder for arith.

35. **Call lowering**: f(args) → call @f. Expected: Arg types.  
    **Recovery**: Resolve func refs.

36. **Template inst**: Instantiate <i32>. Expected: Specialized func.  
    **Recovery**: MLIR generics stub.

37. **Namespace**: Lower to module nest. Expected: Scoped ops.  
    **Recovery**: Prefix symbols.

38. **Contract lower**: pre → ccek.assume. Expected: Inserted guards.  
    **Recovery**: Lower to runtime checks.

39. **Lambda lower**: → func.func closure. Expected: Captured env.  
    **Recovery**: Allocate closure.

40. **Inspect lower**: → ccek.match. Expected: Pattern ops.  
    **Recovery**: Build case blocks.

## Steps 41-55: Dialect-Specific Ops Verification/Recovery (CCEK)

41. **CCEK op gen**: Tblgen CCEKOps.td. Expected: Op defs in headers.  
    **Recovery**: Fix .td syntax; rerun tblgen.

42. **Register dialect**: In PassManager. Expected: No undef dialect err.  
    **Recovery**: Add to MLIRContext.

43. **Suspend op**: coro.suspend → ccek.suspend. Expected: Coro integration.  
    **Recovery**: Pattern match in Lowering.

44. **Orbit scan op**: Lower orbit_scanner calls. Expected: ccek.scan.  
    **Recovery**: Define scan op in dialect.

45. **Merkle hash op**: SHA256 lower. Expected: ccek.hash.  
    **Recovery**: Intrinsic mapping.

46. **ISAM cursor op**: Append log. Expected: ccek.append.  
    **Recovery**: State machine for cursor.

47. **Reactor trans op**: SLSA attest. Expected: ccek.attest.  
    **Recovery**: Lower to verify call.

48. **CCEK meta lower**: Lazy coros. Expected: Suspend/resume points.  
    **Recovery**: Add CCEKMeta pass.

49. **Thread safety ops**: jthread → ccek.thread. Expected: Sync primitives.  
    **Recovery**: Lower std::jthread.

50. **UFCS in dialect**: .method → ccek.method_call. Expected: No fallback.  
    **Recovery**: Builder for UFCS.

51. **Capture lower**: $ → ccek.capture. Expected: Ref semantics.  
    **Recovery**: Env slot alloc.

52. **Range op**: ..< → ccek.range. Expected: Inclusive/excl.  
    **Recovery**: Bound checks.

53. **Alias resolve**: Lower to equiv types. Expected: No dup types.  
    **Recovery**: Type verifier pass.

54. **Metafunc lower**: @name → ccek.meta. Expected: Compile-time eval.  
    **Recovery**: Fold constants.

55. **Full dialect verify**: ccek-opt -verify-dialect input.mlir. Expected: Pass.  
    **Recovery**: Fix invalid ops.

## Steps 56-70: Transform Passes and Optimizations Verification/Recovery

56. **Apply Lowering pass**: ccek-opt -ccek-lower input.mlir. Expected: High-to-mid level.  
    **Recovery**: Debug pass in Lowering.cpp.

57. **CSE pass**: -cse. Expected: Dup ops removed.  
    **Recovery**: Ensure canonicalization.

58. **Loop unroll**: -loop-unroll. Expected: Small loops expanded.  
    **Recovery**: Tune unroll factor.

59. **Inliner**: -inline. Expected: Calls inlined.  
    **Recovery**: Threshold adjust.

60. **Dead code elim**: -dce. Expected: Unreach removed.  
    **Recovery**: Liveness analysis.

61. **Contract elim**: -contract-simplify. Expected: Proven contracts gone.  
    **Recovery**: Add solver.

62. **Coro transform**: -coro-lower. Expected: Stackless coros.  
    **Recovery**: Frame alloc fix.

63. **Orbit fuse**: Custom fuse pass. Expected: Scans fused.  
    **Recovery**: Pattern rewrite.

64. **Merkle inline**: Hash inlining. Expected: No external calls.  
    **Recovery**: Inline limits.

65. **ISAM compact**: -isam-compaction. Expected: Levels merged.  
    **Recovery**: Compactor impl.

66. **SLSA verify pass**: -slsa-check. Expected: Attests validated.  
    **Recovery**: Sig check.

67. **Type optimize**: -type-convert. Expected: i32 to i64 where needed.  
    **Recovery**: Cost model.

68. **Pass pipeline**: Define in main.cpp. Expected: Sequential apply.  
    **Recovery**: Order deps.

69. **Verify after each pass**: -verify-each. Expected: No invariants broken.  
    **Recovery**: Isolate failing pass.

70. **Perf benchmark**: Time passes on test.mlir. Expected: <1s per file.  
    **Recovery**: Profile hot ops.

## Steps 71-80: Lowering to LLVM Dialect and Codegen Verification/Recovery

71. **High-to-LLVM**: -convert-ccEK-to-llvm. Expected: llvm.func.  
    **Recovery**: Dialect conversion patterns.

72. **LLVM dialect verify**: -verify-llvm. Expected: Valid IR.  
    **Recovery**: Fix phi nodes.

73. **Codegen to object**: mlir-translate --mlir-to-llvmir. Expected: .ll file.  
    **Recovery**: Target triple set.

74. **Link with runtime**: clang llfile.ll -o exec. Expected: Links.  
    **Recovery**: Add MLIR runtime libs.

75. **C++ interop**: Lower mixed C++/MLIR. Expected: No ABI mismatch.  
    **Recovery**: Mangling fix.

76. **Backend target**: -O3 for x86_64. Expected: Optimized asm.  
    **Recovery**: Pass manager opts.

77. **Run generated binary**: ./exec. Expected: Matches C++ output.  
    **Recovery**: Debug with lldb.

78. **Vectorize check**: -vectorize. Expected: SIMD ops.  
    **Recovery**: Loop analysis.

79. **Full pipeline**: cpp2 → mlir → llvm → bin. Expected: End-to-end.  
    **Recovery**: Trace errors.

80. **Hash codegen**: SHA of binary. Expected: Reproducible.  
    **Recovery**: Deterministic flags.

## Steps 81-90: End-to-End Integration and Testing Verification/Recovery

81. **Unit test parse**: Run lit tests in mlir/test/. Expected: 100% pass.  
    **Recovery**: Add failing cases.

82. **Integration test**: Compile orbit_scanner.cpp2 via MLIR. Expected: Runs.  
    **Recovery**: Fix lowering bugs.

83. **Regression suite**: 190 tests from AGENTS.md. Expected: All pass.  
    **Recovery**: Isolate failures.

84. **Perf regression**: Benchmark before/after. Expected: No slowdown.  
    **Recovery**: Revert opts.

85. **Thread test**: Multi-thread lower. Expected: No races.  
    **Recovery**: Add locks.

86. **SLSA chain**: Verify Merkle from source to bin. Expected: Matches.  
    **Recovery**: Re-attest.

87. **API test**: Curl to reactor (8080). Expected: JSON resp.  
    **Recovery**: Restart server.

88. **Orbit scan test**: Run scanner. Expected: Detects changes.  
    **Recovery**: Fix poll.

89. **Full build verify**: ninja all. Expected: Clean build.  
    **Recovery**: Clean && rebuild.

90. **Docs check**: Verify steps in this file. Expected: All executable.  
    **Recovery**: Update based on runs.

## Steps 91-100: General Recovery Procedures and Error Handling

91. **Error logging**: Enable -debug in ccek-opt. Expected: Detailed errs.  
    **Recovery**: Parse logs for root cause.

92. **Backup AST**: Dump AST before lower. Expected: Serializable.  
    **Recovery**: Replay from dump.

93. **Incremental lower**: Lower per-file. Expected: Isolate issues.  
    **Recovery**: Modular passes.

94. **Version control**: Git diff before changes. Expected: Revertible.  
    **Recovery**: cherry-pick fixes.

95. **Dependency check**: Verify llvm/MLIR versions match. Expected: Compat.  
    **Recovery**: Pin versions in build.

96. **Sanitizers**: Build with -fsanitize=address. Expected: No leaks.  
    **Recovery**: Fix mem issues.

97. **Cross-compile test**: To arm64. Expected: Works.  
    **Recovery**: Target flags.

98. **CI integration**: Add to ninja phony ci. Expected: Automated.  
    **Recovery**: Scriptless CI.

99. **Final audit**: Review all steps 1-98. Expected: 100% green.  
    **Recovery**: Loop until pass.

100. **Document updates**: Commit this md with results. Expected: Versioned.  
     **Recovery**: PR for changes; ensure 100% production.