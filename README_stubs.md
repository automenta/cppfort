# Temporary Stubs for Transpiled Cpp2 Normalization

This directory (`src/stubs/`) contains minimal header stubs to resolve compilation errors in generated C++ from the Cpp2 transpiler (`bootstrap_real`). These are temporary fixes to unblock the `bounty_test` build while the transpiler is improved. They do not provide full functionality—only enough to compile and link.

## Stubs Added

- **OrbitOps.h**: Declares `OrbitEvent` struct and `log_orbit` function for SLSA logging (used in reactor/scanner).
- **trikeshed.h2**: Basic types like `ByteBuffer` and `WideBuffer` for wide scanning modules.
- **types.h**: Aliases for `u8`, `u16`, `u32`, `u64` (common in crypto/encoding files).
- **json_stub.h**: Minimal `nlohmann::json` class with parse/dump stubs (for JSON in ticket/naming).
- **ccek_stub.h**: Empty `CCEKGraph`/`CCEKMeta` structs and `attestEvent` function (for reactor metaclasses).

## Usage in Build

- Included via `-I src/stubs` in `g++`.
- Normalization script (`scripts/transpile_and_fix.sh`) auto-inserts `#include` for these where needed (e.g., if `nlohmann` or `u8` detected).
- Extra fixes in script: remove conflicting `unique_ptr`, stub reactor functions like `midOrbitProcessor`.

## Limitations / Proposals for Transpiler Fixes

- **Namespace Pollution**: Script removes `using namespace lX;` in test; transpiler should emit explicit includes or qualified names.
- **Cpp2 Artifacts**: `@struct` → `struct` conversion is basic; transpiler needs full lowering to valid C++.
- **Type Aliases**: `u8` etc. should be emitted as `using u8 = uint8_t;` in generated code.
- **Deps**: JSON (nlohmann) and CCEK are stubbed; real impl needs proper includes or modules.
- **Long-term**: Patch `bootstrap_real` to:
  - Emit correct `#include <string>` not `<std::string>`.
  - Lower namespaces properly (e.g., `namespace l4 { ... }`).
  - Generate type aliases upfront.
  - Avoid Markdown/HTML escapes in output.

Once transpiler is fixed, remove stubs and script hacks. Run `./scripts/transpile_and_fix.sh` to test.
