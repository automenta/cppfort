# PRD: Stage1 → Stage0 Regression Parity (idiomatic iterator, clean-room)

## Objective

- Advance Stage1 (cpp2) along a disciplined, idiomatic iterator that teaches the transpiler via the regression harness to reach full parity with Stage0 tests/docs while strictly avoiding reuse of hsutter/cppfront source (clean-room).

## Scope

- Implement Stage1 iterator + modular parser/emitter improvements to pass the original Stage0 regression suite.
- Provide deterministic verification: [`build/regression_results.json`](build/regression_results.json:1) produced by a Stage1 verification target.
- Add harness/ninja wiring to Stage1 parts: [`src/main/cpp2/stage1/parts/verification/build.ninja`](src/main/cpp2/stage1/parts/verification/build.ninja:1).
- Do not copy or reference hsutter/cppfront source; all designs must be independently implemented and documented.

## Success metrics (must be measurable)

- Regression parity: 100% pass on the original Stage0 regression suite as recorded in [`build/regression_results.json`](build/regression_results.json:1).
- Repeatable CI: `ninja -C src/main/cpp2/stage1/parts/verification verify-stage1` produces the same JSON deltas within X% tolerance.
- Traceability: every change includes a verification run artifact in `build/test-results/`.

## High-level strategy (iteration loop)

1. Design: define the idiomatic iterator interface and invariants (token stream parity, deterministic lexer behavior).
2. Implement: modular Stage1 parts (lexer → parser → AST → emitter) following idiomatic iterator design.
3. Teach via regression: run verify-stage1, analyze JSON deltas, adjust iterator/transformations, repeat.
4. Harden & gate: add QA gate rules so any Stage1 change touching parsing/lexer/emitter requires a passing `verify-stage1` evidence artifact.

## Key deliverables

- Iterator design doc + API: add to docs (`docs/prd-stage1-regression-parity.md`) and reference core files: [`src/stage1/lexer/lexer.h`](src/stage1/lexer/lexer.h:1), [`src/stage1/lexer/token_types.h`](src/stage1/lexer/token_types.h:1), [`src/main/cpp2/stage1/transpiler.cpp2`](src/main/cpp2/stage1/transpiler.cpp2:1).
- Verification harness script: `ci_test_harness.sh` placed under `scripts/` and invoked by [`src/main/cpp2/stage1/parts/verification/build.ninja`](src/main/cpp2/stage1/parts/verification/build.ninja:1).
- Regression results aggregator: [`build/regression_results.json`](build/regression_results.json:1).
- Clean-room compliance checklist and audit log (record in PRD and merge requests).

## Epics & top-level stories (short)

- Epic 1 — Iterator Core
  - Story 1.1: Spec iterator API + invariants; document expected token streams for existing Stage0 tests.
  - Story 1.2: Implement iterator scaffolding and unit tests for token parity (`lexer` unit tests).
- Epic 2 — Parser/AST Parity
  - Story 2.1: Port Stage1 grammar pieces to use iterator API (namespace, templates, statements).
  - Story 2.2: Add AST-level tests mirroring Stage0 behavior (no shared code).
- Epic 3 — Verification & CI
  - Story 3.1: Add `parts/verification` ninja target and `ci_test_harness.sh`.
  - Story 3.2: Integrate `verify-stage1` into PR/check gating.
- Epic 4 — Regression Teaching Loops
  - Story 4.1: Run regression harness, produce JSON deltas, produce prioritized delta list.
  - Story 4.2: Iterate fixes by priority until pass target achieved.
- Epic 5 — Clean-room Audit & Documentation
  - Story 5.1: Produce explicit audit proving no source copied from hsutter/cppfront.
  - Story 5.2: Final PRD/trace artifacts commit.

## Acceptance criteria (per PR)

- Each Stage1 change touching parsing/lexer/emitter must include `verify-stage1` run output and pass/fail JSON (`build/regression_results.json`).
- All Stage0 regression test cases (original set) run to PASS when using Stage1 toolchain.
- Clean-room proof: audit file listing differences and sources of inspiration (no verbatim code).

## Constraints & non-functional rules

- No copying of hsutter/cppfront source files; implementation must be independent (documented).
- All builds must use existing ninja rules; no ad-hoc compiles (follow [`docs/architecture.md`](docs/architecture.md:1) harness guidance).
- Harness must be deterministic and produce JSON deltas usable by QA gates.

## Immediate next actions (owners)

- Architect: finalize iterator API doc and commit to `docs/prd-stage1-regression-parity.md`. Reference: [`docs/architecture.md`](docs/architecture.md:1).
- Dev: implement iterator scaffold and lexer adapters; update files under [`src/stage1/lexer/`](src/stage1/lexer/lexer.h:1).
- QA/CI: add `parts/verification` ninja target and `ci_test_harness.sh`; ensure `ninja verify-stage1` workflow emits [`build/regression_results.json`](build/regression_results.json:1).

## Timeline (recommended)

- Week 0 (design): iterator API + PRD commit
- Week 1–2 (impl): iterator scaffold + lexer parity tests
- Week 3 (parser): parser/AST parity pass for prioritized tests
- Week 4 (verification): harness + CI gating, iterative bugfixes
- Week 5 (stabilize): run full regression until parity or document gaps

## Risks & mitigations

- Risk: Divergence in semantics vs Stage0 → Mitigate: create small, verifiable parity tests and iterate quickly.
- Risk: Accidental license/shared-code issues → Mitigate: immediate clean-room audit and mandatory code review checklist.
- Risk: Non-deterministic test runs → Mitigate: increase logging in harness and pin tool versions in ninja targets.

## Artifacts to produce (clickable)

- PRD file: [`docs/prd-stage1-regression-parity.md`](docs/prd-stage1-regression-parity.md:1)
- Verification ninja target: [`src/main/cpp2/stage1/parts/verification/build.ninja`](src/main/cpp2/stage1/parts/verification/build.ninja:1)
- Harness script: [`scripts/ci_test_harness.sh`](scripts/ci_test_harness.sh:1)
- Regression results: [`build/regression_results.json`](build/regression_results.json:1)
- Key code refs: [`src/stage1/lexer/lexer.h`](src/stage1/lexer/lexer.h:1), [`src/stage1/lexer/token_types.h`](src/stage1/lexer/token_types.h:1), [`src/main/cpp2/stage1/transpiler.cpp2`](src/main/cpp2/stage1/transpiler.cpp2:1)

## Decision log (short)

- Use iterative regression-driven teaching loops rather than big-bang ports.
- Enforce clean-room via audit and PR checklist; any suspected reuse triggers mandatory remediation.

## Status update actions (for PM)

- Update project todo list to mark design complete and move to implementation once iterator API doc is merged.
- Require `verify-stage1` evidence on any parsing/lexer/emitter PRs.

## PRD finalization

- PRD committed as [`docs/prd-stage1-regression-parity.md`](docs/prd-stage1-regression-parity.md:1) with associated checklist and owners.
- All done — proceed to Architect task to draft iterator API doc and Dev to create `parts/verification` ninja target with harness.
