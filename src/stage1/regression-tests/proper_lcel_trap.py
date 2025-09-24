#!/usr/bin/env python3
"""
Proper LCEL trap with real tracing based on ai-agents-masterclass patterns
"""

import asyncio
import sys
import os
from pathlib import Path
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, ToolMessage
from datetime import datetime

# Proper LCEL tool for cpp2 analysis
@tool
def analyze_cpp2_template_error(cpp2_code: str, error_message: str):
    """
    Analyzes Cpp2 template declaration errors and suggests parser fixes

    Args:
        cpp2_code (str): The Cpp2 source code with template issues
        error_message (str): The error message from compilation

    Returns:
        str: Analysis and suggested fix for the template issue
    """

    # Template struct pattern detection
    template_struct_found = "template" in cpp2_code.lower() and "struct" in cpp2_code.lower()
    template_union_found = "template" in cpp2_code.lower() and "union" in cpp2_code.lower()

    analysis = {
        "error_type": "template_parsing",
        "template_struct_detected": template_struct_found,
        "template_union_detected": template_union_found,
        "suggested_fix": None
    }

    if template_struct_found or template_union_found:
        analysis["suggested_fix"] = {
            "issue": "Parser rejects struct/union after template declaration",
            "grammar_fix": "template_declaration: 'template' '<' template_params '>' (class_decl | struct_decl | union_decl | concept_decl)",
            "confidence": 0.95,
            "test_case": "template <typename T> struct test {};"
        }

    return f"""
LCEL Template Analysis:
- Template struct found: {template_struct_found}
- Template union found: {template_union_found}
- Error: {error_message}

Suggested Fix:
{analysis['suggested_fix'] if analysis['suggested_fix'] else 'No specific fix available'}
"""

async def run_lcel_analysis(cpp2_file: str, error_message: str = "Template parsing failed"):
    """Run proper LCEL analysis with tracing"""

    # Read the cpp2 file
    if not os.path.exists(cpp2_file):
        return f"Error: File {cpp2_file} not found"

    with open(cpp2_file, 'r') as f:
        cpp2_code = f.read()

    # Use flash model from quota configuration
    flash_endpoint = os.getenv("FLASH_ENDPOINT", "https://openrouter.ai/api/v1/chat/completions")
    flash_model_id = os.getenv("FLASH_MODEL_ID", "openai/gpt-4o-mini")

    # Initialize LCEL chat model with quota-configured endpoint
    model = ChatOpenAI(
        model=flash_model_id,
        temperature=0,
        base_url=flash_endpoint.replace("/chat/completions", ""),
        api_key=os.getenv("OPENROUTER_API_KEY", "fake_key_for_testing")
    )
    tools = [analyze_cpp2_template_error]
    model_with_tools = model.bind_tools(tools)

    # Create system message for cpp2 analysis
    system_msg = SystemMessage(content=f"""
You are a Cpp2 parser expert. Analyze the provided Cpp2 code for template declaration issues.
Use the analyze_cpp2_template_error tool to provide detailed analysis and fixes.
Current date: {datetime.now().date()}
""")

    # Create human message with the analysis request
    human_msg = HumanMessage(content=f"""
Analyze this Cpp2 code for template parsing issues:

Error message: {error_message}

Cpp2 code:
```cpp2
{cpp2_code}
```

Please use the analyze_cpp2_template_error tool to provide a detailed analysis.
""")

    messages = [system_msg, human_msg]

    print(f"🔍 Running LCEL analysis on {cpp2_file}")
    print("📊 Tracing LCEL events...")

    # Stream events with proper tracing
    config = {"configurable": {"session_id": f"cpp2_analysis_{Path(cpp2_file).stem}"}}

    async for event in model_with_tools.astream_events(messages, config, version="v2"):
        event_type = event.get("event", "")

        if event_type == "on_chat_model_start":
            print("🤖 LLM analysis starting...")

        elif event_type == "on_chat_model_stream":
            chunk = event.get("data", {}).get("chunk", {})
            if hasattr(chunk, 'content') and chunk.content:
                print(f"💭 LLM thinking: {chunk.content[:50]}...")

        elif event_type == "on_tool_start":
            tool_name = event.get("name", "")
            print(f"🔧 Tool starting: {tool_name}")

        elif event_type == "on_tool_end":
            tool_name = event.get("name", "")
            output = event.get("data", {}).get("output", "")
            print(f"✅ Tool completed: {tool_name}")
            print(f"📋 Tool output: {output}")

        elif event_type == "on_chat_model_end":
            print("🏁 LLM analysis completed")

    # Get final response
    response = await model_with_tools.ainvoke(messages)

    # Handle tool calls
    if response.tool_calls:
        print(f"\n🎯 LCEL Tool Calls: {len(response.tool_calls)}")

        for tool_call in response.tool_calls:
            tool_name = tool_call["name"]
            tool_args = tool_call["args"]

            print(f"Tool: {tool_name}")
            print(f"Args: {tool_args}")

            # Execute the tool
            if tool_name == "analyze_cpp2_template_error":
                result = analyze_cpp2_template_error.invoke(tool_args)
                print(f"Result: {result}")

                # Add tool result to conversation
                messages.append(response)
                messages.append(ToolMessage(content=result, tool_call_id=tool_call["id"]))

                # Get final response with tool results
                final_response = await model_with_tools.ainvoke(messages)
                return final_response.content

    return response.content

async def main():
    """Main entry point for proper LCEL trap"""

    if len(sys.argv) != 3:
        print("Usage: python3 proper_lcel_trap.py <cpp2_file> <output_file>")
        sys.exit(1)

    cpp2_file = sys.argv[1]
    output_file = sys.argv[2]

    try:
        # Run LCEL analysis with proper tracing
        result = await run_lcel_analysis(cpp2_file)

        # Write result
        with open(output_file, 'w') as f:
            f.write(result)

        print(f"✅ LCEL analysis complete. Results saved to {output_file}")
        print(f"📄 Result preview:\n{result[:200]}...")

        return 0

    except Exception as e:
        print(f"❌ LCEL analysis failed: {e}")
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)