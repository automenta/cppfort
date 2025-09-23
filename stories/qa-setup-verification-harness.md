# QA Story: Setup Verification Harness and verify-stage1 Target

Status: Draft

Story
As QA/CI,
I want a verification harness and ninja `verify-stage1` target,
so that Stage1 changes produce reproducible `build/regression_results.json`

Context Source

- PRD: [`docs/prd-stage1-regression-parity.md`](docs/prd-stage1-regression-parity.md:66)
- Architecture: [`docs/architecture.md`](docs/architecture.md:46)

Acceptance Criteria

- `parts/verification/build.ninja` exists and defines `verify-stage1` target that runs the harness.
- `scripts/ci_test_harness.sh` exists under `scripts/` and produces `build/regression_results.json`.
- `verify-stage1` runs lexer token-parity unit tests and a small regression harness subset.
- Outputs stored under `build/test-results/` and `build/regression_results.json`.
- CI invocation documented in PRD/architecture and linked from the story.

Dev Notes

- Compose existing ninja rules; do not invoke compilers/linkers directly from scripts.
- Harness accepts a test list, runs tests deterministically, and emits JSON deltas.
- Pin or record tool versions in harness logs to support deterministic runs.
- Capture token-sequence artifacts (for iterator parity) into `build/test-results/` for QA comparison.

Tasks

- [ ] Add `src/main/cpp2/stage1/parts/verification/build.ninja` with `verify-stage1` target.
- [ ] Add `scripts/ci_test_harness.sh` that executes verification steps and writes `build/regression_results.json`.
- [ ] Wire ninja target dependencies to relevant Stage1 parts (lexer, parser, emitter).
- [ ] Add minimal verification runner that captures iterator token sequences for selected Stage0 inputs.
- [ ] Ensure harness produces consistent JSON schema consumed by QA gates.
- [ ] Run locally, produce `build/test-results/` artifacts and verify JSON shape.
- [ ] Update PRD and `docs/architecture.md` with the new target and script references.

Definition of Done

- [ ] `verify-stage1` target runs and produces `build/regression_results.json` reproducibly.
- [ ] QA can consume artifacts for gating and traceability.
- [ ] Documentation updated and story linked in Epic 1.

Owner: QA/CI

Notes

- Follow [`docs/architecture.md`](docs/architecture.md:46) guidance for harness placement and ninja composition.
- Record tool versions used in harness logs for reproducibility.
