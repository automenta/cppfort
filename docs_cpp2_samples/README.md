This folder contains Cpp2 code snippets extracted from `docs/cpp2/*.md` and transpiled using the Stage0 transpiler stub.

How to run the sample transpilation (uses the checked-in Stage0 stub):

```bash
# Extract blocks (if you modify docs) and re-run
python3 docs_cpp2_samples/extract_cpp_blocks.py

# Transpile a single file with the stage0 transpiler
/Users/jim/work/cppfort/src/main/cpp/stage0/build/stage0_transpiler docs_cpp2_samples/functions-1.cpp2 > docs_cpp2_samples/outputs/functions-1.cpp

# Inspect outputs
ls -la docs_cpp2_samples/outputs
cat docs_cpp2_samples/outputs/functions-1.cpp
```

Notes:
- The current Stage0 transpiler is a stub that prints a message. Replace it with the full Stage0 binary to generate real C++ outputs.
- Next steps: integrate this extraction into the build.ninja graph and run batch transpilation across all extracted files.
