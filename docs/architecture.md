# CppFort LCEL and LangGraph Integration Architecture

This document outlines the architectural approach for enhancing CppFort with **LCEL and LangGraph Integration Architecture for Advanced Language Parser Development**. Its primary goal is to serve as the guiding architectural blueprint for AI-driven development of automated testing, error analysis, and continuous improvement capabilities while ensuring seamless integration with the existing transpiler system.

**Relationship to Existing Architecture:**
This document supplements existing project architecture by defining how AI-orchestrated testing and improvement components will integrate with current transpiler systems. Where conflicts arise between new and existing patterns, this document provides guidance on maintaining consistency while implementing cutting-edge automation enhancements.

## Existing Project Analysis

### Current Project State

- **Primary Purpose:** C++ transpiler (cppfront) for converting Cpp2 syntax to standard C++
- **Current Tech Stack:** C++, Cpp2, extensive regression testing infrastructure, emerging MCP integration
- **Architecture Style:** Transpiler with pattern-based parsing and error detection
- **Deployment Method:** Command-line tool with build system integration

### Available Documentation

- Comprehensive Cpp2 language documentation (expressions, functions, declarations, types, safety)
- Integration guides and welcome documentation
- Story-driven development documentation with MCP integration plans
- Regression test suite with 100+ test cases

### Identified Constraints

- Must maintain existing transpiler API compatibility
- Extensive regression test suite must continue to pass
- Pattern-based error detection system is already in place
- MCP server integration framework is partially implemented

## Change Log

| Change | Date | Version | Description | Author |
|--------|------|---------|-------------|--------|
| Initial Architecture | 2025-09-22 | v1.0 | LCEL/LangGraph integration architecture definition | BMad Master |

## Stage1 Modularization (Verification Integration)

Context:
The recent Sprint Change Proposal (see docs/changes/sprint-change-proposal-20250923.md:1) requires adding explicit verification integration for Stage1 so that Stage1 artifacts can provide "real evidence" (ci harness run + JSON deltas) before downstream stories proceed.

Required changes (high level):

- Add a formal "harness integration" responsibility to the Stage1 Modularization section:
  - Ensure each Stage1 part that produces build/test artifacts exposes a ninja subtarget to invoke the verification harness.
  - Introduce a top-level `parts/verification/` module that provides `ci_test_harness.sh` (or equivalent) and a `build.ninja` target `verify-stage1` which:
    - Runs stage0 forward pass where required.
    - Invokes the `ci_test_harness.sh` script to run the regression harness and emit `build/regression_results.json`.
    - Records pass/fail totals and JSON deltas used by the QA gate.
- Add guidance for where verification artifacts live:
  - `build/test-results/` for harness output
  - `build/regression_results.json` for summarized deltas (QA consumes this)
- Define gating rules:
  - Story-level gating: any Stage1 story that changes parsing/lexer/emitter must include a passing `verify-stage1` run (or a created task in the story that ensures the run completes and evidence is uploaded).
  - CI integration: ninja target `verify-stage1` must be invocable from the Stage1 parts ninja hierarchy and call the existing modular `build.ninja` rules rather than invoking compilers directly.
- Minimal implementation notes:
  - Prefer composing existing ninja rules (add a `parts/verification/build.ninja` that depends on relevant part targets).
  - `ci_test_harness.sh` should be added under `scripts/` or `src/main/cpp/` per repo conventions; reference to location must be added to PRD.
  - QA/SM/PO handoff: reference sprint change proposal for acceptance criteria (docs/changes/sprint-change-proposal-20250923.md:1).

Impact and timeline:

- Low disruption to code structure; adds orchestration targets and a small harness script.
- Target completion: 2025-09-30 (per sprint proposal) to unblock 001.002.
- Responsibility: Architect to update docs and ninja wiring; Dev to implement harness script and ninja target; QA to verify outputs and update gate.

Notes:

- Do not alter part internals unless necessary for harness outputs.
- Keep verification steps deterministic and log-rich to support QA reproducibility and trace diffs.
