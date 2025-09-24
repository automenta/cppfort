cpp2_from_docs converter
=========================

This small utility extracts `cpp2` fenced code blocks from `docs/cpp2/*.md` and
writes `.cpp2` snippets into `build/docs_cpp2/<docname>/snippet_N.cpp2`.

It will attempt to find a `cpp2g` (stage0) transpiler in the repo root or PATH and
invoke it to generate `.cpp` outputs next to each snippet. If `cpp2g` is not
available the script will emit a fallback `.cpp` which contains the original
cpp2 code as comments and a minimal `main()` so that the file is syntactically
valid C++.

Usage
-----

Run from the repository root:

```bash
python3 tools/cpp2_transpile_from_docs.py
```

Outputs
-------

- `build/docs_cpp2/<docname>/snippet_N.cpp2` - extracted cpp2 snippet
- `build/docs_cpp2/<docname>/snippet_N.cpp` - transpiled C++ or fallback

Notes
-----

- The script makes a best-effort to call `cpp2g`. If you have a custom
  transpiler binary, place it at the repo root named `cpp2g` or ensure `cpp2g`
  is in your PATH.
- This is intended as a convenience helper for documentation extraction and
  lightweight stage0 experimentation, not a full replacement of the project's
  build system (use `ninja` for production builds).
