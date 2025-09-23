#!/usr/bin/env python3
"""MCP Debug Server to LCEL Grammar Integration
Connects MCP build failures to LCEL grammar improvement recommendations.
"""

import json
import subprocess
import sys
import os
import time
from typing import Dict, List, Any, Optional
from pathlib import Path

# Global flag for LCEL availability
LCEL_AVAILABLE = False

print("🔥 Script top-level execution confirmed", file=sys.stderr)

class MCPConversationState:
    """Manages MCP conversation state and expert consensus building."""

    def __init__(self, session_id: str):
        self.session_id = session_id
        self.expert_analyses = {}
        self.consensus_weights = {}
        self.conversation_history = []
        self.analysis_context = {}

    def add_expert_analysis(self, expert_type: str, analysis: Dict[str, Any], confidence: float):
        """Add analysis from a specific expert with confidence weighting."""
        self.expert_analyses[expert_type] = {
            "analysis": analysis,
            "confidence": confidence,
            "timestamp": time.time()
        }

    def build_consensus(self) -> Dict[str, Any]:
        """Build weighted consensus from all expert analyses."""
        if not self.expert_analyses:
            return {"error": "No expert analyses available for consensus"}

        consensus = {
            "expert_count": len(self.expert_analyses),
            "consensus_method": "weighted_average",
            "final_recommendations": [],
            "expert_breakdown": {}
        }

        # Aggregate recommendations by priority and confidence
        priority_scores = {"high": 0, "medium": 0, "low": 0}
        all_fixes = []
        all_improvements = []

        for expert_type, expert_data in self.expert_analyses.items():
            analysis = expert_data["analysis"]
            confidence = expert_data["confidence"]

            # Weight the priority based on confidence
            priority = analysis.get("priority", "medium")
            priority_scores[priority] += confidence

            # Collect fixes with confidence weighting
            for fix in analysis.get("grammar_fixes", []):
                all_fixes.append({"fix": fix, "expert": expert_type, "confidence": confidence})

            for improvement in analysis.get("ast_improvements", []):
                all_improvements.append({"improvement": improvement, "expert": expert_type, "confidence": confidence})

            consensus["expert_breakdown"][expert_type] = {
                "confidence": confidence,
                "priority": priority,
                "fixes_count": len(analysis.get("grammar_fixes", [])),
                "improvements_count": len(analysis.get("ast_improvements", []))
            }

        # Build final consensus priority
        max_priority = max(priority_scores.items(), key=lambda x: x[1])
        consensus["consensus_priority"] = max_priority[0]
        consensus["priority_confidence"] = max_priority[1] / len(self.expert_analyses)

        # Sort and select top recommendations
        all_fixes.sort(key=lambda x: x["confidence"], reverse=True)
        all_improvements.sort(key=lambda x: x["confidence"], reverse=True)

        consensus["final_recommendations"] = {
            "top_grammar_fixes": [f["fix"] for f in all_fixes[:3]],
            "top_ast_improvements": [i["improvement"] for i in all_improvements[:3]],
            "consensus_confidence": sum(e["confidence"] for e in self.expert_analyses.values()) / len(self.expert_analyses)
        }

        return consensus

class MCPLCELIntegrator:
    def __init__(self, nvidia_api_key: str, mcp_server_path: str):
        print("🔧 __init__ called", file=sys.stderr)
        self.nvidia_api_key = nvidia_api_key
        self.mcp_server_path = mcp_server_path
        self.lcel_endpoint = "https://integrate.api.nvidia.com/v1/chat/completions"
        self.model = "moonshotai/kimi-k2-instruct-0905"

        # Expert analysis configuration
        self.expert_types = {
            "compiler_architect": {"confidence_base": 0.9, "specializes": ["grammar_fixes", "ast_improvements"]},
            "security_analyst": {"confidence_base": 0.85, "specializes": ["memory_safety", "bounds_checking"]},
            "performance_engineer": {"confidence_base": 0.8, "specializes": ["optimization", "tokenizer_performance"]},
            "syntax_specialist": {"confidence_base": 0.95, "specializes": ["parsing_errors", "syntax_validation"]}
        }

        # Local LCEL setup
        local_lcel_available = False
        self.llm = None
        self.grammar_chain = None
        self.test_chain = None
        self.expert_chains = {}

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

                # Setup expert analysis chains
                print("🔄 Setting up expert analysis chains...", file=sys.stderr)
                self._setup_expert_chains()
                print("✅ Expert analysis chains setup complete", file=sys.stderr)
            except Exception as e:
                print(f"❌ LCEL initialization failed: {str(e)}", file=sys.stderr)
                import traceback
                traceback.print_exc(file=sys.stderr)
                local_lcel_available = False
                # Reset chains to None to prevent AttributeError
                self.llm = None
                self.test_chain = None
                self.expert_chains = {}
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

    def _setup_expert_chains(self):
        """Setup specialized LCEL chains for each expert type."""

        from langchain.prompts import PromptTemplate
        from langchain_core.output_parsers import JsonOutputParser
        from langchain.schema.runnable import RunnableParallel, RunnableLambda

        # Expert-specific prompts
        expert_prompts = {
            "compiler_architect": PromptTemplate.from_template("""
            You are a compiler architect expert analyzing C++2 transpilation failures.
            Focus on grammar parser design and AST generation improvements.

            FAILURE ANALYSIS:
            Target: {target_name}
            Error Log: {error_log}
            Context: {failure_context}

            Provide expert analysis focusing on:
            1. Grammar parser improvements needed
            2. AST generation enhancements
            3. Token recognition patterns
            4. Parser state machine optimizations

            Respond with JSON:
            {{
              "expert_type": "compiler_architect",
              "grammar_fixes": ["fix1", "fix2", "fix3"],
              "ast_improvements": ["improvement1", "improvement2"],
              "parser_optimizations": ["opt1", "opt2"],
              "priority": "high|medium|low",
              "confidence": 0.85,
              "reasoning": "Brief explanation of analysis"
            }}
            """),

            "security_analyst": PromptTemplate.from_template("""
            You are a security analyst expert analyzing C++2 transpilation failures.
            Focus on memory safety and bounds checking issues.

            FAILURE ANALYSIS:
            Target: {target_name}
            Error Log: {error_log}
            Context: {failure_context}

            Provide expert analysis focusing on:
            1. Memory safety violations
            2. Buffer overflow potential
            3. Bounds checking failures
            4. Safe transpilation patterns

            Respond with JSON:
            {{
              "expert_type": "security_analyst",
              "memory_safety_fixes": ["fix1", "fix2"],
              "bounds_check_improvements": ["check1", "check2"],
              "security_patterns": ["pattern1", "pattern2"],
              "priority": "high|medium|low",
              "confidence": 0.85,
              "reasoning": "Brief explanation of security analysis"
            }}
            """),

            "performance_engineer": PromptTemplate.from_template("""
            You are a performance engineer expert analyzing C++2 transpilation failures.
            Focus on optimization and performance-critical parsing.

            FAILURE ANALYSIS:
            Target: {target_name}
            Error Log: {error_log}
            Context: {failure_context}

            Provide expert analysis focusing on:
            1. Tokenizer performance issues
            2. Parse tree optimization
            3. Memory allocation patterns
            4. Compilation speed improvements

            Respond with JSON:
            {{
              "expert_type": "performance_engineer",
              "tokenizer_optimizations": ["opt1", "opt2"],
              "parse_performance_fixes": ["fix1", "fix2"],
              "memory_optimizations": ["mem1", "mem2"],
              "priority": "high|medium|low",
              "confidence": 0.80,
              "reasoning": "Brief explanation of performance analysis"
            }}
            """),

            "syntax_specialist": PromptTemplate.from_template("""
            You are a syntax specialist expert analyzing C++2 transpilation failures.
            Focus on parsing errors and syntax validation.

            FAILURE ANALYSIS:
            Target: {target_name}
            Error Log: {error_log}
            Context: {failure_context}

            Provide expert analysis focusing on:
            1. Syntax error patterns
            2. Grammar rule violations
            3. Token sequence issues
            4. Language construct validation

            Respond with JSON:
            {{
              "expert_type": "syntax_specialist",
              "syntax_fixes": ["fix1", "fix2", "fix3"],
              "grammar_rule_improvements": ["rule1", "rule2"],
              "validation_enhancements": ["val1", "val2"],
              "priority": "high|medium|low",
              "confidence": 0.95,
              "reasoning": "Brief explanation of syntax analysis"
            }}
            """)
        }

        # Build expert chains
        for expert_type, prompt in expert_prompts.items():
            self.expert_chains[expert_type] = (
                prompt
                | self.llm
                | JsonOutputParser()
            )

        print(f"✅ Created {len(self.expert_chains)} expert analysis chains", file=sys.stderr)

    def _run_parallel_expert_analysis(self, target_name: str, error_log: str, failure_context: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        """Run parallel expert analysis using LCEL chains."""

        from langchain.schema.runnable import RunnableParallel
        import asyncio

        analysis_input = {
            "target_name": target_name,
            "error_log": error_log[:1500],  # Limit for performance
            "failure_context": str(failure_context)
        }

        expert_results = {}

        # Run experts in parallel for better performance
        try:
            print("🔄 Building parallel expert analysis runnable...", file=sys.stderr)

            # Create parallel runnable with all expert chains
            parallel_experts = RunnableParallel(**self.expert_chains)

            print("⚡ Executing parallel expert analysis...", file=sys.stderr)
            results = parallel_experts.invoke(analysis_input)

            # Process results from each expert
            for expert_type, result in results.items():
                try:
                    if isinstance(result, dict):
                        expert_results[expert_type] = result
                        print(f"✅ {expert_type}: analysis complete", file=sys.stderr)
                    else:
                        expert_results[expert_type] = {"error": f"Invalid result type: {type(result)}"}
                        print(f"⚠️ {expert_type}: invalid result type", file=sys.stderr)
                except Exception as e:
                    expert_results[expert_type] = {"error": f"Processing failed: {str(e)}"}
                    print(f"❌ {expert_type}: processing failed - {e}", file=sys.stderr)

        except Exception as e:
            print(f"❌ Parallel expert analysis failed: {e}", file=sys.stderr)
            import traceback
            traceback.print_exc(file=sys.stderr)

            # Fallback: run experts sequentially
            print("🔄 Falling back to sequential expert analysis...", file=sys.stderr)
            expert_results = self._run_sequential_expert_analysis(target_name, error_log, failure_context)

        return expert_results

    def _run_sequential_expert_analysis(self, target_name: str, error_log: str, failure_context: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        """Fallback sequential expert analysis if parallel execution fails."""

        analysis_input = {
            "target_name": target_name,
            "error_log": error_log[:1500],
            "failure_context": str(failure_context)
        }

        expert_results = {}

        for expert_type, expert_chain in self.expert_chains.items():
            try:
                print(f"🔄 Running {expert_type} analysis...", file=sys.stderr)
                result = expert_chain.invoke(analysis_input)
                expert_results[expert_type] = result
                print(f"✅ {expert_type}: sequential analysis complete", file=sys.stderr)
            except Exception as e:
                expert_results[expert_type] = {"error": f"Sequential analysis failed: {str(e)}"}
                print(f"❌ {expert_type}: sequential analysis failed - {e}", file=sys.stderr)

        return expert_results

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

            if not LCEL_AVAILABLE or self.test_chain is None:
                print("⚠️ LCEL not available, using HTTP fallback for test", file=sys.stderr)
                return self._analyze_with_http_fallback(
                    "test_target",
                    "Test Cpp2 failure: parser error on namespace declaration",
                    {"session_id": session_id, "test_mode": True}
                )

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
        """Analyze a specific failure log using MCP turn-taking for LCEL analysis."""

        # Extract failure details from the structured data
        build_failure = failure_data.get("build_failure", {})
        error_log = build_failure.get("error_log", "")
        target_name = build_failure.get("target_name", "unknown")
        failure_context = failure_data.get("failure_context", {})

        if not error_log:
            return {"type": "no_error_log", "message": "No error log provided for analysis"}

        print(f"🤖 Starting MCP turn-taking session for {target_name}...", file=sys.stderr)

        # Use MCP for turn-taking instead of direct LLM calls
        return self._analyze_via_mcp_turns(target_name, error_log, failure_context)

    def _analyze_via_mcp_turns(self, target_name: str, error_log: str, failure_context: Dict[str, Any]) -> Dict[str, Any]:
        """Use MCP session management for structured turn-taking with parallel expert analysis."""

        session_id = f"lcel-analysis-{int(time.time())}"
        print(f"🔄 Creating MCP session {session_id} for turn-based expert analysis", file=sys.stderr)

        # Create conversation state for expert consensus
        conversation_state = MCPConversationState(session_id)
        conversation_state.analysis_context = {
            "target_name": target_name,
            "error_log": error_log,
            "failure_context": failure_context
        }

        # First: Standard MCP conversation protocol
        conversation_commands = [
            f'{{"cmd":"init","client":"lcel-analyzer","session":"{session_id}"}}',
            f'{{"cmd":"start_conversation","sess":"{session_id}","context":{{"target":"{target_name}","error_type":"failure_analysis"}}}}',
            f'{{"cmd":"add_context","sess":"{session_id}","type":"error_log","content":"{error_log[:800].replace('"', '\\"')}"}}',
            f'{{"cmd":"request_analysis","sess":"{session_id}","analysis_type":"multi_expert_analysis","priority":"high"}}',
            f'{{"cmd":"get_response","sess":"{session_id}"}}',
            f'{{"cmd":"end_conversation","sess":"{session_id}"}}',
            f'{{"cmd":"teardown","sess":"{session_id}"}}'
        ]

        mcp_input = "\n".join(conversation_commands) + "\n"
        print(f"📤 Sending {len(conversation_commands)} turn-taking commands to MCP", file=sys.stderr)

        try:
            result = subprocess.run(
                [self.mcp_server_path],
                input=mcp_input,
                text=True,
                capture_output=True,
                timeout=45  # Longer timeout for conversation
            )

            print(f"📥 MCP conversation completed with return code {result.returncode}", file=sys.stderr)

            # Parse MCP conversation responses
            conversation_responses = []
            for line in result.stdout.strip().split('\n'):
                if line:
                    try:
                        conversation_responses.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue

            print(f"💬 Parsed {len(conversation_responses)} conversation turns", file=sys.stderr)

            # Extract initial MCP analysis result
            mcp_analysis = self._extract_analysis_from_conversation(conversation_responses, target_name, failure_context)

            # Second: Run parallel expert analysis using LCEL if available
            if LCEL_AVAILABLE and self.expert_chains:
                print(f"🧠 Running parallel expert analysis with {len(self.expert_chains)} experts...", file=sys.stderr)
                expert_results = self._run_parallel_expert_analysis(target_name, error_log, failure_context)

                # Build expert consensus
                for expert_type, expert_result in expert_results.items():
                    if "error" not in expert_result:
                        confidence = expert_result.get("confidence", self.expert_types[expert_type]["confidence_base"])
                        conversation_state.add_expert_analysis(expert_type, expert_result, confidence)

                if conversation_state.expert_analyses:
                    consensus = conversation_state.build_consensus()
                    print(f"✅ Expert consensus built from {consensus['expert_count']} experts", file=sys.stderr)

                    # Combine MCP analysis with expert consensus
                    return {
                        "analysis_method": "mcp_with_expert_consensus",
                        "mcp_analysis": mcp_analysis,
                        "expert_consensus": consensus,
                        "session_id": session_id,
                        "conversation_turns": len(conversation_responses),
                        "total_experts": len(expert_results),
                        "success_experts": len(conversation_state.expert_analyses)
                    }
                else:
                    print("⚠️ No expert analyses succeeded, returning MCP analysis only", file=sys.stderr)
                    return mcp_analysis
            else:
                print("ℹ️ LCEL not available, returning MCP analysis only", file=sys.stderr)
                return mcp_analysis

        except subprocess.TimeoutExpired:
            print("⏰ MCP conversation timed out, falling back to HTTP", file=sys.stderr)
            return self._analyze_with_http_fallback(target_name, error_log, failure_context)
        except Exception as e:
            print(f"❌ MCP conversation failed: {e}, falling back to HTTP", file=sys.stderr)
            return self._analyze_with_http_fallback(target_name, error_log, failure_context)

    def _extract_analysis_from_conversation(self, conversation_responses: List[Dict], target_name: str, failure_context: Dict) -> Dict[str, Any]:
        """Extract the final analysis result from MCP conversation turns."""

        # Look for analysis response in conversation
        for response in reversed(conversation_responses):  # Check latest responses first
            if response.get("cmd") == "analysis_response" or response.get("type") == "analysis_result":
                analysis = response.get("analysis", {})
                if analysis:
                    analysis["failure_context"] = failure_context
                    analysis["analysis_method"] = "mcp_turn_taking"
                    analysis["conversation_turns"] = len(conversation_responses)
                    print(f"✅ Extracted analysis from MCP conversation: {len(analysis)} fields", file=sys.stderr)
                    return analysis

        # If no structured analysis found, create summary from conversation
        print("📝 No structured analysis found, creating summary from conversation", file=sys.stderr)
        return {
            "type": "mcp_conversation_summary",
            "target": target_name,
            "conversation_turns": len(conversation_responses),
            "failure_context": failure_context,
            "analysis_method": "mcp_turn_taking",
            "grammar_fixes": ["MCP conversation analysis available"],
            "priority": "medium",
            "next_steps": ["Review MCP conversation log for detailed analysis"]
        }

    def _analyze_with_http_fallback(self, target_name: str, error_log: str, failure_context: Dict) -> Dict[str, Any]:
        """HTTP fallback when MCP turn-taking fails."""
        print(f"🔄 Using HTTP fallback for {target_name}", file=sys.stderr)

        # Create failure_data structure for existing HTTP method
        failure_data = {
            "build_failure": {
                "error_log": error_log,
                "target_name": target_name
            },
            "failure_context": failure_context
        }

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

        # Check if we're being called to analyze a log file directly
        if len(sys.argv) > 1 and sys.argv[1].endswith('.log'):
            log_file_path = sys.argv[1]
            print(f"🔍 Analyzing log file: {log_file_path}", file=sys.stderr)

            try:
                with open(log_file_path, 'r') as f:
                    log_content = f.read()

                # Extract target name from log file path
                target_name = Path(log_file_path).stem

                # Create failure context from log file metadata
                failure_context = {
                    "log_file": log_file_path,
                    "timestamp": os.path.getmtime(log_file_path),
                    "failure_type": "compilation_error" if "error:" in log_content else "unknown"
                }

                print(f"🤖 Running MCP expert analysis on {target_name}...", file=sys.stderr)
                result = integrator.analyze_failure_log_with_lcel({
                    "build_failure": {
                        "error_log": log_content,
                        "target_name": target_name
                    },
                    "failure_context": failure_context
                })

                print(json.dumps(result, indent=2))
                return

            except Exception as e:
                print(json.dumps({
                    "type": "log_analysis_error",
                    "error": f"Failed to analyze log file: {e}",
                    "log_file": log_file_path
                }))
                return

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