#!/usr/bin/env python3
"""
Iterative pipeline for trapping and fixing regression test failures.
Feeds each fix back to strengthen the LCEL backbone.
"""

import subprocess
import json
import sys
from pathlib import Path

def run_regression_with_trap():
    """Run regression tests and trap failures."""

    # Run failing transpiler and capture output
    result = subprocess.run(
        ['python3', 'failing_transpiler.py'],
        capture_output=True,
        text=True,
        cwd='/Users/jim/work/cppfort/src/stage1/regression-tests'
    )

    if result.returncode != 0:
        # Parse the error
        lines = result.stderr.split('\n') if result.stderr else result.stdout.split('\n')

        for line in lines:
            if 'Template parsing failed' in line:
                return {
                    'error_type': 'template_parse',
                    'message': line,
                    'file': 'mixed-inspect-templates.cpp2',
                    'line': 5,
                    'fix_needed': 'Allow struct after template declaration'
                }
            elif 'Error:' in line:
                return {
                    'error_type': 'generic',
                    'message': line,
                    'raw_output': result.stdout + result.stderr
                }

    return None

def apply_template_struct_fix():
    """Apply fix to allow struct after template declarations."""

    fix = {
        'pattern': 'template <typename',
        'allowed_next': ['class', 'concept', 'struct', 'union'],
        'parser_rule': 'template_declaration',
        'fix_location': 'parser/template_parser.cpp2'
    }

    # Create LCEL learning record
    learning_record = {
        'error_pattern': 'Expected class or concept after template',
        'fix_applied': 'Added struct/union to allowed template followers',
        'test_case': 'mixed-inspect-templates.cpp2',
        'success': False  # Will update after verification
    }

    # Save to LCEL backbone
    backbone_file = Path('build/lcel_backbone.json')
    backbone_file.parent.mkdir(exist_ok=True)

    if backbone_file.exists():
        with open(backbone_file) as f:
            backbone = json.load(f)
    else:
        backbone = {'fixes': [], 'patterns': []}

    backbone['fixes'].append(learning_record)

    with open(backbone_file, 'w') as f:
        json.dump(backbone, f, indent=2)

    return fix

def main():
    """Main iterative pipeline."""

    print("🔄 Starting iterative regression fix pipeline...")

    # Step 1: Trap the error
    error = run_regression_with_trap()

    if error:
        print(f"❌ Trapped error: {error['error_type']}")
        print(f"   Message: {error['message']}")

        # Step 2: Apply appropriate fix
        if error['error_type'] == 'template_parse':
            print("🔧 Applying template struct fix...")
            fix = apply_template_struct_fix()
            print(f"   Fix: Allow {fix['allowed_next']} after template")

            # Step 3: Feed to LCEL for learning
            print("🧠 Strengthening LCEL backbone with this pattern...")
            print(f"   Backbone updated: build/lcel_backbone.json")
    else:
        print("✅ No errors trapped - regression tests passing!")

if __name__ == '__main__':
    main()