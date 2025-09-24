#!/usr/bin/env python3
"""
Turn-taking controller for LCEL/MCP evolution loop.
Catches stacktraces and provides interactive choice: LLDB, Vim, or LCEL tools.
"""

import sys
import subprocess
import json
import argparse
from pathlib import Path
from typing import Optional, Dict, Any
import tempfile
import os

class TurnController:
    def __init__(self):
        self.last_stacktrace = None
        self.last_error = None
        self.failure_point = None

    def parse_stacktrace(self, stacktrace_file: str) -> Dict[str, Any]:
        """Extract failure information from stacktrace."""
        with open(stacktrace_file, 'r') as f:
            lines = f.readlines()

        failure_info = {
            'file': None,
            'line': None,
            'function': None,
            'error_type': None,
            'full_trace': ''.join(lines)
        }

        # Parse stacktrace for file:line information
        for line in lines:
            # Look for patterns like "at file.cpp:123"
            if ' at ' in line and '.cpp' in line:
                parts = line.split(' at ')[-1].strip()
                if ':' in parts:
                    file_path, line_num = parts.rsplit(':', 1)
                    failure_info['file'] = file_path
                    failure_info['line'] = line_num.split()[0]
                    break

            # Detect segfault, assertion, etc
            if 'segmentation fault' in line.lower():
                failure_info['error_type'] = 'segfault'
            elif 'assertion' in line.lower():
                failure_info['error_type'] = 'assertion'
            elif 'syntax error' in line.lower():
                failure_info['error_type'] = 'syntax'

        return failure_info

    def open_lldb(self, failure_info: Dict[str, Any]):
        """Open LLDB at the failure point."""
        print("\n🔍 Opening LLDB debugger...")

        # Build lldb command
        cmd = ['lldb']

        if failure_info.get('file'):
            # Set breakpoint at failure location
            cmd.extend([
                '-o', f"file build/stage1_transpiler",
                '-o', f"breakpoint set --file {failure_info['file']} --line {failure_info['line']}",
                '-o', 'run',
                '-o', 'bt',
                '-o', 'frame variable'
            ])
        else:
            # Just attach to process or load core dump
            cmd.extend([
                '-o', 'file build/stage1_transpiler',
                '-o', 'run'
            ])

        subprocess.call(cmd)

    def open_vim(self, failure_info: Dict[str, Any]):
        """Open Vim at the failure point."""
        print("\n✏️  Opening Vim at failure location...")

        if failure_info.get('file') and failure_info.get('line'):
            # Open vim at specific line
            cmd = ['vim', f"+{failure_info['line']}", failure_info['file']]
        else:
            # Open last error log
            cmd = ['vim', 'build/last_error.log']

        subprocess.call(cmd)

    def run_lcel_analysis(self, failure_info: Dict[str, Any]):
        """Run LCEL analysis and mutation generation."""
        print("\n🤖 Running LCEL analysis...")

        # Create MCP message for analysis
        mcp_msg = {
            "cmd": "analyze_failure",
            "stacktrace": failure_info['full_trace'],
            "error_type": failure_info.get('error_type', 'unknown'),
            "location": {
                "file": failure_info.get('file'),
                "line": failure_info.get('line'),
                "function": failure_info.get('function')
            }
        }

        # Send to LCEL for analysis
        import subprocess
        result = subprocess.run(
            ['python3', '-m', 'lcel_mcp_iterator.main', 'analyze'],
            input=json.dumps(mcp_msg),
            capture_output=True,
            text=True
        )

        if result.returncode == 0:
            print("\n📝 LCEL Analysis Results:")
            print(result.stdout)

            # Ask if user wants to apply suggested fix
            response = input("\nApply suggested fix? (y/n): ")
            if response.lower() == 'y':
                self.apply_lcel_fix(json.loads(result.stdout))
        else:
            print(f"❌ LCEL analysis failed: {result.stderr}")

    def apply_lcel_fix(self, fix_data: Dict[str, Any]):
        """Apply LCEL-generated fix."""
        print("\n🔧 Applying LCEL fix...")

        # Write fix to temporary file and show diff
        if 'patch' in fix_data:
            with tempfile.NamedTemporaryFile(mode='w', suffix='.patch', delete=False) as f:
                f.write(fix_data['patch'])
                patch_file = f.name

            # Show diff
            subprocess.call(['cat', patch_file])

            # Apply patch
            response = input("\nApply this patch? (y/n): ")
            if response.lower() == 'y':
                subprocess.call(['patch', '-p1', '-i', patch_file])
                print("✅ Patch applied")

            os.unlink(patch_file)

    def handle_choice(self, choice: str, stacktrace_file: str, error_file: str):
        """Handle user's choice of debugging tool."""

        # Parse the stacktrace
        failure_info = self.parse_stacktrace(stacktrace_file)

        if choice == '1' or choice.lower() == 'lldb':
            self.open_lldb(failure_info)
        elif choice == '2' or choice.lower() == 'vim':
            self.open_vim(failure_info)
        elif choice == '3' or choice.lower() == 'lcel':
            self.run_lcel_analysis(failure_info)
        elif choice == '4' or choice.lower() == 'continue':
            print("↪️  Continuing without fix...")
        else:
            print(f"❓ Unknown choice: {choice}")

def main():
    parser = argparse.ArgumentParser(description='Turn-taking controller for build failures')
    parser.add_argument('--choice', required=True, help='User choice: lldb/vim/lcel/continue')
    parser.add_argument('--stacktrace', default='build/last_stack.trace', help='Stacktrace file')
    parser.add_argument('--last-error', default='build/last_error.log', help='Error log file')

    args = parser.parse_args()

    controller = TurnController()
    controller.handle_choice(args.choice, args.stacktrace, args.last_error)

if __name__ == '__main__':
    main()