#!/usr/bin/env python3
"""
LCEL-Enhanced MVP: Simple but powerful stack trace debugging
Using LCEL conveniences without architectural complexity
"""

import json
import subprocess
import sys
from typing import Dict, Any, Optional

# Minimal LCEL-style implementation (no dependencies needed)
class SimpleLCELChain:
    """Lightweight LCEL-inspired chain for robust LLM interaction"""

    def __init__(self):
        self.llm_endpoints = [
            {"name": "qwen", "cmd": "qwen --prompt '{prompt}'"},
            {"name": "gh_copilot", "cmd": "gh copilot explain '{prompt}'"},
            {"name": "local_llm", "cmd": "curl -X POST http://localhost:11434/api/generate -d '{{\"prompt\":\"{prompt}\"}}'"},
        ]
        self.retry_count = 3
        self.context_window = []

    def with_retries(self, func, *args, **kwargs):
        """LCEL-style retry logic"""
        for attempt in range(self.retry_count):
            try:
                result = func(*args, **kwargs)
                if result and "error" not in result.lower():
                    return result
            except Exception as e:
                if attempt == self.retry_count - 1:
                    raise
                print(f"Attempt {attempt + 1} failed, retrying...")
        return None

    def with_fallbacks(self, prompt: str) -> str:
        """LCEL-style fallback chain across multiple LLMs"""
        for endpoint in self.llm_endpoints:
            try:
                cmd = endpoint["cmd"].format(prompt=prompt.replace("'", "\\'"))
                result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
                if result.returncode == 0 and result.stdout:
                    print(f"✓ Got response from {endpoint['name']}")
                    return result.stdout
            except:
                print(f"✗ {endpoint['name']} unavailable, trying next...")
                continue
        return "All LLMs unavailable"

    def structured_prompt(self, error_context: Dict[str, Any]) -> str:
        """LCEL-style structured prompt generation"""
        return f"""
You are debugging a cpp2 compiler error. Analyze and provide a specific fix.

ERROR CONTEXT:
File: {error_context.get('file', 'unknown')}
Line: {error_context.get('line', 'unknown')}
Error: {error_context.get('error_msg', 'no error message')}

SOURCE CODE CONTEXT:
```cpp2
{error_context.get('source_context', 'no source available')}
```

STACK TRACE:
{error_context.get('stack_trace', 'no stack trace')}

TASK: Provide a SPECIFIC code fix. Format your response as:
1. PROBLEM: Brief description of the issue
2. FIX: Exact code to replace/add (with line numbers)
3. EXPLANATION: Why this fixes the problem

Be concrete and specific. No generic advice.
"""

class MCPDebugConnector:
    """Connect to MCP debug server with LCEL-style error handling"""

    def __init__(self):
        self.mcp_server = "build/mcp_debug_server"
        self.session_id = None
        self.chain = SimpleLCELChain()

    def capture_compilation_error(self, cpp2_file: str) -> Dict[str, Any]:
        """Capture Stage1 compilation error"""
        print(f"🔍 Attempting compilation of {cpp2_file}...")

        # Run Stage1 transpiler
        result = subprocess.run(
            f"./build/stage1_transpiler {cpp2_file}",
            shell=True,
            capture_output=True,
            text=True
        )

        if result.returncode == 0:
            return {"success": True, "message": "Compilation succeeded"}

        # Parse error output
        error_lines = result.stderr.split('\n')
        error_context = {
            "file": cpp2_file,
            "error_msg": "",
            "line": None,
            "stack_trace": result.stderr,
            "source_context": ""
        }

        # Extract error details
        for line in error_lines:
            if "error:" in line.lower():
                error_context["error_msg"] = line
                # Try to extract line number
                if "line" in line.lower():
                    try:
                        parts = line.split("line")[-1].split()[0]
                        error_context["line"] = int(parts.strip(":"))
                    except:
                        pass

        # Get source context if we have a line number
        if error_context["line"]:
            error_context["source_context"] = self.get_source_context(
                cpp2_file,
                error_context["line"]
            )

        return error_context

    def get_source_context(self, file: str, error_line: int, context: int = 5) -> str:
        """Get source code around error line"""
        try:
            with open(file, 'r') as f:
                lines = f.readlines()

            start = max(0, error_line - context - 1)
            end = min(len(lines), error_line + context)

            result = []
            for i in range(start, end):
                marker = ">>> " if i == error_line - 1 else "    "
                result.append(f"{i+1:4d}{marker}{lines[i].rstrip()}")

            return '\n'.join(result)
        except:
            return "Could not read source file"

    def analyze_with_llm(self, error_context: Dict[str, Any]) -> Dict[str, Any]:
        """Use LCEL chain to analyze error with multiple LLMs"""
        print("🤖 Analyzing error with LLM chain...")

        # Generate structured prompt
        prompt = self.chain.structured_prompt(error_context)

        # Use LCEL-style retry and fallback
        response = self.chain.with_retries(
            self.chain.with_fallbacks,
            prompt
        )

        # Parse LLM response
        analysis = self.parse_llm_response(response)

        return analysis

    def parse_llm_response(self, response: str) -> Dict[str, Any]:
        """Parse LLM response for actionable fix"""
        result = {
            "problem": "",
            "fix": "",
            "explanation": "",
            "raw_response": response
        }

        lines = response.split('\n')
        current_section = None

        for line in lines:
            if "PROBLEM:" in line.upper():
                current_section = "problem"
                result["problem"] = line.split(":", 1)[1].strip() if ":" in line else ""
            elif "FIX:" in line.upper():
                current_section = "fix"
                result["fix"] = line.split(":", 1)[1].strip() if ":" in line else ""
            elif "EXPLANATION:" in line.upper():
                current_section = "explanation"
                result["explanation"] = line.split(":", 1)[1].strip() if ":" in line else ""
            elif current_section:
                result[current_section] += "\n" + line

        return result

    def apply_fix(self, file: str, fix_suggestion: str) -> bool:
        """Apply suggested fix to file"""
        print(f"\n📝 Suggested fix:\n{fix_suggestion}")

        response = input("\nApply this fix? [y/n]: ")
        if response.lower() != 'y':
            return False

        # This is where we'd apply the actual fix
        # For MVP, just show what would be done
        print("✅ Fix would be applied (implementation pending)")
        return True

def main():
    """Main execution flow with LCEL enhancements"""
    if len(sys.argv) < 2:
        print("Usage: ./lcel_enhanced_mvp.py <cpp2_file>")
        sys.exit(1)

    cpp2_file = sys.argv[1]
    connector = MCPDebugConnector()

    print(f"""
╔══════════════════════════════════════════════════════╗
║  LCEL-Enhanced Stack Trace Debugging MVP             ║
║  Using retry chains, fallbacks, and structured prompts║
╚══════════════════════════════════════════════════════╝
    """)

    # Capture compilation error
    error_context = connector.capture_compilation_error(cpp2_file)

    if error_context.get("success"):
        print("✅ No errors found - compilation succeeded!")
        return

    print(f"\n❌ Compilation failed!")
    print(f"Error: {error_context.get('error_msg', 'Unknown error')}")

    # Analyze with LLM using LCEL patterns
    analysis = connector.analyze_with_llm(error_context)

    print("\n🔍 Analysis Results:")
    print(f"Problem: {analysis['problem']}")
    print(f"Fix: {analysis['fix']}")
    print(f"Explanation: {analysis['explanation']}")

    # Apply fix if approved
    if analysis['fix'] and connector.apply_fix(cpp2_file, analysis['fix']):
        # Re-run compilation
        print("\n🔄 Re-running compilation...")
        result = connector.capture_compilation_error(cpp2_file)
        if result.get("success"):
            print("✅ SUCCESS: Compilation now succeeds!")
        else:
            print("❌ Compilation still failing - may need manual intervention")

if __name__ == "__main__":
    main()