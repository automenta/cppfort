# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Build System

This is a cppfront (cpp2) project using Ninja as the build system. The codebase appears to be an experimental C++ successor language implementation inspired by Herb Sutter's cppfront.

### Core Build Commands

```bash
# Transpile cpp2 to cpp and build
ninja

# Build specific targets (examples from build.ninja)
ninja build/simple_test
ninja build/mlir_demo
ninja build/hrm_demo

# Clean build artifacts
rm -rf build/
```

### Build Prerequisites

- **cppfront**: The cpp2 transpiler (expected at `../cppfront/cppfront` or in PATH)
- **g++-13**: GCC 13+ with C++23 module support
- **ninja**: Build system

## Architecture Overview

### Source Organization

The codebase consists of experimental cpp2 implementations exploring various advanced concepts:

1. **Content-Addressable Storage (CAS)**: Files prefixed with `cas_` implement a content-addressable storage system with IPFS-like capabilities
2. **MLIR Integration**: Multiple files explore MLIR dialect generation and lowering from cpp2
3. **Orbit System**: Parser and semantic analysis system with "orbit" concepts for token analysis
4. **Stage System**: Progressive compilation stages (stage0, stage1, stage1k, stage3)
5. **Test Suites**: Extensive cpp2 test cases from the cppfront project

### Key Components

- **src/**: Contains all cpp2 source files, including:
  - Parser orbit implementations for advanced parsing
  - MLIR dialect and lowering experiments
  - CAS (Content-Addressable Storage) implementations
  - Various pure2 and mixed cpp1/cpp2 test cases
- **include/**: Header files and MLIR dialect definitions
- **modules/**: C++23 module implementations (`.cppm` files)
- **tests/**: Test implementations including CAS tests
- **build/**: Generated cpp files and build artifacts (created by ninja)

### Build Process Flow

1. cpp2 files are transpiled to cpp using cppfront
2. C++23 modules are compiled with `-fmodules-ts`
3. Final linking produces executables

### Module System

The project uses C++23 modules with hermetic builds:
- Standard module (`std.gcm`) is compiled first
- Module files use `.cppm` extension
- Modules are compiled with `-fmodule-file` flags

## Development Workflow

When modifying cpp2 files:
1. Edit the `.cpp2` source file
2. Run `ninja` to transpile and compile
3. Generated `.cpp` files appear in `build/`
4. Executables are created in project root

When debugging transpilation issues:
- Check generated cpp files in `build/` directory
- The transpiler is located at `../cppfront/cppfront` or in PATH

## Content-Addressable Storage (CAS) System

The project includes a sophisticated CAS implementation:
- Header manifest at `include/cas_header_manifest.json`
- CAS-related source files handle content addressing similar to IPFS
- Supports hermetic compilation with content-addressed headers

## MLIR Integration

Multiple components explore MLIR integration:
- MLIR dialect definitions in `include/`
- Lowering passes from cpp2 to MLIR
- Orbit-based MLIR generation

Copyright 2025 James R. Northrup Jr. DBA - Credit to Herb Sutter for the inspirational cppfront project.
- code style is 1 ninja file max per module.  no shell scripts. {target/gen/},src/{main,test}/{resources,cpp2,...}/
- this project is a production compiler do not downsize anything, no demos, no hype, clinical project banter.