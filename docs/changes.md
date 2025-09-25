
# Changes Required to Lock Down Wheel Repeatability and Remove Python from Transpiler

## 1. `src/stage1/regression-tests/build.ninja`

### Current Relevant Sections
```ninja
# Variables
wheel = ../../../mcp-lcel-bridge/dist/lcel_mcp_bridge-0.1.0-py3-none-any.whl
stage1 = ../transpiler/stage1_transpiler
python = python3

# Rule: Process Cpp2 with CAS and Markdown handling
rule cpp2_cas_process
  command = $python cas_import_handler.py $in $out.cpp2_processed
  description = Process Cpp2 CAS imports and markdown $in

# Rule: Test with Enhanced LCEL Orchestration trap - transpile + trap failures
rule enhanced_lcel_test
  command = (../../../build/stage1_transpiler $in.cpp2 -o $in.cpp 2>&1 && g++ $in.cpp -o $in 2>&1 && ./$in > $out 2>&1) || $python enhanced_lcel_orchestration_trap.py $in $out
  description = Transpile, compile, run $in with LCEL trap on failure

# Rule: Evolution Iterator Trap - The Meta-Story Engine
rule evolution_iterator
  command = $python evolution_iterator_trap.py $in $out
  description = Evolution Iterator Trap - LCEL Meta-Story Evolution $in
  pool = evolution

# Rule: Evolve on failure (legacy)
rule mcp_evolve
  command = $python -m lcel_mcp_bridge.evolve --failure $in --iteration $iteration
  description = Evolve from failure $in
  pool = evolution
```

### Required Modifications

1. **Make Wheel Build Deterministic**
   - Add a fixed `SOURCE_DATE_EPOCH` environment variable to enforce reproducible timestamps.
   - Use `pip wheel` with `--no-build-isolation` and `--quiet` to avoid variability.

2. **Remove Python Dependency**
   - Delete the `python` variable definition.
   - Replace `$python` invocations with direct calls to the C++ binaries or placeholders for future C++ implementations.
   - Comment out or remove rules that rely on Python scripts (`cpp2_cas_process`, `enhanced_lcel_test`, `evolution_iterator`, `mcp_evolve`) and add `TODO` notes indicating where C++ equivalents should be added.

### Example Updated Sections
```ninja
# Variables
wheel = ../../../mcp-lcel-bridge/dist/lcel_mcp_bridge-0.1.0-py3-none-any.whl
stage1 = ../transpiler/stage1_transpiler
# Deterministic build: fixed timestamp for reproducibility
SOURCE_DATE_EPOCH = 1700000000  # Example epoch; set to a constant value

# Rule: Process Cpp2 with CAS and Markdown handling (TODO: replace with C++ implementation)
# rule cpp2_cas_process
#   command = cas_import_handler_cpp $in $out.cpp2_processed
#   description = Process Cpp2 CAS imports and markdown $in

# Rule: Test with Enhanced LCEL Orchestration trap (TODO: replace with C++ implementation)
# rule enhanced_lcel_test
#   command = (../../../build/stage1_transpiler $in.cpp2 -o $in.cpp && g++ $in.cpp -o $in && ./$in > $out) || enhanced_lcel_orchestration_trap_cpp $in $out
#   description = Transpile, compile, run $in with LCEL trap on failure

# Rule: Evolution Iterator Trap (TODO: replace with C++ implementation)
# rule evolution_iterator
#   command = evolution_iterator_cpp $in $out
#   description = Evolution Iterator Trap - LCEL Meta-Story Evolution $in
#   pool = evolution

# Rule: Evolve on failure (legacy) (TODO: replace with C++ implementation)
# rule mcp_evolve
#   command = mcp_evolve_cpp --failure $in --iteration $iteration
#   description = Evolve from failure $in
#   pool = evolution
```

## 2. `src/main/cpp2/stage1/transpiler.cpp2`

### Current Situation
The transpiler currently contains C++ parsing logic but does **not** invoke any Python code directly. However, the build system (`build.ninja`) still references Python scripts for auxiliary tasks.

### Action Required
- Ensure the transpiler source remains unchanged (no Python calls inside the C++ code).
- Add a comment at the top of the file indicating that the build system should no longer rely on Python for this component.

```cpp
// NOTE: The transpiler is now pure C++. Build scripts must not invoke Python.
// Any Python-based tooling (e.g., cas_import_handler.py) should be replaced
// with equivalent C++ implementations as part of the migration.
```

## 3. Documentation Updates

- Add the above changes to the project’s **CHANGELOG.md** (or create one if missing) to record the migration effort.
- Update any developer onboarding docs to reflect that the build no longer requires Python.

---

### Next Steps for Developers

1. **Apply the changes** to `src/stage1/regression-tests/build.ninja` as shown above.
2. **Implement C++ equivalents** for the commented-out Python rules (`cas_import_handler_cpp`, `enhanced_lcel_orchestration_trap_cpp`, `evolution_iterator_cpp`, `mcp_evolve_cpp`).
3. **Commit the updated `docs/changes.md`** and reference it in the project’s changelog.
4. **Run the build** to verify that the wheel is now deterministic and that no Python interpreter is required.

---

*These instructions are provided in a markdown file to comply with the current tool permissions. Developers can apply the changes manually or via a script as appropriate.*