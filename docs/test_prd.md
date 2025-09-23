# Cppfort Transpiler PRD

## Overview
Self-hosting C++2 to C++ transpiler with MLIR integration.

## Critical Requirements

### 1. Fix Silent Code Deletion
- Current parser deletes unrecognized C++ code
- Implement PassthroughNode for preservation
- Priority: CRITICAL

### 2. Mixed-Mode Parsing
- Support C++ and cpp2 in same file
- Preserve formatting and comments
- Handle include directives

### 3. Template Support
- Basic template parsing
- Template instantiation
- Parameter preservation

### 4. Self-Hosting Capability
- Transpiler can compile itself
- Target: 50+ passing regression tests
- Bootstrap from Stage0 to Stage1

## Success Metrics
- 0 silent deletions
- 50+ regression test passes
- Self-hosting achieved