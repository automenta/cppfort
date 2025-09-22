#!/usr/bin/env python3
"""MCP Debug Server to LCEL Grammar Integration
Connects MCP build failures to LCEL grammar improvement recommendations.
"""

import json
import subprocess
import sys
import os
from typing import Dict, List, Any, Optional
from pathlib import Path

# Global flag for LCEL availability
LCEL_AVAILABLE = False

print("🔥 Script top-level execution confirmed", file=sys.stderr)

class MCPLCELIntegrator:
    def __init__(self, nvidia_api_key: str, mcp_server_path: str):
        print("🔧 __init__ called", file=sys.stderr)
        self.nvidia_api_key = nvidia_api_key
        self.mcp_server_path = mcp_server_path
        self.lcel_endpoint = "https://integrate.api.nvidia.com/v1/chat/completions"
        self.model = "moonshotai/kimi-k2-instruct-0905"

        # Local LCEL setup
        local_lcel_available = False
        self.llm = None
        self.grammar_chain = None
        self.test_chain = None

        try:
            print("🔄 Attempting LCEL imports...", file=sys.stderr)
            from langchain.schema.runnable import RunnableParallel, RunnablePassthrough, RunnableLambda
            from langchain.prompts import PromptTemplate
            from langchain_nvidia_ai_endpoints import ChatNVIDIA
            from langchain_core.output_parsers import JsonOutputParser
            local_lcel_available = True
            print("✅ LCEL imports successful", file=sys.stderr)
        except ImportError as e:
            print(f"⚠️ LCEL import failed: {e}, using HTTP fallback", file=sys.stderr)
            local_lcel_available = False

        if local_lcel_available:
            try:
                print("🔄 Initializing LCEL model...", file=sys.stderr)
                self.llm = ChatNVIDIA(
                    model="moonshotai/kimi-k2-instruct-0905",
                    api_key=nvidia_api_key,
                    temperature=0.2,
                    top_p=0.8,
                    max_completion_tokens=512  # Fixed deprecation
                )
                print("✅ LCEL model created successfully", file=sys.stderr)
                
                # Setup basic test chain
                print("🔄 Setting up basic LCEL test chain...", file=sys.stderr)
                self._setup_basic_lcel_chain()
                print("✅ Basic LCEL test chain setup complete", file=sys.stderr)
            except Exception as e:
                print(f"❌ LCEL initialization failed: {str(e)}", file=sys.stderr)
                import traceback
                traceback.print_exc(file=sys.stderr)
                local_lcel_available = False
        else:
            print("⚠️ Using HTTP fallback (LCEL not available)", file=sys.stderr)

        # Set global flag for consistency
        global LCEL_AVAILABLE
        LCEL_AVAILABLE = local_lcel_available

    def _setup_basic_lcel_chain(self):
        """Setup a simple single-chain for testing"""

        from langchain.prompts import PromptTemplate  # Local import
        from langchain_core.output_parsers import JsonOutputParser  # Local import for parser

        test_prompt = PromptTemplate.from_template("""
        Test prompt for LCEL functionality.

        Input: {input_text}

        Respond with JSON: {{"status": "success", "message": "LCEL working", "analysis": "basic test"}}
        """)

        self.test_chain = (
            test_prompt 
            | self.llm 
            | JsonOutputParser()
        )

        print("✅ Test chain fully constructed", file=sys.stderr)

    def generate_grammar_improvement_plan(self, session_id: str = None) -> Dict[str, Any]:
        """Full MCP → LCEL integration workflow."""

        print(f"🔄 generate_grammar_improvement_plan called with session: {session_id}", file=sys.stderr)
        
        # MCP test mode
        if session_id == "mcp-test":
            print("🧪 Entering MCP test mode (isolated subprocess test)...", file=sys.stderr)
            mcp_result = self.run_mcp_build_analysis("mcp-test-sess")
            return {
                "mcp_test": mcp_result,
                "note": "MCP isolation test"
            }
        
        # Simple LCEL test mode - skip MCP, run basic LCEL
        if session_id == "test-session":
            print("🧪 Entering LCEL test mode (skipping MCP)...", file=sys.stderr)
            
            try:
                print("🤖 Running basic LCEL test chain...", file=sys.stderr)
                test_result = self.test_chain.invoke({
                    "input_text": "Test Cpp2 failure: parser error on namespace declaration"
                })
                print(f"✅ Test chain result: {test_result}", file=sys.stderr)
                
                return {
                    "mcp_data": {"success": True, "note": "Test mode - MCP skipped"},
                    "lcel_analysis": test_result,
                    "integration_complete": True,
                    "test_mode": True
                }
            except Exception as e:
                print(f"❌ Test chain failed: {str(e)}", file=sys.stderr)
                import traceback
                traceback.print_exc(file=sys.stderr)
                return {"error": f"LCEL test failed: {str(e)}"}

        print("🔄 Running full MCP + LCEL analysis...", file=sys.stderr)
        mcp_result = self.run_mcp_build_analysis(session_id or f"grammar-{int(__import__('time').time())}")

        if not mcp_result["success"]:
            print(f"❌ MCP analysis failed: {mcp_result.get('error', 'Unknown error')}", file=sys.stderr)
            return {"error": "MCP analysis failed", "details": mcp_result}

        print("🤖 Analyzing with LCEL...", file=sys.stderr)
        lcel_analysis = self.analyze_build_failure_with_lcel(mcp_result)

        return {
            "mcp_data": mcp_result,
            "lcel_analysis": lcel_analysis,
            "integration_complete": True
        }

    def analyze_build_failure_with_lcel(self, mcp_response: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Send build failure to LCEL for grammar improvement analysis."""

        print("🔍 analyze_build_failure_with_lcel called", file=sys.stderr)

        # Extract build failure details
        failures = []
        for response in mcp_response.get("responses", []):
            if response.get("status") == "failed":
                failures.append({
                    "target": response.get("target"),
                    "build_output": response.get("build_output", {}).get("output", "")
                })

        if not failures:
            print("ℹ️ No failures found for analysis", file=sys.stderr)
            return {"type": "no_failures", "message": "No build failures detected"}

        # Construct input for LCEL
        failure_summary = "\n".join([
            f"Target: {f['target']}\nOutput: {f['build_output'][:500]}..."
            for f in failures
        ])

        print(f"🤖 Running LCEL build analysis on {len(failures)} failures...", file=sys.stderr)

        if LCEL_AVAILABLE:
            try:
                # Use basic test chain for now
                result = self.test_chain.invoke({
                    "input_text": failure_summary[:1000]  # Limit for test
                })
                print(f"✅ Build analysis result: {result}", file=sys.stderr)
                return result
            except Exception as e:
                print(f"❌ Build chain failed: {e}", file=sys.stderr)
                import traceback
                traceback.print_exc(file=sys.stderr)
                return self._analyze_with_http_build(failure_summary)
        else:
            return self._analyze_with_http_build(failure_summary)

    def _analyze_with_http_build(self, failure_summary: str) -> Dict[str, Any]:
        """HTTP fallback for build analysis"""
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

        import requests
        try:
            response = requests.post(self.lcel_endpoint, headers=headers, json=payload, timeout=30)
            response.raise_for_status()

            lcel_data = response.json()
            content = lcel_data.get("choices", [{}])[0].get("message", {}).get("content", "")

            try:
                return json.loads(content)
            except json.JSONDecodeError:
                return {
                    "type": "http_raw_response",
                    "content": content
                }

        except Exception as e:
            return {
                "type": "http_error",
                "error": str(e)
            }

    def analyze_failure_log_with_lcel(self, failure_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Analyze a specific failure log with LCEL for grammar improvements."""

        # Extract failure details from the structured data
        build_failure = failure_data.get("build_failure", {})
        error_log = build_failure.get("error_log", "")
        target_name = build_failure.get("target_name", "unknown")
        failure_context = failure_data.get("failure_context", {})

        if not error_log:
            return {"type": "no_error_log", "message": "No error log provided for analysis"}

        print(f"🤖 Running parallel LCEL analysis for {target_name}...", file=sys.stderr)

        if LCEL_AVAILABLE:
            try:
                # Use parallel chain for multi-dimensional analysis
                result = self.parallel_chain.invoke({
                    "test_file": target_name,
                    "error_log": error_log[:1500],
                    "failure_summary": error_log[:1000]
                })

                # Add context
                result["failure_context"] = failure_context

                print(f"✅ Parallel LCEL analysis complete for {target_name}", file=sys.stderr)
                return result

            except Exception as e:
                print(f"❌ LCEL parallel chain failed: {e}, falling back to single chain", file=sys.stderr)
                try:
                    # Fallback to single grammar chain
                    result = self.grammar_chain.invoke({
                        "test_file": target_name,
                        "error_log": error_log[:1500]
                    })
                    result["failure_context"] = failure_context
                    result["analysis_method"] = "single_lcel_fallback"
                    return result
                except Exception as fallback_e:
                    print(f"❌ Fallback also failed: {fallback_e}, using HTTP", file=sys.stderr)
                    # Fall back to HTTP request
                    return self._analyze_with_http(failure_data)
        else:
            # Direct HTTP fallback
            return self._analyze_with_http(failure_data)

    def _analyze_with_http(self, failure_data: Dict[str, Any]) -> Dict[str, Any]:
        """Fallback HTTP analysis method"""
        # Extract failure details
        build_failure = failure_data.get("build_failure", {})
        error_log = build_failure.get("error_log", "")
        target_name = build_failure.get("target_name", "unknown")
        failure_context = failure_data.get("failure_context", {})

        prompt = f"""Cpp2 Grammar Failure Analysis:

TARGET: {target_name}
SESSION: {failure_context.get('session_id', 'unknown')}
FAILURE TYPE: {failure_context.get('failure_type', 'unknown')}
TIMESTAMP: {failure_context.get('timestamp', 'unknown')}

ERROR LOG:
{error_log[:1500]}

Analyze this specific transpilation/compilation failure and recommend:
1. Grammar parser fixes needed
2. AST generation improvements
3. Tokenizer modifications required
4. Specific Cpp2 syntax pattern issues
5. Build system integration fixes

Focus on actionable grammar-level fixes.

JSON Response:
{{
  "grammar_fixes": ["specific fix 1", "specific fix 2"],
  "ast_improvements": ["improvement 1", "improvement 2"],
  "tokenizer_changes": ["change 1", "change 2"],
  "build_system_fixes": ["fix 1", "fix 2"],
  "priority": "high|medium|low",
  "next_steps": ["step 1", "step 2"],
  "error_category": "parse_error|syntax_error|missing_rule|build_error|other"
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

        import requests
        try:
            response = requests.post(self.lcel_endpoint, headers=headers, json=payload, timeout=30)
            response.raise_for_status()

            lcel_data = response.json()
            content = lcel_data.get("choices", [{}])[0].get("message", {}).get("content", "")

            try:
                result = json.loads(content)
                result["failure_context"] = failure_context
                result["analysis_method"] = "http_fallback"
                return result
            except json.JSONDecodeError:
                return {
                    "type": "http_raw_response",
                    "content": content,
                    "failure_context": failure_context
                }

        except Exception as e:
            return {
                "type": "http_error",
                "error": str(e),
                "failure_context": failure_context
            }

    def run_mcp_build_analysis(self, session_id: str) -> Dict[str, Any]:
        """Run MCP build agenda and capture failures."""
        print(f"🔄 Starting MCP analysis for session {session_id}", file=sys.stderr)
        
        # Use the working command sequence from manual testing
        commands = [
            '{"cmd":"init"}',
            f'{{"cmd":"build_agenda","sess":"{session_id}"}}',
            f'{{"cmd":"build_next","sess":"{session_id}"}}',
            f'{{"cmd":"teardown","sess":"{session_id}"}}'
        ]

        mcp_input = "\n".join(commands) + "\n"
        print(f"📤 Sending {len(commands)} commands to MCP server", file=sys.stderr)

        try:
            print(f"🚀 Executing subprocess with path: {self.mcp_server_path}", file=sys.stderr)
            result = subprocess.run(
                [self.mcp_server_path],
                input=mcp_input,
                text=True,
                capture_output=True,
                timeout=30
            )
            print(f"📥 MCP subprocess completed with return code {result.returncode}", file=sys.stderr)
            print(f"📄 MCP stdout preview: {result.stdout[:200]}...", file=sys.stderr)

            responses = []
            for line in result.stdout.strip().split('\n'):
                if line:
                    try:
                        responses.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue

            print(f"📊 Parsed {len(responses)} MCP responses", file=sys.stderr)

            return {
                "success": True,
                "responses": responses,
                "stderr": result.stderr
            }
        except subprocess.TimeoutExpired:
            print("⏰ MCP subprocess timed out after 30s", file=sys.stderr)
            return {
                "success": False,
                "error": "MCP timeout"
            }
        except Exception as e:
            print(f"❌ MCP subprocess error: {str(e)}", file=sys.stderr)
            import traceback
            traceback.print_exc(file=sys.stderr)
            return {
                "success": False,
                "error": str(e)
            }

def main():
    try:
        print("🚀 Starting MCPLCELIntegrator main()", file=sys.stderr)
        nvidia_api_key = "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"
        mcp_server = "./src/main/cpp2/stage1/parts/mcp_debug_server/build/mcp_debug_server"

        print("🔧 Creating integrator instance...", file=sys.stderr)
        integrator = MCPLCELIntegrator(nvidia_api_key, mcp_server)
        print("✅ Integrator created", file=sys.stderr)

        session_id = sys.argv[1] if len(sys.argv) > 1 else None
        print(f"📝 Session ID: {session_id}", file=sys.stderr)

        # Check if we have structured failure data to analyze
        if len(sys.argv) > 1 and sys.argv[1].startswith("marathon-lcel-"):
            # This is a marathon failure analysis request
            position = sys.argv[1].replace("marathon-lcel-", "")
            failure_data_file = f"/tmp/marathon_lcel_input_{position}.json"

            if os.path.exists(failure_data_file):
                try:
                    with open(failure_data_file, 'r') as f:
                        failure_data = json.load(f)

                    print(f"🔄 Analyzing marathon failure at position {position}...", file=sys.stderr)
                    result = integrator.analyze_failure_log_with_lcel(failure_data)

                    # Ensure we always output valid JSON
                    if isinstance(result, dict):
                        print(json.dumps(result, indent=2))
                    else:
                        print(json.dumps({
                            "type": "invalid_result",
                            "error": "Analysis returned non-dict result",
                            "raw_result": str(result)
                        }))

                    return
                except json.JSONDecodeError as e:
                    print(json.dumps({
                        "type": "json_parse_error",
                        "error": f"Failed to parse failure data JSON: {e}",
                        "file": failure_data_file
                    }))
                    return
                except Exception as e:
                    print(json.dumps({
                        "type": "file_error",
                        "error": f"Failed to load failure data: {e}",
                        "file": failure_data_file
                    }))
                    return
            else:
                print(json.dumps({
                    "type": "file_not_found",
                    "error": f"Failure data file not found: {failure_data_file}"
                }))
                return

        # Default behavior: run full MCP analysis
        print("🔄 Running default MCP + LCEL analysis", file=sys.stderr)
        result = integrator.generate_grammar_improvement_plan(session_id)
        print(json.dumps(result, indent=2))
    except Exception as e:
        print(f"💥 Fatal error in main: {str(e)}", file=sys.stderr)
        import traceback
        traceback.print_exc(file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()