#!/usr/bin/env python3
"""
Extract `cpp2` fenced code blocks from markdown files in `docs/cpp2/` and
write `.cpp2` snippets to `build/docs_cpp2/<docname>/snippet_N.cpp2`.

If a local `cpp2g` (stage0) transpiler is available in the repo root or PATH,
the script will attempt to invoke it to produce a `.cpp` output for each
snippet. If not available, a fallback `.cpp` is emitted that includes the
original cpp2 snippet as a comment and a small note header.

Usage: python3 tools/cpp2_transpile_from_docs.py

Produces: build/docs_cpp2/<docname>/snippet_N.{cpp2,cpp}
"""
import re
import os
import sys
from pathlib import Path
import subprocess
from typing import Optional

ROOT = Path(__file__).resolve().parents[1]
DOCS_GLOB = ROOT / 'docs' / 'cpp2' / '*.md'
OUT_ROOT = ROOT / 'build' / 'docs_cpp2'

CODE_FENCE_RE = re.compile(r"```\s*(?:cpp2|cpp2lang|cpp\+2|cpp)(?:[^\n]*)\n(.*?)\n```", re.DOTALL | re.IGNORECASE)


def find_cpp2g():
    # Check for ./cpp2g or repo-root cpp2g, then fallback to PATH
    candidates = [ROOT / 'cpp2g', Path.cwd() / 'cpp2g']
    for c in candidates:
        if c.exists() and os.access(c, os.X_OK):
            return str(c)
    # fallback to PATH lookup
    from shutil import which
    p = which('cpp2g')
    return p


def write_fallback_cpp(out_cpp: Path, snippet: str, docname: str, index: int):
    header = f"// Fallback C++ output for {docname} snippet {index}\n// Original cpp2 snippet included below as comments.\n\n"
    header += "#include <iostream>\n#include <string>\n\nusing namespace std;\n\n"
    header += "int main() {\n    cout << \"(This is a fallback build - original cpp2 code preserved as comments)\" << endl;\n    return 0;\n}\n\n"
    comment_block = '\n'.join('// ' + line for line in snippet.splitlines())
    content = header + '\n// --- original cpp2 snippet start ---\n' + comment_block + '\n// --- original cpp2 snippet end ---\n'
    out_cpp.parent.mkdir(parents=True, exist_ok=True)
    out_cpp.write_text(content, encoding='utf-8')


def try_transpile_with_cpp2g(cpp2g_path: str, in_file: Path, out_file: Path) -> bool:
    # Try common invocation patterns. We will try: `cpp2g <in> -o <out>` and
    # `cpp2g <in> > <out>` (shell redirect) if needed.
    try:
        # First try: cpp2g <in> -o <out>
        p = subprocess.run([cpp2g_path, str(in_file), '-o', str(out_file)], capture_output=True, text=True, timeout=30)
        if p.returncode == 0 and out_file.exists():
            return True
        # Second try: cpp2g <in> and capture stdout
        p2 = subprocess.run([cpp2g_path, str(in_file)], capture_output=True, text=True, timeout=30)
        if p2.returncode == 0 and p2.stdout.strip():
            out_file.write_text(p2.stdout, encoding='utf-8')
            return True
        print(f"cpp2g failed for {in_file} (rc={p.returncode}). stderr:\n{p.stderr}\n---\nstdout:\n{p.stdout}")
        return False
    except Exception as e:
        print(f"error invoking cpp2g: {e}")
        return False


def process_markdown(md_path: Path, cpp2g_path: Optional[str]):
    text = md_path.read_text(encoding='utf-8')
    matches = CODE_FENCE_RE.findall(text)
    if not matches:
        print(f"No cpp2 blocks found in {md_path.name}")
        return 0
    docname = md_path.stem
    out_dir = OUT_ROOT / docname
    out_dir.mkdir(parents=True, exist_ok=True)
    count = 0
    for i, snippet in enumerate(matches, start=1):
        count += 1
        cpp2_file = out_dir / f"snippet_{i}.cpp2"
        cpp2_file.write_text(snippet, encoding='utf-8')
        print(f"Wrote {cpp2_file}")

        out_cpp = out_dir / f"snippet_{i}.cpp"
        if cpp2g_path:
            ok = try_transpile_with_cpp2g(cpp2g_path, cpp2_file, out_cpp)
            if ok:
                print(f"Transpiled {cpp2_file} -> {out_cpp} using {cpp2g_path}")
                continue
            else:
                print(f"Transpile failed for {cpp2_file}, writing fallback C++")
        write_fallback_cpp(out_cpp, snippet, docname, i)
        print(f"Wrote fallback {out_cpp}")

    return count


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    cpp2g = find_cpp2g()
    if cpp2g:
        print(f"Found cpp2g at: {cpp2g}")
    else:
        print("No cpp2g found in repo or PATH; will emit fallback C++ files.")

    md_files = sorted(Path(ROOT / 'docs' / 'cpp2').glob('*.md'))
    total = 0
    for md in md_files:
        n = process_markdown(md, cpp2g)
        total += n
    print(f"Processed {len(md_files)} markdown files, extracted {total} cpp2 snippets.")


if __name__ == '__main__':
    main()
