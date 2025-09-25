# TODO – Wheel Repeatability & Python Removal

## Objective
- Ensure deterministic wheel builds.
- Eliminate all Python dependencies from the build and transpiler pipeline.

## Completed Documentation
- **docs/changes.md** – High‑level description of required changes.
- **docs/build_ninja_modifications.md** – Detailed modifications for `src/stage1/regression-tests/build.ninja`.

## Pending Action Items
1. **Apply Build Ninja Changes**
   - Edit `src/stage1/regression-tests/build.ninja` according to the instructions in `docs/build_ninja_modifications.md`.
   - Add the `SOURCE_DATE_EPOCH` variable with a fixed timestamp.
   - Remove the `python` variable definition.
   - Comment out or replace the Python‑based rules (`cpp2_cas_process`, `enhanced_lcel_test`, `evolution_iterator`, `mcp_evolve`) with the provided placeholders and `TODO` comments.

2. **Implement C++ Replacements**
   - Create C++ equivalents for the following Python scripts:
     - `cas_import_handler_cpp` (replaces `cas_import_handler.py`)
     - `enhanced_lcel_orchestration_trap_cpp` (replaces `enhanced_lcel_orchestration_trap.py`)
     - `evolution_iterator_cpp` (replaces `evolution_iterator_trap.py`)
     - `mcp_evolve_cpp` (replaces the Python `mcp_evolve` command)
   - Ensure these binaries are built and referenced in the updated Ninja rules.

3. **Verify Deterministic Wheel Build**
   - Run the wheel build process and confirm that repeated builds produce identical artifacts (e.g., compare checksums).
   - Use the fixed `SOURCE_DATE_EPOCH` to guarantee reproducible timestamps.

4. **Update CI / Build Scripts**
   - Ensure any CI pipelines use the updated Ninja file.
   - Remove any `python` interpreter requirements from the CI configuration.

5. **Run Tests**
   - Execute the full test suite (`deno test -A` or the project's equivalent) to confirm no regressions.
   - Add new tests if needed to cover the new C++ implementations.

6. **Documentation**
   - Update the project’s `CHANGELOG.md` with a summary of these changes.
   - Ensure onboarding docs reflect that the build no longer requires Python.

## Acceptance Criteria
- Wheel builds are repeatable (identical hashes across builds on the same source).
- No Python scripts are invoked during the build or transpilation process.
- All tests pass.
- Documentation is up‑to‑date and clearly describes the migration.

--- 

*Developers should follow the steps above to finalize the migration.* 