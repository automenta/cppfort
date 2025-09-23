#!/usr/bin/env python3
"""Enforce repository rule: no mocks, no demos, no TODOs left in production code.

Exits with non-zero status if any offending patterns are found.
"""
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATTERNS = [
    re.compile(r"\bTODO\b", re.I),
    re.compile(r"\bTBD\b", re.I),
    re.compile(r"\bMOCK\b", re.I),
    re.compile(r"\bdemo\b", re.I),
    re.compile(r"#\s*MOCK", re.I),
]

EXCLUDE_DIRS = {"build", "venv", ".venv", "node_modules", ".git"}

def is_excluded(path: Path) -> bool:
    for part in path.parts:
        if part in EXCLUDE_DIRS:
            return True
    return False

def check_file(path: Path) -> list:
    findings = []
    try:
        text = path.read_text(errors="ignore")
    except Exception:
        return findings
    for pat in PATTERNS:
        for m in pat.finditer(text):
            # Compute line number
            lineno = text.count("\n", 0, m.start()) + 1
            snippet = text.splitlines()[lineno-1].strip()[:200]
            findings.append((path.relative_to(ROOT), lineno, pat.pattern, snippet))
    import os
    import re
    import sys
    import fnmatch

    # Patterns to search for (case-insensitive)
    re_patterns = [
        re.compile(r"\bTODO\b", re.I),
        re.compile(r"\bTBD\b", re.I),
        re.compile(r"\bMOCK\b", re.I),
        re.compile(r"\bdemo\b", re.I),
        re.compile(r"#\s*MOCK", re.I),
    ]

    # File suffixes to scan
    file_patterns = [
        ".py",
        ".cpp",
        ".hpp",
        ".h",
        ".md",
        ".txt",
        ".cpp2",
        ".json",
        ".yaml",
        ".yml",
        ".sh",
    ]

    exclude_dirs = {".git", "build", "node_modules", "venv", "env", "dist", "__pycache__"}

    # Whitelist file (one glob per line). Patterns are matched against relative path from repo root.
    WHITELIST_FILE = os.path.join(os.path.dirname(__file__), "no_mocks_whitelist.txt")

    def load_whitelist(root):
        patterns = []
        if os.path.exists(WHITELIST_FILE):
            try:
                with open(WHITELIST_FILE, "r", encoding="utf-8") as f:
                    for ln in f:
                        ln = ln.strip()
                        if not ln or ln.startswith("#"):
                            continue
                        patterns.append(ln)
            except Exception:
                pass
        return patterns

    def is_whitelisted(relpath, whitelist_patterns):
        for pat in whitelist_patterns:
            # use fnmatch for glob-like patterns
            if fnmatch.fnmatch(relpath, pat):
                return True
        return False

    def scan_repo(root):
        findings = []
        whitelist = load_whitelist(root)
        for dirpath, dirnames, filenames in os.walk(root):
            # skip excluded directories
            parts = set(dirpath.split(os.sep))
            if parts & exclude_dirs:
                continue
            for fn in filenames:
                if not any(fn.endswith(suffix) for suffix in file_patterns):
                    continue
                path = os.path.join(dirpath, fn)
                rel = os.path.relpath(path, root)
                if is_whitelisted(rel, whitelist):
                    continue
                try:
                    with open(path, "r", encoding="utf-8", errors="ignore") as f:
                        for i, line in enumerate(f, start=1):
                            for pat in re_patterns:
                                if pat.search(line):
                                    findings.append((path, i, pat.pattern, line.strip()))
                except Exception:
                    # ignore unreadable files
                    continue
        return findings

    def main():
        root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        findings = scan_repo(root)
        if findings:
            print("ERROR: Found disallowed patterns (TODO/MOCK/DEMO/TBD) in repository:\n")
            for path, lineno, pat, line in findings:
                print(f" - {os.path.relpath(path, root)}:{lineno} -> {pat} -> {line}")
            print("\nIf some of these are expected (e.g. docs, test artifacts), add a glob for them to tools/no_mocks_whitelist.txt and re-run this check.")
            sys.exit(2)
        else:
            print("OK: No TODO/MOCK/DEMO/TBD patterns found.")
            sys.exit(0)

    if __name__ == '__main__':
        main()
