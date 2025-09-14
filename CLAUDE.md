# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Structure

Standard Maven/Gradle-style directory layout:
- `src/main/cpp2/` - Production cpp2 source files
- `src/main/resources/` - Headers, MLIR definitions, module interfaces
- `src/test/cpp2/` - Test cpp2 source files
- `src/test/resources/` - Test resources
- `target/gen/` - Generated cpp files and build artifacts
- `docs/` - Architecture documentation

## Build Commands

```bash
# Build default target
ninja

# Build all production executables
ninja all

# Build and run tests
ninja tests

# Clean build artifacts
ninja clean

# Build specific target
ninja <target_name>
```

## Architecture

### Compilation Pipeline
1. **cpp2 → cpp**: Transpilation via cppfront
2. **cpp → object**: C++23 compilation with module support
3. **object → executable**: Linking with pthread support

### Core Systems

**Orbit Parser**: Statistical parse tree navigation with Bayesian confidence tracking. Adjacency relationships drive coroutine fanout.

**Bridge System**: Stage transitions using deferred coroutine metadata in RowVec structures. Key-based injection for context propagation.

**CAS (Content-Addressable Storage)**: Hermetic compilation with content-addressed headers. Manifest-driven dependency resolution.

**MLIR Integration**: Dialect generation from cpp2, lowering passes to various targets.

**Stage Progression**:
- STAGE0: Basic parsing and tokenization
- STAGE1: Enhanced parsing with metaclasses
- STAGE2: MLIR lowering and optimization
- STAGE3: Code generation and linking
- STAGE4: Modal compilation and orbital dispatch

### Module System

C++23 modules with hermetic builds:
- Standard module compilation precedes all builds
- Module interfaces use `.cppm` extension
- Zero external dependencies enforced

## Development Notes

- One ninja file per module (current: main module)
- No shell scripts - all build logic in ninja
- Production compiler - no demos or sample code in main
- All generated files go to `target/gen/`

## Build Requirements

- **cppfront**: cpp2 transpiler (expected at `../cppfront/cppfront`)
- **g++-13**: GCC 13+ with C++23 module support
- **ninja**: Build system

Copyright 2025 James R. Northrup Jr. DBA - Credit to Herb Sutter for cppfront.