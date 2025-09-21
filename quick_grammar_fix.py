#!/usr/bin/env python3
"""Quick LCEL Grammar Fix - Immediate seat-of-the-pants corrections"""

import json
import os
import subprocess
from pathlib import Path

# Simple fallback without langchain - direct NVIDIA API calls
import requests

def call_nvidia_kimi(prompt, api_key):
    """Direct NVIDIA API call"""
    url = "https://integrate.api.nvidia.com/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    data = {
        "model": "moonshotai/kimi-k2-instruct-0905",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.3,
        "max_tokens": 4096
    }

    try:
        response = requests.post(url, headers=headers, json=data, timeout=30)
        if response.status_code == 200:
            return response.json()["choices"][0]["message"]["content"]
        else:
            return f"API Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Request failed: {e}"

def analyze_failing_tests():
    """Quick analysis of current regression failures"""

    # Load regression results
    try:
        with open("build/regression_results.json", 'r') as f:
            data = json.load(f)
    except:
        print("❌ No regression results found")
        return

    api_key = os.getenv("NVIDIA_API_KEY", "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")

    # Get failing tests - handle string format
    tests_data = data.get('tests', [])
    if isinstance(tests_data, str):
        import ast
        tests_data = ast.literal_eval(tests_data)

    failing_tests = [t for t in tests_data if t.get('status') == 'compile-fail']

    print(f"🔍 Analyzing {len(failing_tests)} failing tests...")

    # Analyze first few critical failures
    critical_failures = []
    for test in failing_tests[:5]:
        test_file = test.get('test', '')
        if Path(test_file).exists():
            try:
                source = Path(test_file).read_text()[:500]  # First 500 chars
                critical_failures.append(f"File: {test_file}\nCode:\n{source}")
            except:
                pass

    if not critical_failures:
        print("❌ No test source files accessible")
        return

    # Quick AI analysis
    prompt = f"""Analyze these C++2/CPPFort parser failures and identify the most critical grammar issues:

{chr(10).join(critical_failures)}

Provide:
1. Top 3 most critical parser/tokenizer issues
2. Specific code changes needed for src/main/cpp/syntax/tokenizer.h
3. Parser rule fixes needed for stage1 transpiler

Keep response concise and actionable."""

    print("🤖 Getting AI analysis...")
    analysis = call_nvidia_kimi(prompt, api_key)

    print("\n📊 CRITICAL GRAMMAR ISSUES:")
    print("=" * 50)
    print(analysis)

    # Save analysis
    with open("build/quick_grammar_analysis.txt", "w") as f:
        f.write(analysis)

    print("\n✅ Analysis saved to build/quick_grammar_analysis.txt")

    # Generate immediate fixes
    fix_prompt = f"""Based on this analysis:

{analysis}

Generate specific C++ code fixes for:
1. Missing keywords in tokenizer.h keyword_map()
2. Missing operators in tokenizer.h
3. Parser grammar rule additions needed

Provide actual C++ code snippets that can be copy-pasted."""

    print("\n🔧 Generating immediate fixes...")
    fixes = call_nvidia_kimi(fix_prompt, api_key)

    print("\n🚀 IMMEDIATE FIXES:")
    print("=" * 50)
    print(fixes)

    # Save fixes
    with open("build/immediate_grammar_fixes.txt", "w") as f:
        f.write(fixes)

    print("\n✅ Fixes saved to build/immediate_grammar_fixes.txt")

def test_mcp_integration():
    """Quick test of MCP server with a failing case"""

    mcp_server = "./src/main/cpp2/stage1/parts/mcp_debug_server/build/mcp_debug_server"

    if not Path(mcp_server).exists():
        print("❌ MCP debug server not found")
        return

    # Test with a simple failing case
    test_code = '''func: () = {
    a : int = 5;
    int b = 4;  // This should fail - mixing syntax
    c: int = 3;
}'''

    # Write test file
    with open("/tmp/quick_test.cpp2", "w") as f:
        f.write(test_code)

    # Test MCP
    commands = [
        '{"cmd":"init"}',
        '{"cmd":"load","sess":"quick-test","source":"/tmp/quick_test.cpp2","entry":"func"}',
        '{"cmd":"step","sess":"quick-test"}',
        '{"cmd":"teardown","sess":"quick-test"}'
    ]

    try:
        result = subprocess.run(
            [mcp_server],
            input='\n'.join(commands),
            capture_output=True,
            text=True,
            timeout=10
        )

        print(f"🔬 MCP Test Results:")
        print(f"Return code: {result.returncode}")
        if result.stdout:
            print(f"Output: {result.stdout}")
        if result.stderr:
            print(f"Errors: {result.stderr}")

    except Exception as e:
        print(f"❌ MCP test failed: {e}")

def main():
    print("⚡ Quick Grammar Fix - Seat-of-the-pants corrections")
    print("=" * 60)

    # Run quick analysis
    analyze_failing_tests()

    # Test MCP integration
    print(f"\n🔬 Testing MCP integration...")
    test_mcp_integration()

    print(f"\n✅ Quick analysis complete!")
    print(f"📁 Check build/ directory for results")

if __name__ == "__main__":
    main()