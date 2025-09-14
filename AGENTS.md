# AGENTS.md

This file provides guidance to agents when working with code in this repository.

## Build and Test Commands

- Cpp2 transpile: `cppfort src/**/*.cpp2 -o build/` (generates C++ for Ninja).
- Full build: `ninja` (after cppfort; uses build.ninja for MLIR/LLVM lowering).
- Run single test: `ninja selfhost_basic` (or `ninja cas_tests`; transpiles tests/*.cpp2, links at -Og, executes self-host check).
- No linter config; manual: `g++-13 -std=c++20 -pedantic -Wextra build/*.cpp`.

## Code Style Guidelines

- Cpp2 defs: Use `:=` for vars, `->` returns; orbits for scoped regions (e.g., open_orbit(ORBIT_FUNCTION) on "function", close on "}").
- Naming: Prefix stage modules `stageX_*` (e.g., stage1k.cpp2 core), orbits `orbit_*`, scanners `wide_scanner_*`.
- Evidence: Post-class arrays `[counts]` for field instances (e.g., `[1,1]` for field1/field2).
- Includes: .h2 headers (e.g., #include "trikeshed.h2"); hybrid fallback parsing for Cpp1 in stage1.
- Patterns: XACML gates in tests (permit/deny on api_key); SLSA metadata in comments (origin/timestamp/sig).

## Gotchas

- Tests require XACML stub permit (hardcoded "apikey_12345"); fail silently without.
- MLIR lowering: src/main/resources/cpp2_dialect.mlir for orbits; verify gen_dialect target.
