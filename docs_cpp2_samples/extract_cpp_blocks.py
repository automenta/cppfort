#!/usr/bin/env python3
"""
Extract fenced code blocks labelled as "``` cpp" from docs/cpp2/*.md
and write them into docs_cpp2_samples/<source>-<n>.cpp2
"""
import re
from pathlib import Path

DOCS_DIR = Path('docs/cpp2')
OUT_DIR = Path('docs_cpp2_samples')
OUT_DIR.mkdir(exist_ok=True)

pattern = re.compile(r'```\s*cpp(?:[^\n]*)\n(.*?)\n```', re.S)

count = 0
for md in DOCS_DIR.glob('*.md'):
    text = md.read_text(encoding='utf-8')
    for i, m in enumerate(pattern.finditer(text), start=1):
        code = m.group(1)
        out_file = OUT_DIR / f"{md.stem}-{i}.cpp2"
        out_file.write_text(code, encoding='utf-8')
        print(f"Wrote {out_file}")
        count += 1

print(f"Extracted {count} code blocks from {DOCS_DIR}")
