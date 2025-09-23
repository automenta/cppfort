# Epic 1: Iterator Core - Brownfield Enhancement

## Epic Goal

Establish the foundational idiomatic iterator interface and invariants for Stage1 (cpp2) to enable deterministic token stream parity with Stage0, serving as the clean-room teaching mechanism for regression-driven transpiler improvements.

## Epic Description

### Existing System Context

- Current relevant functionality: Stage0 uses a segment-based tokenizer with shared syntax elements; Stage1 has modular parts for lexer/parser but lacks unified iterator for parity verification.
- Technology stack: C++20, ninja builds, existing regression harness in scripts/ci_test_harness.sh producing build/regression_results.json.
- Integration points: Iterator must interface with existing lexer parts (lexer_comments, lexer_ident, etc.) under src/main/cpp2/stage1/parts/ and transpiler.cpp2.

### Enhancement Details

- What's being added/changed: Idiomatic iterator API with token stream invariants; scaffolding for lexer adapters to ensure deterministic behavior matching Stage0.
- How it integrates: Extend existing Stage1 lexer/parser modules to consume/produce via iterator; wire into verification harness for regression runs.
- Success criteria: Iterator passes unit tests for token parity on Stage0 test inputs; verify-stage1 ninja target produces matching JSON deltas.

## Stories

1. **Story 1.1: Spec Iterator API + Invariants**  
   Document expected token streams for existing Stage0 tests; define iterator interface in docs/prd-stage1-regression-parity.md referencing core files like src/stage1/lexer/lexer.h and src/stage1/lexer/token_types.h.

2. **Story 1.2: Implement Iterator Scaffolding and Unit Tests**  
   Create iterator core with lexer adapters; add unit tests for token parity under src/main/cpp2/stage1/transpiler.cpp2.

## Compatibility Requirements

- [ ] Existing Stage1 lexer parts remain unchanged in behavior
- [ ] Ninja builds integrate seamlessly without new dependencies
- [ ] Regression harness outputs match prior JSON format
- [ ] No impact on current Stage0 functionality

## Risk Mitigation

- **Primary Risk:** Iterator semantics diverge from Stage0 tokenization leading to false parity.  
  **Mitigation:** Start with small, verifiable parity tests on simple inputs; iterate with JSON delta analysis.  
  **Rollback Plan:** Revert to pre-iterator lexer calls in transpiler.cpp2 if needed.

## Definition of Done

- [ ] Iterator API documented and committed to PRD
- [ ] Stories 1.1 and 1.2 completed with acceptance criteria met
- [ ] Existing Stage1 builds and tests pass unchanged
- [ ] Initial token parity verified on subset of Stage0 tests
- [ ] Integration with verification harness confirmed
- [ ] No regression in current transpiler functionality
