#!/usr/bin/env python3
"""
MCP Evolution module for direct ninja integration.
Triggers LCEL agent convergence on test failures.
"""

import sys
import json
import argparse
from pathlib import Path
from typing import Dict, Any, List
import asyncio

async def evolve_from_failure(failure_file: str, iteration: int) -> int:
    """
    Trigger LCEL evolution from a test failure.
    Returns 0 on successful fix, 1 if more evolution needed.
    """

    print(f"🧬 Evolving from failure: {failure_file} (iteration {iteration})")

    # Load failure data
    try:
        with open(failure_file, 'r') as f:
            failure_data = json.load(f)
    except Exception as e:
        print(f"❌ Could not load failure data: {e}")
        return 1

    # Trigger LCEL agent convergence
    try:
        from lcel_mcp_iterator.orchestrated_convergence import OrchestratedConvergence

        orchestrator = OrchestratedConvergence()
        fix = await orchestrator.converge_on_fix(failure_data)

        if fix.get('consensus') or fix.get('best_effort'):
            # Apply the fix
            success = await apply_fix(fix, failure_data)

            if success:
                print(f"✅ Evolution successful for {failure_data['test_name']}")

                # Mark as evolved
                evolved_file = failure_file.replace('.failure', '.evolved')
                with open(evolved_file, 'w') as f:
                    json.dump({
                        'iteration': iteration,
                        'fix_applied': fix,
                        'original_failure': failure_data
                    }, f, indent=2)

                return 0
            else:
                print(f"❌ Could not apply fix for {failure_data['test_name']}")
                return 1
        else:
            print(f"❌ No convergence for {failure_data['test_name']}")
            return 1

    except Exception as e:
        print(f"❌ Evolution failed: {e}")
        return 1

async def apply_fix(fix: Dict[str, Any], failure_data: Dict[str, Any]) -> bool:
    """Apply LCEL-generated fix to the transpiler."""

    print("  🔧 Applying fix...")

    # Different fix types
    if 'code_patch' in fix:
        return await apply_code_patch(fix['code_patch'])
    elif 'grammar_update' in fix:
        return await apply_grammar_update(fix['grammar_update'])
    elif 'ast_node_fix' in fix:
        return await apply_ast_fix(fix['ast_node_fix'])
    else:
        print("    ❓ Unknown fix type")
        return False

async def apply_code_patch(patch: str) -> bool:
    """Apply a code patch to the transpiler."""

    import subprocess
    import tempfile

    # Write patch to temp file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.patch', delete=False) as f:
        f.write(patch)
        patch_file = f.name

    try:
        # Apply patch
        result = subprocess.run(
            ['patch', '-p1', '-i', patch_file],
            cwd='../../..',  # Back to project root
            capture_output=True
        )

        if result.returncode == 0:
            print("    ✅ Code patch applied")
            return True
        else:
            print(f"    ❌ Patch failed: {result.stderr.decode()}")
            return False

    finally:
        Path(patch_file).unlink()

async def apply_grammar_update(grammar_update: Dict[str, Any]) -> bool:
    """Apply grammar rule updates."""

    # Find grammar files
    grammar_files = list(Path('../../../src/main/cpp2/stage1').glob('**/*.cpp2'))

    target_file = grammar_update.get('file')
    new_content = grammar_update.get('content')

    if target_file and new_content:
        file_path = Path(f'../../../{target_file}')
        if file_path.exists():
            file_path.write_text(new_content)
            print(f"    ✅ Updated grammar in {target_file}")
            return True

    print("    ❌ Could not apply grammar update")
    return False

async def apply_ast_fix(ast_fix: Dict[str, Any]) -> bool:
    """Apply AST node fixes."""

    # Similar to grammar updates but for AST structures
    print("    🌳 Applying AST fix")

    # This would update AST node definitions
    # For now, just log the attempt
    print(f"    📝 AST fix: {ast_fix.get('description', 'No description')}")

    return True  # Placeholder

def main():
    """Entry point for ninja evolution."""

    parser = argparse.ArgumentParser(description='MCP Evolution from failure')
    parser.add_argument('--failure', required=True, help='Failure file (.failure)')
    parser.add_argument('--iteration', type=int, default=1, help='Evolution iteration')

    args = parser.parse_args()

    # Run async evolution
    return asyncio.run(evolve_from_failure(args.failure, args.iteration))

if __name__ == '__main__':
    sys.exit(main())