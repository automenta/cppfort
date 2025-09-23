#!/usr/bin/env python3
"""
Ask Kimi model how to build tools for itself
Meta-learning approach where the LLM designs its own tool interface
"""

import json
import requests
import sys

def ask_kimi_about_tools():
    """Ask Kimi how to implement tool usage for itself"""

    nvidia_api_key = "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"
    endpoint = "https://integrate.api.nvidia.com/v1/chat/completions"
    model = "moonshotai/kimi-k2-instruct-0905"

    # Define the tools we want to give Kimi
    tools_spec = {
        "available_tools": [
            {
                "name": "run_mcp_command",
                "description": "Execute MCP debug server commands for build analysis",
                "parameters": {
                    "command": "string",
                    "session_id": "string"
                }
            },
            {
                "name": "analyze_cpp2_syntax",
                "description": "Analyze C++2 syntax errors and suggest grammar fixes",
                "parameters": {
                    "error_log": "string",
                    "target_file": "string"
                }
            },
            {
                "name": "execute_build",
                "description": "Run ninja build for specific targets",
                "parameters": {
                    "target": "string",
                    "flags": "array<string>"
                }
            },
            {
                "name": "pattern_learning",
                "description": "Learn from failure patterns and cache solutions",
                "parameters": {
                    "pattern_type": "string",
                    "solution": "object",
                    "confidence": "float"
                }
            },
            {
                "name": "expert_consensus",
                "description": "Get consensus from multiple expert analyzers",
                "parameters": {
                    "experts": "array<string>",
                    "analysis_input": "object"
                }
            }
        ]
    }

    prompt = f"""You are Kimi, an advanced AI model being integrated into a C++2 transpiler build system.

I want to give you access to these tools:

{json.dumps(tools_spec, indent=2)}

Please design and explain:

1. **Tool Interface Protocol**: How should these tools be integrated for you to use them effectively? What's the best JSON/API structure for tool calls and responses?

2. **Tool Chain Composition**: How would you chain these tools together for complex tasks like "fix all regression failures"?

3. **Implementation Architecture**: Provide Python code showing how to implement a tool executor that:
   - Parses your tool requests
   - Routes to appropriate handlers
   - Returns results in a format you can understand
   - Handles errors gracefully

4. **Self-Improvement Loop**: How would you use the pattern_learning tool to improve over time?

5. **Parallel Execution**: How should tools support parallel execution for efficiency?

Please provide concrete implementation code and examples of how you would call these tools.

Focus on practical implementation that can be immediately used in the mcp_lcel_integration.py system."""

    headers = {
        "Authorization": f"Bearer {nvidia_api_key}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.3,
        "max_tokens": 4096
    }

    print("🤖 Asking Kimi how to build its own tool interface...", file=sys.stderr)

    try:
        response = requests.post(endpoint, headers=headers, json=payload, timeout=60)
        response.raise_for_status()

        result = response.json()
        content = result.get("choices", [{}])[0].get("message", {}).get("content", "")

        print("\n" + "="*80)
        print("KIMI'S TOOL IMPLEMENTATION DESIGN")
        print("="*80 + "\n")
        print(content)

        # Save the response for reference
        with open("build/kimi_tool_design.md", "w") as f:
            f.write("# Kimi's Tool Implementation Design\n\n")
            f.write(content)

        print("\n" + "="*80)
        print("✅ Response saved to build/kimi_tool_design.md")

        return content

    except Exception as e:
        print(f"❌ Error asking Kimi: {e}", file=sys.stderr)
        return None

def ask_kimi_for_tool_examples():
    """Ask Kimi for specific examples of using each tool"""

    nvidia_api_key = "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"
    endpoint = "https://integrate.api.nvidia.com/v1/chat/completions"
    model = "moonshotai/kimi-k2-instruct-0905"

    prompt = """Given the tools you just designed, provide specific examples:

1. Show me exactly how you would call each tool to:
   - Debug a template parsing error
   - Fix a memory safety double-delete issue
   - Analyze bounds checking failures
   - Build consensus on a complex syntax error

2. What JSON would you output for tool calls?

3. What format do you expect for tool responses?

4. How would you handle tool failures or timeouts?

Provide actual JSON examples I can test with."""

    headers = {
        "Authorization": f"Bearer {nvidia_api_key}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2,
        "max_tokens": 2048
    }

    print("\n🔧 Asking Kimi for tool usage examples...", file=sys.stderr)

    try:
        response = requests.post(endpoint, headers=headers, json=payload, timeout=60)
        response.raise_for_status()

        result = response.json()
        content = result.get("choices", [{}])[0].get("message", {}).get("content", "")

        print("\n" + "="*80)
        print("KIMI'S TOOL USAGE EXAMPLES")
        print("="*80 + "\n")
        print(content)

        # Append to the design doc
        with open("build/kimi_tool_design.md", "a") as f:
            f.write("\n\n## Tool Usage Examples\n\n")
            f.write(content)

        return content

    except Exception as e:
        print(f"❌ Error getting examples: {e}", file=sys.stderr)
        return None

if __name__ == "__main__":
    # First ask for the design
    design = ask_kimi_about_tools()

    if design:
        # Then ask for specific examples
        examples = ask_kimi_for_tool_examples()

        if examples:
            print("\n✅ Complete tool design and examples saved to build/kimi_tool_design.md")
        else:
            print("\n⚠️ Got design but failed to get examples")
    else:
        print("\n❌ Failed to get tool design from Kimi")