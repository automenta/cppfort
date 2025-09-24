#!/usr/bin/env python3
"""
MCP Trap module for direct ninja integration.
No shell dependencies, pure Python wheel entry point.
"""

import sys
import json
import subprocess
import argparse
from pathlib import Path
from typing import Dict, Any, Optional
import tempfile
import os

def run_test_with_mcp_trap(test_file: str, transpiler: str, output_file: str) -> int:
    """
    Run a regression test with MCP trapping.
    Returns 0 on success, 1 on failure (triggers evolution).
    """

    print(f"🧪 Testing {test_file} with MCP trap")

    # Run transpiler on test file
    result = subprocess.run(
        [transpiler, test_file],
        capture_output=True,
        text=True,
        timeout=30
    )

    # Create result data
    test_result = {
        'test_file': test_file,
        'transpiler': transpiler,
        'exit_code': result.returncode,
        'stdout': result.stdout,
        'stderr': result.stderr,
        'success': result.returncode == 0
    }

    # Write result
    with open(output_file, 'w') as f:
        json.dump(test_result, f, indent=2)

    # If failed, create failure file for evolution
    if result.returncode != 0:
        failure_file = output_file.replace('.result', '.failure')

        failure_data = {
            'test_name': Path(test_file).stem,
            'error_type': classify_error(result.stderr),
            'transpiler_output': result.stderr,
            'source_file': test_file,
            'mcp_context': extract_mcp_context(test_file, result.stderr)
        }

        with open(failure_file, 'w') as f:
            json.dump(failure_data, f, indent=2)

        print(f"❌ Test failed: {Path(test_file).stem}")
        print(f"📝 Failure data saved to {failure_file}")

        return 1  # Failure - ninja can trigger evolution

    print(f"✅ Test passed: {Path(test_file).stem}")
    return 0

def classify_error(stderr: str) -> str:
    """Classify error type for LCEL agents."""

    stderr_lower = stderr.lower()

    if 'syntax error' in stderr_lower or 'parse error' in stderr_lower:
        return 'syntax_error'
    elif 'template' in stderr_lower:
        return 'template_error'
    elif 'namespace' in stderr_lower:
        return 'namespace_error'
    elif 'segmentation fault' in stderr_lower:
        return 'segfault'
    elif 'assertion' in stderr_lower:
        return 'assertion_failure'
    else:
        return 'unknown_error'

def extract_mcp_context(source_file: str, stderr: str) -> Dict[str, Any]:
    """Extract MCP context for LCEL analysis."""

    context = {
        'source_lines': [],
        'error_location': None,
        'tokens_near_error': [],
        'ast_state': 'unknown'
    }

    # Read source file
    try:
        with open(source_file, 'r') as f:
            context['source_lines'] = f.readlines()
    except:
        context['source_lines'] = []

    # Extract error location from stderr
    for line in stderr.split('\n'):
        if ':' in line and source_file in line:
            parts = line.split(':')
            if len(parts) >= 2:
                try:
                    line_num = int(parts[1])
                    context['error_location'] = {
                        'line': line_num,
                        'column': int(parts[2]) if len(parts) > 2 else 0
                    }
                except:
                    pass

    return context

def main():
    """Entry point for ninja integration."""

    parser = argparse.ArgumentParser(description='MCP Trap for regression tests')
    parser.add_argument('--test', required=True, help='Test file (.cpp2)')
    parser.add_argument('--transpiler', required=True, help='Stage1 transpiler path')
    parser.add_argument('--output', required=True, help='Output result file')

    args = parser.parse_args()

    return run_test_with_mcp_trap(args.test, args.transpiler, args.output)

if __name__ == '__main__':
    sys.exit(main())