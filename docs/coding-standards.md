# Coding Standards for Cppfort Project

## Overview

This document establishes the coding and build standards for the Cppfort project, a Cpp2 transpiler and related tooling ecosystem. These standards ensure consistency, maintainability, and alignment with project goals of modular, reproducible builds without reliance on ad-hoc scripting.

Standards are enforced across all contributions. Violations will be addressed during code review.

## 1. Language and Syntax

### Primary Languages
- **Cpp2**: Primary implementation language for transpiler core (stage0, stage1, stage2).
- **C++20**: Generated output and runtime shims. Use modern C++ features where they enhance safety and expressiveness.
- **Python**: Strictly limited exception for AI/ML integration (see Section 5).

### Syntax Rules
- Follow Cpp2 syntax as defined in [docs/cpp2/](docs/cpp2/).
- Use consistent indentation: 4 spaces (no tabs).
- Line length: Maximum 100 characters.
- Braces: Always use braces for control structures, even single-line.
- Naming:
  - Variables/functions: `snake_case`.
  - Classes/structs: `PascalCase`.
  - Constants: `SCREAMING_SNAKE_CASE`.
  - Namespaces: `lowercase_with_underscores`.

### Includes and Dependencies
- Prefer forward declarations over full includes.
- Use `#include <bits/stdc++.h>` only in stage0 fallback; avoid in production code.
- Inject necessary headers (e.g., `cstdint`) via transpiler rules, not manual includes.

## 2. Build System

### Exclusive Use of Ninja
- **Ninja is the sole build tool**. All builds must use `ninja` targets.
- Dedicated build directory: All `build.ninja` files live in module-specific directories (e.g., `src/main/cpp2/stage1/parts/*/build.ninja`).
- No direct invocation of compilers, linkers, or other tools outside Ninja rules.
- Modular builds: Each part/module has its own `build.ninja` with dependencies on prior stages (e.g., stage0 forward pass).

### Build Rules
- Use checked-in `build.ninja` files; generate via project tooling only.
- Dependencies: Explicitly declare all inputs/outputs in Ninja rules.
- Compilation: `g++-13 -std=c++20 -I src/main/cpp -I src/main/cpp2/stage1`.
- No generated build files checked into version control.
- Cross-compilation: Support via Ninja variables (e.g., `CXX=g++-13`).

### Prohibited Practices
- No Makefile, CMake, or other build systems.
- No runtime generation of build files.
- All build logic must be declarative in `build.ninja`.

## 3. Scripting and Automation

### General Rule: No Ad-Hoc Scripting
- **Prohibited**: Bash, Perl, or any shell scripting for builds, testing, or deployment.
- **Prohibited**: Inline scripts in documentation or CI workflows.
- All automation must flow through checked-in Ninja rules or C++ binaries.
- Interactive debugging: Use MCP debug server only; no bespoke shell loops.

### Python Exception
- Python is permitted **exclusively** for integrating AI/ML components:
  - **LCEL (LangChain Expression Language)**: For chaining LLM operations in agents.
  - **LangChain Community**: For community-contributed chains and tools in regression/testing agents.
  - **LangGraph**: For graph-based workflows in MCP iterator and orchestrator.
- Usage constraints:
  - Isolate Python code in dedicated directories (e.g., `lcel_mcp_iterator/`).
  - No Python in core transpiler (stage0/stage1/stage2).
  - Dependencies: Manage via `pyproject.toml` or `requirements.txt` in Python subdirs only.
  - Integration: Python scripts must be invoked via Ninja rules (e.g., `python lcel_mcp_iterator/run_regression_test.py` as a Ninja phony target).
- Examples:
  - Regression harness: `lcel_mcp_iterator/run_regression_test.py` for LCEL-based test orchestration.
  - Agent workflows: LangGraph for MCP session management.

## 4. Modularization and Project Structure

### Directory Standards
- Core transpiler: `src/main/cpp2/` (stage-specific subdirs).
- Parts: `src/main/cpp2/stage1/parts/` with per-part `build.ninja`.
- Tests: `src/test/regression-tests/` with Ninja-driven execution.
- Documentation: `docs/` with Markdown only.
- Tools: `scripts/` for Ninja-compatible utilities (no shell).

### File Naming
- Cpp2 sources: `.cpp2`.
- Headers: `.h2` for Cpp2, `.h` for C++.
- Generated: Never check in; rebuild via Ninja.
- Config: `build.ninja` (no extensions).

### Version Control
- Git: Branching model - `main` for stable, feature branches for changes.
- Commits: Atomic, descriptive messages (e.g., "stage1: add ast_var_decl parser").
- No binaries or generated files in repo.

## 5. Testing and Validation

### Regression Harness
- Use `scripts/ci_test_harness.sh` (Ninja-wrapped) for full suite.
- Output: JSON deltas in `build/regression_results.json`.
- Targets: >50 passes, track compiles/fails.

### Unit Testing
- C++: Google Test via Ninja.
- Python (LCEL/LangGraph): Pytest in isolated subdirs.
- Coverage: Aim for 80%+ on new code.

### Validation
- Lint: `deno lint` for TypeScript (if used); custom Cpp2 linter via Ninja.
- Static analysis: Clang-Tidy via Ninja rules.
- Run all tests pre-commit.

## 6. Documentation

- Inline: Use Cpp2 comments (`//`) for complex logic.
- Files: Markdown in `docs/`, no wikis.
- Standards: This document; update via PR.
- API: Generate from code via transpiler hooks.

## 7. Contribution Guidelines

- PRs: Target `main`, include Ninja updates.
- Reviews: Check build standards, no scripting.
- Exceptions: Request Python additions via issue; justify LCEL/LangGraph need.

## Enforcement

- CI: Ninja-only builds; fail on scripting detection.
- Linting: Pre-commit hooks for standards.
- Audits: Quarterly review of Python usage.

Last Updated: 2025-09-23