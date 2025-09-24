#!/usr/bin/env python3
"""Test script for template declaration parsing fix using LCEL chain."""

import asyncio
import sys
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from lcel.template_fix_chain import fix_template_parsing_error, detect_template_patterns
from agents.template_agent import TemplateAgent
from trace.schemas import TraceUnit, TraceType


async def test_template_fix_chain():
    """Test the template fix chain with the specific failing case."""

    # Test case from the problem description
    error_message = "Template parsing failed at line 5. Expected 'class' or 'concept' after template declaration"
    failing_code = """#include <vector>
#include <array>
#include <string>

template <typename A, typename B>
struct my_type {};

fun: (v : _) -> std::string = {
    return inspect v -> std::string {
        is std::vector  = "std::vector";
        is std::array   = "std::array";
        is std::variant = "std::variant";
        is my_type      = "my_type";
        is _ = "unknown";
    };
}"""

    print("=== Testing Template Fix Chain ===")
    print(f"Error: {error_message}")
    print(f"Code snippet:\n{failing_code[:200]}...")

    # Test pattern detection
    print("\n1. Testing Pattern Detection:")
    patterns = detect_template_patterns(failing_code)
    print(f"  Patterns found: {len(patterns['patterns_found'])}")
    print(f"  Has struct after template: {patterns['has_struct_after_template']}")
    print(f"  Has union after template: {patterns['has_union_after_template']}")
    print(f"  Has class after template: {patterns['has_class_after_template']}")

    for pattern in patterns['patterns_found']:
        print(f"    Line {pattern['line']}: {pattern['pattern']} (type: {pattern['construct_type']})")

    # Test the full fix chain
    print("\n2. Testing Fix Chain:")
    try:
        fix_result = await fix_template_parsing_error(error_message, failing_code)
        print(f"  Chain execution success: {fix_result.get('chain_execution_success', False)}")
        print(f"  Requires parser update: {fix_result.get('requires_parser_update', False)}")
        print(f"  Number of fixes: {len(fix_result.get('fixes', []))}")

        for i, fix in enumerate(fix_result.get('fixes', [])):
            print(f"\n  Fix {i+1}:")
            print(f"    Pattern: {fix.get('detected_pattern', 'N/A')}")
            print(f"    Issue: {fix.get('issue_description', 'N/A')}")
            print(f"    Parser rule update: {fix.get('parser_rule_update', 'N/A')}")
            print(f"    Confidence: {fix.get('confidence', 0.0)}")

        if fix_result.get('grammar_patch'):
            print(f"\n  Grammar patch: {fix_result['grammar_patch']}")

    except Exception as e:
        print(f"  Error testing fix chain: {e}")

    # Test the enhanced TemplateAgent
    print("\n3. Testing Enhanced TemplateAgent:")
    try:
        agent = TemplateAgent()

        # Test pattern detection
        issues = agent.detect_template_issues(failing_code)
        print(f"  Issues detected: {len(issues.get('issues', []))}")
        print(f"  Needs parser fix: {issues.get('needs_parser_fix', False)}")

        for issue in issues.get('issues', []):
            print(f"    Issue: {issue['issue_type']} - {issue['description']}")
            print(f"    Severity: {issue['severity']}, Fix available: {issue['fix_available']}")

        # Test fix generation
        fix_result = await agent.fix_template_declaration_error(error_message, failing_code)
        print(f"  Fix result success: {'error' not in fix_result}")
        if 'error' not in fix_result:
            print(f"  Fixes generated: {len(fix_result.get('fixes', []))}")

    except Exception as e:
        print(f"  Error testing TemplateAgent: {e}")


async def test_additional_cases():
    """Test additional template declaration cases."""

    test_cases = [
        {
            'name': 'Template Union',
            'code': 'template <typename T> union my_union { int i; float f; };',
            'error': 'Expected class after template declaration'
        },
        {
            'name': 'Template Class (should work)',
            'code': 'template <typename T> class my_class {};',
            'error': 'No error expected'
        },
        {
            'name': 'Multiple Template Parameters with Struct',
            'code': 'template <typename T, typename U, int N> struct array_wrapper {};',
            'error': 'Template parsing failed'
        },
        {
            'name': 'Template with Concept (should work)',
            'code': 'template <typename T> concept Addable = requires(T a) { a + a; };',
            'error': 'No error expected'
        }
    ]

    print("\n=== Testing Additional Cases ===")

    for case in test_cases:
        print(f"\n{case['name']}:")
        print(f"  Code: {case['code']}")

        patterns = detect_template_patterns(case['code'])
        print(f"  Struct after template: {patterns.get('has_struct_after_template', False)}")
        print(f"  Union after template: {patterns.get('has_union_after_template', False)}")
        print(f"  Class after template: {patterns.get('has_class_after_template', False)}")

        if patterns.get('has_struct_after_template') or patterns.get('has_union_after_template'):
            print("  -> Would trigger parser fix")
        else:
            print("  -> Should parse correctly")


if __name__ == "__main__":
    print("Testing Template Declaration Fix Chain\n")

    # Run the tests
    asyncio.run(test_template_fix_chain())
    asyncio.run(test_additional_cases())

    print("\n=== Test Summary ===")
    print("The LCEL chain has been created to:")
    print("1. Detect template declarations followed by struct/union/class")
    print("2. Identify parsing errors related to template declarations")
    print("3. Generate fixes that update parser grammar to accept struct/union")
    print("4. Provide test cases to verify the fixes work")
    print("\nThe chain specifically addresses the error:")
    print("'Expected class or concept after template declaration'")
    print("when encountering 'struct' or 'union' after template declarations.")