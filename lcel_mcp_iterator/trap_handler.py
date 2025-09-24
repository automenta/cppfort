#!/usr/bin/env python3
"""
Trap handler for compilation failures.
Captures stacktraces and provides turn-taking control to LLDB/Vim/LCEL.
"""

import sys
import os
import signal
import subprocess
import json
import argparse
from datetime import datetime
from pathlib import Path

class TrapHandler:
    def __init__(self, interactive=True, options=None):
        self.interactive = interactive
        self.options = options or ['lldb', 'vim', 'lcel_fix', 'continue']
        self.trap_count = 0

    def capture_failure(self, process_output: str) -> dict:
        """Capture and analyze failure from process output."""

        failure_data = {
            'timestamp': datetime.now().isoformat(),
            'type': 'unknown',
            'stacktrace': [],
            'error_message': '',
            'file': None,
            'line': None
        }

        lines = process_output.split('\n')

        # Detect failure type
        for line in lines:
            if 'FAILED:' in line:
                failure_data['exit_code'] = line.split(':')[-1]
            elif 'segmentation fault' in line.lower():
                failure_data['type'] = 'segfault'
            elif 'assertion' in line.lower():
                failure_data['type'] = 'assertion'
            elif 'error:' in line.lower():
                failure_data['type'] = 'compile_error'
                failure_data['error_message'] = line

            # Extract file:line patterns
            if '.cpp2:' in line or '.cpp:' in line:
                parts = line.split(':')
                if len(parts) >= 2:
                    failure_data['file'] = parts[0]
                    failure_data['line'] = parts[1].split()[0] if parts[1] else None

        failure_data['stacktrace'] = lines

        return failure_data

    def save_stacktrace(self, failure_data: dict):
        """Save stacktrace to file for analysis."""

        # Save full stacktrace
        trace_file = Path('build/last_stack.trace')
        trace_file.parent.mkdir(exist_ok=True)

        with open(trace_file, 'w') as f:
            f.write('\n'.join(failure_data['stacktrace']))

        # Save error summary
        error_file = Path('build/last_error.log')
        with open(error_file, 'w') as f:
            json.dump(failure_data, f, indent=2)

        # Archive with timestamp
        archive_dir = Path('build/failure_archive')
        archive_dir.mkdir(exist_ok=True)

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        archive_file = archive_dir / f'failure_{timestamp}.json'
        with open(archive_file, 'w') as f:
            json.dump(failure_data, f, indent=2)

        return trace_file, error_file

    def interactive_menu(self, failure_data: dict):
        """Show interactive menu for debugging options."""

        print("\n" + "="*60)
        print("🔴 BUILD FAILURE DETECTED")
        print("="*60)
        print(f"Type: {failure_data['type']}")
        print(f"Location: {failure_data.get('file', 'unknown')}:{failure_data.get('line', '?')}")
        print(f"Error: {failure_data.get('error_message', 'See stacktrace')[:80]}")
        print("\n" + "-"*60)
        print("TURN-TAKING OPTIONS:")
        print("-"*60)
        print("1) LLDB    - Debug with LLDB at failure point")
        print("2) VIM     - Edit file at failure location")
        print("3) LCEL    - Let AI analyze and suggest fix")
        print("4) AUTO    - Run all tools in sequence")
        print("5) CONTINUE - Skip and continue building")
        print("6) EXIT    - Stop the build")
        print("-"*60)

        choice = input("Your choice [1-6]: ").strip()

        if choice == '6':
            print("🛑 Exiting build...")
            sys.exit(1)
        elif choice == '4':
            # Auto mode - run LCEL first, then offer manual tools
            self.run_auto_mode(failure_data)
        else:
            # Delegate to turn controller
            subprocess.call([
                'python3', 'lcel_mcp_iterator/turn_controller.py',
                '--choice', choice,
                '--stacktrace', 'build/last_stack.trace',
                '--last-error', 'build/last_error.log'
            ])

    def run_auto_mode(self, failure_data: dict):
        """Run automatic analysis and fix attempt."""

        print("\n🤖 AUTO MODE: Running LCEL analysis first...")

        # Try LCEL fix
        result = subprocess.call([
            'python3', 'lcel_mcp_iterator/turn_controller.py',
            '--choice', 'lcel',
            '--stacktrace', 'build/last_stack.trace',
            '--last-error', 'build/last_error.log'
        ])

        if result != 0:
            print("\n⚠️  LCEL couldn't fix automatically. Opening debugger...")
            subprocess.call([
                'python3', 'lcel_mcp_iterator/turn_controller.py',
                '--choice', 'lldb',
                '--stacktrace', 'build/last_stack.trace',
                '--last-error', 'build/last_error.log'
            ])

    def process_input(self):
        """Process input from stdin (piped from build command)."""

        input_data = sys.stdin.read()

        # Check if this is a failure
        if 'FAILED:' in input_data or 'error' in input_data.lower():
            failure_data = self.capture_failure(input_data)
            trace_file, error_file = self.save_stacktrace(failure_data)

            if self.interactive:
                self.interactive_menu(failure_data)
            else:
                print(f"❌ Build failed. Stacktrace saved to {trace_file}")
                sys.exit(1)
        else:
            # Pass through successful output
            print(input_data, end='')

def main():
    parser = argparse.ArgumentParser(description='Trap handler for build failures')
    parser.add_argument('--stacktrace', action='store_true', help='Capture stacktraces')
    parser.add_argument('--interactive', action='store_true', help='Interactive mode')
    parser.add_argument('--options', nargs='+', help='Available options')

    args = parser.parse_args()

    handler = TrapHandler(
        interactive=args.interactive,
        options=args.options
    )

    handler.process_input()

if __name__ == '__main__':
    main()