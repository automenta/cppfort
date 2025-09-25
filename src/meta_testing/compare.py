#!/usr/bin/env python3
"""
compare.py – Compute simple metrics and a diff between two agent responses.

Usage:
    python compare.py <response_A.txt> <response_B.txt>
Outputs a markdown report to stdout.
"""

import sys
import difflib
import re

def read_file(path):
    with open(path, 'r', encoding='utf-8') as f:
        return f.read()

def word_count(text):
    return len(re.findall(r'\w+', text))

def main():
    if len(sys.argv) != 3:
        print("Usage: compare.py <response_A.txt> <response_B.txt>", file=sys.stderr)
        sys.exit(1)

    a_path, b_path = sys.argv[1], sys.argv[2]
    a_text = read_file(a_path)
    b_text = read_file(b_path)

    # Basic numeric metrics
    metrics = {
        "Word count A": word_count(a_text),
        "Word count B": word_count(b_text),
        "Levenshtein similarity": difflib.SequenceMatcher(None, a_text, b_text).ratio(),
        "Contains error in A": any('error' in line.lower() for line in a_text.splitlines()),
        "Contains error in B": any('error' in line.lower() for line in b_text.splitlines()),
    }

    # Build markdown output
    out_lines = ["# A/B Test Report", "", "## Metrics"]
    for k, v in metrics.items():
        out_lines.append(f"- **{k}**: {v}")

    out_lines.extend(["", "## Diff", "```diff"])
    diff = difflib.unified_diff(
        a_text.splitlines(),
        b_text.splitlines(),
        fromfile='Variant_A',
        tofile='Variant_B',
        lineterm=''
    )
    out_lines.extend(diff)
    out_lines.append("```")
    sys.stdout.write("\n".join(out_lines))

if __name__ == "__main__":
    main()