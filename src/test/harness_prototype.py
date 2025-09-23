#!/usr/bin/env python3
"""
Prototype Regression Harness for Cppfort

This script parses .cpp2 test files for embedded directives:
- // RUN: <command> - Executes the command (e.g., transpile + compile + run)
- // CHECK: <pattern> - Expected output pattern (regex)

For each test:
1. Parse directives
2. Execute RUN command(s)
3. Capture output
4. Match against CHECK pattern
5. Classify: PASS (matches), FAIL (no match), XFAIL (if marked)

Usage: python src/test/harness_prototype.py --test src/test/regression-tests/mixed-hello.cpp2
"""

import argparse
import re
import subprocess
import sys
from pathlib import Path

def parse_directives(file_path):
    """Parse // RUN: and // CHECK: directives from .cpp2 file."""
    with open(file_path, 'r') as f:
        content = f.read()
    
    runs = re.findall(r'//\s*RUN:\s*(.+)', content, re.MULTILINE)
    checks = re.findall(r'//\s*CHECK:\s*(.+)', content, re.MULTILINE)
    xfail = '// XFAIL:' in content
    
    return runs, checks, xfail

def execute_run_commands(runs):
    """Execute RUN commands and capture combined output."""
    output = []
    for cmd in runs:
        try:
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=Path(__file__).parent)
            output.append(result.stdout + result.stderr)
            if result.returncode != 0:
                output.append(f"ERROR: Command '{cmd}' failed with code {result.returncode}")
        except Exception as e:
            output.append(f"EXCEPTION: {e}")
    return '\n'.join(output)

def classify_result(actual_output, expected_patterns, xfail):
    """Classify based on pattern matches."""
    matches = sum(1 for pat in expected_patterns if re.search(pat, actual_output))
    if matches == len(expected_patterns):
        return "PASS" if not xfail else "XPASS"
    else:
        return "FAIL" if not xfail else "XFAIL"

def main():
    parser = argparse.ArgumentParser(description="Prototype Cppfort Regression Harness")
    parser.add_argument('--test', required=True, help="Path to .cpp2 test file")
    args = parser.parse_args()
    
    test_file = Path(args.test)
    if not test_file.exists():
        print(f"ERROR: Test file {test_file} not found")
        sys.exit(1)
    
    runs, checks, xfail = parse_directives(test_file)
    if not runs or not checks:
        print(f"WARNING: No RUN/CHECK directives in {test_file}. Adding defaults.")
        # Default for hello-world style: assume bootstrap built, use correct path
        base_name = test_file.stem
        bootstrap_path = "./build/bootstrap_transpiler"  # From bootstrap_transpiler.cpp2
        runs = [f"{bootstrap_path} {test_file} -o temp_{base_name}.cpp && g++ -std=c++20 temp_{base_name}.cpp -o temp_{base_name} && ./temp_{base_name}"]
        checks = [r"Hello.*world"]  # Basic hello check
    
    actual_output = execute_run_commands(runs)
    result = classify_result(actual_output, checks, xfail)
    
    print(f"Test: {test_file.name}")
    print(f"Status: {result}")
    print(f"Output:\n{actual_output}")
    print(f"Expected Patterns: {checks}")
    
    if result in ["FAIL", "XFAIL"]:
        print("Regression detected! Would invoke MCP debugger here.")
    
    # Cleanup temp files
    for f in Path('.').glob(f"temp_{base_name}.*"):
        f.unlink()

if __name__ == "__main__":
    main()