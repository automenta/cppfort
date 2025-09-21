#!/usr/bin/env python3
"""MCP Debug Server to LCEL Grammar Integration
Connects MCP build failures to LCEL grammar improvement recommendations.
"""

import json
import subprocess
import sys
import requests
from typing import Dict, List, Any, Optional

class MCPLCELIntegrator:
    def __init__(self, nvidia_api_key: str, mcp_server_path: str):
        self.nvidia_api_key = nvidia_api_key
        self.mcp_server_path = mcp_server_path
        self.lcel_endpoint = "https://integrate.api.nvidia.com/v1/chat/completions"
        self.model = "moonshotai/kimi-k2-instruct-0905"

    def run_mcp_build_analysis(self, session_id: str = "grammar-analysis") -> Dict[str, Any]:
        """Run MCP build agenda and capture failures."""
        # Use the working command sequence from manual testing
        commands = [
            '{"cmd":"init"}',
            '{"cmd":"build_agenda","sess":"sess-1"}',
            '{"cmd":"build_next","sess":"sess-1"}',
            '{"cmd":"teardown","sess":"sess-1"}'
        ]

        mcp_input = "\n".join(commands) + "\n"

        try:
            result = subprocess.run(
                [self.mcp_server_path],
                input=mcp_input,
                text=True,
                capture_output=True,
                timeout=30
            )

            responses = []
            for line in result.stdout.strip().split('\n'):
                if line:
                    try:
                        responses.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue

            return {
                "success": True,
                "responses": responses,
                "stderr": result.stderr
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }

    def analyze_build_failure_with_lcel(self, mcp_response: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Send build failure to LCEL for grammar improvement analysis."""

        # Extract build failure details
        failures = []
        for response in mcp_response.get("responses", []):
            if response.get("status") == "failed":
                failures.append({
                    "target": response.get("target"),
                    "build_output": response.get("build_output", {}).get("output", "")
                })

        if not failures:
            return {"type": "no_failures", "message": "No build failures detected"}

        # Construct LCEL prompt
        failure_summary = "\n".join([
            f"Target: {f['target']}\nOutput: {f['build_output'][:500]}..."
            for f in failures
        ])

        prompt = f"""C++2 Grammar Improvement Analysis:

BUILD FAILURES:
{failure_summary}

Analyze these failures and recommend:
1. Grammar parser improvements
2. AST modifications needed
3. Tokenizer changes required
4. Specific .cpp2 syntax issues

Focus on grammar-level fixes rather than build system issues.

JSON Response:
{{
  "grammar_fixes": ["fix1", "fix2"],
  "ast_improvements": ["improvement1", "improvement2"],
  "tokenizer_changes": ["change1", "change2"],
  "priority": "high|medium|low",
  "next_steps": ["step1", "step2"]
}}"""

        headers = {
            "Authorization": f"Bearer {self.nvidia_api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.2,
            "max_tokens": 1024
        }

        try:
            response = requests.post(self.lcel_endpoint, headers=headers, json=payload, timeout=30)
            response.raise_for_status()

            lcel_data = response.json()
            content = lcel_data.get("choices", [{}])[0].get("message", {}).get("content", "")

            try:
                return json.loads(content)
            except json.JSONDecodeError:
                return {
                    "type": "lcel_raw_response",
                    "content": content
                }

        except Exception as e:
            return {
                "type": "lcel_error",
                "error": str(e)
            }

    def generate_grammar_improvement_plan(self, session_id: str = None) -> Dict[str, Any]:
        """Full MCP → LCEL integration workflow."""

        print("🔄 Running MCP build analysis...")
        mcp_result = self.run_mcp_build_analysis(session_id or f"grammar-{int(__import__('time').time())}")

        if not mcp_result["success"]:
            return {"error": "MCP analysis failed", "details": mcp_result}

        print("🤖 Analyzing with LCEL...")
        lcel_analysis = self.analyze_build_failure_with_lcel(mcp_result)

        return {
            "mcp_data": mcp_result,
            "lcel_analysis": lcel_analysis,
            "integration_complete": True
        }

def main():
    nvidia_api_key = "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"
    mcp_server = "./src/main/cpp2/stage1/parts/mcp_debug_server/build/mcp_debug_server"

    integrator = MCPLCELIntegrator(nvidia_api_key, mcp_server)

    session_id = sys.argv[1] if len(sys.argv) > 1 else None
    result = integrator.generate_grammar_improvement_plan(session_id)

    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()