# Build Ninja Modifications – Wheel Repeatability & Python Removal

The following changes should be applied to **src/stage1/regression-tests/build.ninja** to achieve deterministic wheel builds and eliminate Python dependencies from the build process.

## 1. Add Deterministic Build Environment

```ninja
# Variables
wheel = ../../../mcp-lcel-bridge/dist/lcel_mcp_bridge-0.1.0-py3-none-any.whl
stage1 = ../transpiler/stage1_transpiler

# Enforce reproducible timestamps for wheel creation
# (Set a fixed epoch; adjust as needed for your release process)
SOURCE_DATE_EPOCH = 1700000000
```

## 2. Remove Python Variable

```ninja
# python = python3   # <-- Removed – no longer needed
```

## 3. Comment Out / Replace Python‑Based Rules

```ninja
# -----------------------------------------------------------------
# NOTE: The following rules previously invoked Python scripts.
# They are now commented out pending C++ replacements.
# -----------------------------------------------------------------

# Rule: Process Cpp2 with CAS and Markdown handling
# rule cpp2_cas_process
#   command = cas_import_handler_cpp $in $out.cpp2_processed
#   description = Process Cpp2 CAS imports and markdown $in

# Rule: Test with Enhanced LCEL Orchestration trap
# rule enhanced_lcel_test
#   command = (../../../build/stage1_transpiler $in.cpp2 -o $in.cpp && \
#              g++ $in.cpp -o $in && ./$in > $out) || \
#              enhanced_lcel_orchestration_trap_cpp $in $out
#   description = Transpile, compile, run $in with LCEL trap on failure

# Rule: Evolution Iterator Trap
# rule evolution_iterator
#   command = evolution_iterator_cpp $in $out
#   description = Evolution Iterator Trap - LCEL Meta-Story Evolution $in
#   pool = evolution

# Rule: Evolve on failure (legacy)
# rule mcp_evolve
#   command = mcp_evolve_cpp --failure $in --iteration $iteration
#   description = Evolve from failure $in
#   pool = evolution
```

## 4. Add TODO Comments for Future C++ Implementations

```ninja
# TODO: Implement `cas_import_handler_cpp` to replace cas_import_handler.py
# TODO: Implement `enhanced_lcel_orchestration_trap_cpp` to replace enhanced_lcel_orchestration_trap.py
# TODO: Implement `evolution_iterator_cpp` to replace evolution_iterator_trap.py
# TODO: Implement `mcp_evolve_cpp` to replace the Python mcp_evolve command
```

## 5. Summary

- **Deterministic Wheel:** By fixing `SOURCE_DATE_EPOCH`, wheel builds become repeatable across environments.
- **Python Removal:** All `$python` references are removed; placeholders for C++ equivalents are added with clear `TODO` markers.
- **Documentation:** These changes are recorded in `docs/changes.md` and this supplemental file for developer reference.

Developers should apply the above modifications directly to `src/stage1/regression-tests/build.ninja` and implement the corresponding C++ tools referenced in the TODOs.

--- 

*This file is provided as documentation only, respecting the current tool permissions which allow editing of markdown files.* 