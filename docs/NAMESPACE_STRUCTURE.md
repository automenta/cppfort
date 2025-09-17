# Comprehensive Namespace Structure for CppFort

## Overview

The CppFort project uses a hierarchical namespace structure to organize code by functional layers and components. This structure follows the Betanet L0-L7 architecture with additional namespaces for core components, utilities, and testing.

## Namespace Hierarchy

### Root Namespace: `cppfort`

All code in the project is contained within the `cppfort` root namespace.

### Layer Namespaces (Following Betanet L0-L7)

- `cppfort::l0` - Media layer components
- `cppfort::l1` - Path/transport layer components
- `cppfort::l2` - HTX/Cryptography layer components
- `cppfort::l3` - Libp2p/DHT layer components
- `cppfort::l4` - Mixnet layer components
- `cppfort::l5` - Naming layer components
- `cppfort::l6` - Payments layer components
- `cppfort::l7` - Governance layer components

### Core Component Namespaces

- `cppfort::core` - Core reactor and scanning components
  - `cppfort::core::scanner` - Orbit scanning components
  - `cppfort::core::reactor` - Main reactor components
  - `cppfort::core::isam` - ISAM cursor and persistence
  - `cppfort::core::cceK` - CCEK coroutine components

### Utility Namespaces

- `cppfort::utils` - General utility functions
- `cppfort::crypto` - Cryptographic utilities
- `cppfort::encoding` - Encoding/decoding utilities
- `cppfort::hrm` - HRM (Hierarchical Resource Management) components

### REPL and Testing Namespaces

- `cppfort::repl` - REPL components
- `cppfort::rete` - RETE rule engine components
- `cppfort::tests` - Test utilities and harnesses

### MLIR Integration Namespaces

- `cppfort::mlir` - MLIR integration components
  - `cppfort::mlir::cceK` - CCEK dialect integration
  - `cppfort::mlir::lowering` - Lowering pass components

## Implementation Guidelines

1. All Cpp2 files should declare their namespace at the top
2. Use nested namespaces for hierarchical organization
3. Forward declarations should be in the appropriate namespace
4. Export declarations should specify the full namespace path
5. Cross-namespace references should use fully qualified names or appropriate using declarations

## Examples

### Layer Component (L5 Naming)
```cpp2
namespace cppfort::l5 {
    // Naming class and related functions
}
```

### Core Component (Orbit Scanner)
```cpp2
namespace cppfort::core::scanner {
    // Orbit scanning components
}
```

### Utility Component
```cpp2
namespace cppfort::utils {
    // Utility functions
}
```