#!/usr/bin/env python3
"""
Run LCEL analysis on .cpp2 regression test files
"""

import sys
import os
import json
from pathlib import Path

# Add the lcel_mcp_iterator to the path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "lcel_mcp_iterator"))

def detect_template_patterns_standalone(code: str) -> dict:
    """Detect template declaration patterns in C++ code - standalone version."""
    import re

    # Regex patterns for template declarations
    template_patterns = [
        r'template\s*<[^>]*>\s*(struct|union|class)\s+\w+',
        r'template\s*<[^>]*>\s*(concept)\s+\w+',
        r'template\s*<[^>]*>\s*(using)\s+\w+',
    ]

    findings = []
    for i, line in enumerate(code.split('\n'), 1):
        for pattern in template_patterns:
            matches = re.finditer(pattern, line, re.IGNORECASE)
            for match in matches:
                construct_type = match.group(1)
                if construct_type:  # Make sure we have a match
                    findings.append({
                        'line': i,
                        'pattern': match.group(0),
                        'construct_type': construct_type.lower(),
                        'full_line': line.strip()
                    })

    return {
        'patterns_found': findings,
        'has_struct_after_template': any(f['construct_type'] == 'struct' for f in findings),
        'has_union_after_template': any(f['construct_type'] == 'union' for f in findings),
        'has_class_after_template': any(f['construct_type'] == 'class' for f in findings)
    }

def analyze_cpp2_syntax_patterns(code: str) -> dict:
    """Analyze Cpp2 syntax patterns for potential issues."""
    patterns = {
        'function_declarations': [],
        'inspect_statements': [],
        'template_declarations': [],
        'main_function': False,
        'potential_issues': []
    }

    lines = code.split('\n')
    for i, line in enumerate(lines, 1):
        line = line.strip()

        # Function declarations (Cpp2 style)
        if ':' in line and '->' in line and '=' in line and '{' in line:
            patterns['function_declarations'].append({
                'line': i,
                'declaration': line
            })

        # Inspect statements
        if 'inspect' in line.lower():
            patterns['inspect_statements'].append({
                'line': i,
                'statement': line
            })

        # Template declarations
        if 'template' in line.lower():
            patterns['template_declarations'].append({
                'line': i,
                'template': line
            })

        # Main function
        if 'main:' in line or 'auto main()' in line:
            patterns['main_function'] = True

    # Check for potential issues
    if patterns['template_declarations'] and not patterns['main_function']:
        patterns['potential_issues'].append("Template declarations without main function may cause linking issues")

    if len(patterns['inspect_statements']) > 0 and len(patterns['template_declarations']) > 0:
        patterns['potential_issues'].append("Complex interaction between templates and inspect statements")

    return patterns

def run_lcel_analysis_on_file(cpp2_file: Path) -> dict:
    """Run LCEL analysis on a single .cpp2 file."""
    print(f"\n🔍 Analyzing: {cpp2_file.name}")

    if not cpp2_file.exists():
        return {"error": f"File {cpp2_file} does not exist"}

    try:
        with open(cpp2_file, 'r') as f:
            code = f.read()
    except Exception as e:
        return {"error": f"Failed to read {cpp2_file}: {e}"}

    # Template pattern analysis
    template_patterns = detect_template_patterns_standalone(code)

    # Cpp2 syntax analysis
    syntax_patterns = analyze_cpp2_syntax_patterns(code)

    # Analysis results
    analysis = {
        'file': str(cpp2_file),
        'template_analysis': template_patterns,
        'syntax_analysis': syntax_patterns,
        'lcel_recommendations': []
    }

    # Generate LCEL recommendations
    if template_patterns['has_struct_after_template']:
        analysis['lcel_recommendations'].append({
            'issue': 'Template struct declarations detected',
            'recommendation': 'Parser grammar may need updating for struct after template',
            'confidence': 0.95,
            'suggested_fix': "template_declaration: 'template' '<' template_params '>' (class_decl | struct_decl | union_decl | concept_decl)"
        })

    if template_patterns['has_union_after_template']:
        analysis['lcel_recommendations'].append({
            'issue': 'Template union declarations detected',
            'recommendation': 'Parser grammar may need updating for union after template',
            'confidence': 0.95,
            'suggested_fix': "template_declaration: 'template' '<' template_params '>' (class_decl | struct_decl | union_decl | concept_decl)"
        })

    if syntax_patterns['potential_issues']:
        for issue in syntax_patterns['potential_issues']:
            analysis['lcel_recommendations'].append({
                'issue': issue,
                'recommendation': 'Review template and inspect interaction patterns',
                'confidence': 0.75,
                'suggested_fix': 'Manual review and testing required'
            })

    # Print summary
    print(f"   Template patterns: {len(template_patterns['patterns_found'])}")
    print(f"   Function declarations: {len(syntax_patterns['function_declarations'])}")
    print(f"   Inspect statements: {len(syntax_patterns['inspect_statements'])}")
    print(f"   LCEL recommendations: {len(analysis['lcel_recommendations'])}")

    if analysis['lcel_recommendations']:
        print("   🎯 Key recommendations:")
        for rec in analysis['lcel_recommendations']:
            print(f"     - {rec['issue']} (confidence: {rec['confidence']})")

    return analysis

def main():
    """Main function to run LCEL analysis on regression tests."""
    print("🚀 Running LCEL Analysis on Cpp2 Regression Tests")

    # Get the current directory (should be src/stage1/regression-tests)
    current_dir = Path.cwd()
    print(f"Working directory: {current_dir}")

    # Find all .cpp2 files
    cpp2_files = list(current_dir.glob("*.cpp2"))
    print(f"Found {len(cpp2_files)} .cpp2 files")

    # Run analysis on each file
    all_results = []

    # Start with some key files that are known to have interesting patterns
    priority_files = [
        "mixed-hello.cpp2",
        "mixed-inspect-templates.cpp2",
        "mixed-bounds-check.cpp2",
        "mixed-template-basic.cpp2" if Path("mixed-template-basic.cpp2").exists() else None
    ]

    # Filter out None entries and files that don't exist
    priority_files = [f for f in priority_files if f and Path(f).exists()]

    print(f"\n📋 Starting with priority files: {priority_files}")

    for filename in priority_files:
        file_path = current_dir / filename
        result = run_lcel_analysis_on_file(file_path)
        all_results.append(result)

    # Run on remaining files (limit to first 10 to avoid overwhelming output)
    remaining_files = [f for f in cpp2_files if f.name not in priority_files][:10]

    if remaining_files:
        print(f"\n📋 Analyzing additional files: {[f.name for f in remaining_files]}")
        for file_path in remaining_files:
            result = run_lcel_analysis_on_file(file_path)
            all_results.append(result)

    # Summary statistics
    total_files = len(all_results)
    files_with_templates = sum(1 for r in all_results if r.get('template_analysis', {}).get('patterns_found'))
    files_with_recommendations = sum(1 for r in all_results if r.get('lcel_recommendations'))

    print(f"\n📊 LCEL Analysis Summary:")
    print(f"   Total files analyzed: {total_files}")
    print(f"   Files with template patterns: {files_with_templates}")
    print(f"   Files with LCEL recommendations: {files_with_recommendations}")

    # Save detailed results
    output_file = current_dir / "lcel_analysis_results.json"
    try:
        with open(output_file, 'w') as f:
            json.dump(all_results, f, indent=2)
        print(f"   📄 Detailed results saved to: {output_file}")
    except Exception as e:
        print(f"   ❌ Failed to save results: {e}")

    # Show key findings
    template_struct_files = []
    high_confidence_issues = []

    for result in all_results:
        filename = Path(result.get('file', '')).name

        if result.get('template_analysis', {}).get('has_struct_after_template'):
            template_struct_files.append(filename)

        for rec in result.get('lcel_recommendations', []):
            if rec.get('confidence', 0) > 0.9:
                high_confidence_issues.append({
                    'file': filename,
                    'issue': rec['issue'],
                    'confidence': rec['confidence']
                })

    if template_struct_files:
        print(f"\n🎯 Files with template struct patterns: {template_struct_files}")

    if high_confidence_issues:
        print(f"\n⚡ High confidence issues found:")
        for issue in high_confidence_issues:
            print(f"   {issue['file']}: {issue['issue']} (confidence: {issue['confidence']})")

    return all_results

if __name__ == "__main__":
    results = main()
    print(f"\n✅ LCEL analysis completed on {len(results)} files")