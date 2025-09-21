#!/usr/bin/env python3
"""
LCEL MCP Parser Error Analyzer
Integrates MCP debug server with LCEL chains for real-time parser error analysis and grammar improvements
"""

import asyncio
import json
import subprocess
import sys
import os
import tempfile
from typing import Dict, Any, List, Optional, Tuple
from langchain.schema.runnable import RunnableParallel, RunnablePassthrough, RunnableLambda
from langchain.prompts import PromptTemplate
from langchain_nvidia_ai_endpoints import ChatNVIDIA
from dataclasses import dataclass
from pathlib import Path
import re


@dataclass
class ParseSession:
    """Represents a parsing session with MCP debug server"""
    session_id: str
    source_file: str
    source_code: str
    trace_file: str
    parse_errors: List[str]
    mcp_responses: List[Dict[str, Any]]


class MCPParserAnalyzer:
    """Integrates MCP debug server with LCEL for parser error analysis"""

    def __init__(self):
        # Initialize NVIDIA Kimi model for parser analysis
        api_key = os.getenv("NVIDIA_API_KEY", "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")

        self.parser_expert = ChatNVIDIA(
            model="moonshotai/kimi-k2-instruct-0905",
            api_key=api_key,
            temperature=0.1,
            top_p=0.7,
            max_tokens=4096
        )
        self.error_analyzer = ChatNVIDIA(
            model="moonshotai/kimi-k2-instruct-0905",
            api_key=api_key,
            temperature=0.2,
            top_p=0.8,
            max_tokens=4096
        )
        self.grammar_recommender = ChatNVIDIA(
            model="moonshotai/kimi-k2-instruct-0905",
            api_key=api_key,
            temperature=0.3,
            top_p=0.9,
            max_tokens=4096
        )

        # MCP configuration
        self.mcp_server = "./src/main/cpp2/stage1/parts/mcp_debug_server/build/mcp_debug_server"
        self.trace_dir = "build/debug_traces"

        # Ensure trace directory exists
        os.makedirs(self.trace_dir, exist_ok=True)

    def test_mcp_server_connection(self) -> bool:
        """Test if MCP debug server is available and working"""
        try:
            # Test basic MCP init command
            cmd = '{"cmd":"init"}'
            result = subprocess.run(
                [self.mcp_server],
                input=cmd,
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode == 0:
                response = result.stdout.strip()
                if "status" in response and "ok" in response:
                    print("[MCP] Debug server connection successful")
                    return True

            print(f"[MCP] Server test failed: {result.stderr}")
            return False

        except Exception as e:
            print(f"[MCP] Connection test error: {e}")
            return False

    def create_parse_session(self, source_file: str, source_code: str) -> Optional[ParseSession]:
        """Create a new parsing session with MCP debug server"""
        session_id = f"grammar-analysis-{hash(source_code) % 10000}"

        # Create temporary source file
        temp_file = f"/tmp/{session_id}.cpp2"
        try:
            with open(temp_file, 'w') as f:
                f.write(source_code)

            # Initialize MCP session
            commands = [
                '{"cmd":"init"}',
                f'{{"cmd":"load","sess":"{session_id}","source":"{temp_file}","entry":"main"}}',
                f'{{"cmd":"step","sess":"{session_id}"}}',
                f'{{"cmd":"teardown","sess":"{session_id}"}}'
            ]

            cmd_input = '\n'.join(commands)

            result = subprocess.run(
                [self.mcp_server],
                input=cmd_input,
                capture_output=True,
                text=True,
                timeout=30
            )

            # Parse MCP responses
            mcp_responses = []
            parse_errors = []

            if result.stdout:
                for line in result.stdout.strip().split('\n'):
                    if line.strip():
                        try:
                            response = json.loads(line)
                            mcp_responses.append(response)

                            # Extract trace file if available
                            if "trace_file" in response:
                                trace_file = response["trace_file"]
                            else:
                                trace_file = f"{self.trace_dir}/{session_id}.json"

                        except json.JSONDecodeError:
                            parse_errors.append(f"Invalid JSON response: {line}")

            if result.stderr:
                parse_errors.extend(result.stderr.split('\n'))

            session = ParseSession(
                session_id=session_id,
                source_file=source_file,
                source_code=source_code,
                trace_file=trace_file,
                parse_errors=parse_errors,
                mcp_responses=mcp_responses
            )

            # Clean up temp file
            try:
                os.remove(temp_file)
            except:
                pass

            print(f"[MCP] Created parse session {session_id}")
            return session

        except Exception as e:
            print(f"[MCP] Error creating session: {e}")
            return None

    def analyze_parse_errors(self, session: ParseSession) -> Dict[str, Any]:
        """Analyze parse errors using LCEL"""
        print(f"[ANALYSIS] Analyzing parse errors for {session.session_id}")

        error_analysis_prompt = PromptTemplate.from_template("""
        Analyze these parser errors from the CPPFort/C++2 parser:

        Source file: {source_file}
        Source code:
        {source_code}

        MCP Debug Responses:
        {mcp_responses}

        Parse Errors:
        {parse_errors}

        Provide analysis in JSON format:
        {{
            "error_category": "tokenizer|parser|semantic|other",
            "root_cause": "Description of the root cause",
            "specific_issue": "Specific parser/grammar issue identified",
            "code_location": {{
                "line": number_or_null,
                "character": number_or_null,
                "construct": "construct that failed"
            }},
            "grammar_gap": "What grammar rule or pattern is missing",
            "suggested_fix": "Specific fix for the parser/tokenizer",
            "confidence": "high|medium|low"
        }}
        """)

        analysis_chain = error_analysis_prompt | self.error_analyzer

        try:
            result = analysis_chain.invoke({
                "source_file": session.source_file,
                "source_code": session.source_code[:1000],  # Limit size
                "mcp_responses": json.dumps(session.mcp_responses, indent=2),
                "parse_errors": '\n'.join(session.parse_errors[:10])  # Limit errors
            })

            analysis = json.loads(result.content if hasattr(result, 'content') else str(result))
            return analysis

        except Exception as e:
            print(f"[ANALYSIS] Error analyzing parse errors: {e}")
            return {
                "error_category": "unknown",
                "root_cause": f"Analysis failed: {e}",
                "confidence": "low"
            }

    def generate_grammar_improvements(self, analysis: Dict[str, Any], session: ParseSession) -> Dict[str, Any]:
        """Generate specific grammar improvement recommendations"""
        print(f"[GRAMMAR] Generating improvements for {session.session_id}")

        improvement_prompt = PromptTemplate.from_template("""
        Based on this parser error analysis, generate specific grammar improvements:

        Error Analysis:
        {error_analysis}

        Current Grammar Context:
        - Tokenizer supports: keywords, operators, punctuation, literals, comments
        - Parser handles: function declarations, variable declarations, basic control flow
        - AST generation: basic node types for declarations and statements

        Source that failed:
        {source_code}

        Generate specific improvements in JSON format:
        {{
            "immediate_fixes": [
                {{
                    "component": "tokenizer|parser|ast",
                    "file_to_modify": "specific file path",
                    "change_description": "what to change",
                    "code_addition": "specific code to add",
                    "test_validation": "how to test this fix"
                }}
            ],
            "grammar_extensions": [
                {{
                    "pattern_name": "name of grammar pattern",
                    "syntax_description": "C++2 syntax this should handle",
                    "implementation_notes": "how to implement",
                    "priority": "high|medium|low"
                }}
            ],
            "tokenizer_enhancements": [
                {{
                    "new_keywords": ["keyword1"],
                    "new_operators": ["operator1"],
                    "lexing_rules": ["rule description"]
                }}
            ],
            "validation_tests": [
                {{
                    "test_case": "C++2 code that should parse correctly",
                    "expected_behavior": "what should happen"
                }}
            ]
        }}
        """)

        improvement_chain = improvement_prompt | self.grammar_recommender

        try:
            result = improvement_chain.invoke({
                "error_analysis": json.dumps(analysis, indent=2),
                "source_code": session.source_code[:500]
            })

            improvements = json.loads(result.content if hasattr(result, 'content') else str(result))
            return improvements

        except Exception as e:
            print(f"[GRAMMAR] Error generating improvements: {e}")
            return {
                "immediate_fixes": [],
                "grammar_extensions": [],
                "validation_tests": []
            }

    def validate_improvement_suggestions(self, improvements: Dict[str, Any]) -> Dict[str, Any]:
        """Validate improvement suggestions using LCEL"""
        print("[VALIDATION] Validating improvement suggestions")

        validation_prompt = PromptTemplate.from_template("""
        Review these grammar improvement suggestions for technical validity:

        Improvements:
        {improvements}

        Validation criteria:
        1. Technical feasibility - Can this be implemented in the current architecture?
        2. Backward compatibility - Will this break existing code?
        3. Performance impact - Will this slow down parsing?
        4. Maintenance burden - How complex is this to maintain?
        5. Test coverage - Are the test cases sufficient?

        Return validation results in JSON:
        {{
            "overall_assessment": "approved|conditional|rejected",
            "feasibility_score": 1-10,
            "risk_assessment": "low|medium|high",
            "recommended_order": ["fix1", "fix2"],
            "potential_issues": ["issue1", "issue2"],
            "implementation_notes": "Additional notes for implementation"
        }}
        """)

        validation_chain = validation_prompt | self.parser_expert

        try:
            result = validation_chain.invoke({
                "improvements": json.dumps(improvements, indent=2)
            })

            validation = json.loads(result.content if hasattr(result, 'content') else str(result))
            return validation

        except Exception as e:
            print(f"[VALIDATION] Error validating improvements: {e}")
            return {
                "overall_assessment": "conditional",
                "feasibility_score": 5,
                "risk_assessment": "medium"
            }

    def orchestrate_mcp_analysis(self, test_files: List[str]) -> Dict[str, Any]:
        """Orchestrate MCP-based parser analysis using LCEL"""
        print("[MCP-LCEL] Starting orchestrated analysis")

        # Check MCP server availability
        if not self.test_mcp_server_connection():
            return {
                "error": "MCP debug server not available",
                "status": "failed"
            }

        # Create LCEL chain for processing multiple files
        def process_single_file(file_path: str) -> Dict[str, Any]:
            try:
                # Read source code
                with open(file_path, 'r') as f:
                    source_code = f.read()

                # Create MCP session
                session = self.create_parse_session(file_path, source_code)
                if not session:
                    return {"error": f"Failed to create session for {file_path}"}

                # Analyze errors
                analysis = self.analyze_parse_errors(session)

                # Generate improvements
                improvements = self.generate_grammar_improvements(analysis, session)

                # Validate suggestions
                validation = self.validate_improvement_suggestions(improvements)

                return {
                    "file": file_path,
                    "session_id": session.session_id,
                    "analysis": analysis,
                    "improvements": improvements,
                    "validation": validation
                }

            except Exception as e:
                return {"error": f"Failed to process {file_path}: {e}"}

        # Process files and aggregate results
        results = []
        for file_path in test_files[:10]:  # Limit for initial testing
            result = process_single_file(file_path)
            results.append(result)

        # Aggregate analysis using LCEL
        aggregation_prompt = PromptTemplate.from_template("""
        Aggregate these individual parser analyses into comprehensive recommendations:

        Individual Results:
        {individual_results}

        Create aggregated recommendations in JSON:
        {{
            "common_patterns": ["pattern1", "pattern2"],
            "priority_fixes": [
                {{
                    "description": "fix description",
                    "affects_files": ["file1", "file2"],
                    "implementation_effort": "low|medium|high"
                }}
            ],
            "grammar_roadmap": {{
                "phase1": ["immediate fixes"],
                "phase2": ["medium term improvements"],
                "phase3": ["advanced features"]
            }},
            "success_metrics": ["metric1", "metric2"]
        }}
        """)

        aggregation_chain = aggregation_prompt | self.parser_expert

        try:
            aggregated_result = aggregation_chain.invoke({
                "individual_results": json.dumps(results, indent=2, default=str)
            })

            final_recommendations = json.loads(
                aggregated_result.content if hasattr(aggregated_result, 'content') else str(aggregated_result)
            )

            return {
                "individual_analyses": results,
                "aggregated_recommendations": final_recommendations,
                "files_processed": len(results),
                "status": "completed"
            }

        except Exception as e:
            return {
                "individual_analyses": results,
                "error": f"Aggregation failed: {e}",
                "status": "partial"
            }


async def main():
    """Main execution function"""
    print("🔬 LCEL MCP Parser Error Analyzer")
    print("=" * 50)

    analyzer = MCPParserAnalyzer()

    # Get some failing test files for analysis
    test_files = [
        "src/test/regression-tests/pure2-statement-parse-error.cpp2",
        "src/test/regression-tests/pure2-hello.cpp2",
        "src/test/regression-tests/mixed-hello.cpp2"
    ]

    # Filter to existing files
    existing_files = [f for f in test_files if Path(f).exists()]

    if not existing_files:
        print("❌ No test files found for analysis")
        return

    print(f"📁 Analyzing {len(existing_files)} test files...")

    # Execute the MCP-LCEL analysis
    result = analyzer.orchestrate_mcp_analysis(existing_files)

    # Print results
    print("\n📊 MCP-LCEL ANALYSIS RESULTS:")

    if "error" in result:
        print(f"❌ Analysis failed: {result['error']}")
    else:
        print(f"✅ Status: {result.get('status', 'unknown')}")
        print(f"📄 Files processed: {result.get('files_processed', 0)}")

        if "aggregated_recommendations" in result:
            recs = result["aggregated_recommendations"]
            print(f"🔧 Common patterns found: {len(recs.get('common_patterns', []))}")
            print(f"⚡ Priority fixes: {len(recs.get('priority_fixes', []))}")

    # Save results
    with open("build/lcel_mcp_parser_analysis.json", "w") as f:
        json.dump(result, f, indent=2, default=str)

    print("\n✅ LCEL MCP Parser Analysis completed")
    print("📄 Results saved to build/lcel_mcp_parser_analysis.json")


if __name__ == "__main__":
    asyncio.run(main())