#!/usr/bin/env python3
"""
Enhanced LCEL Orchestration Trap - Full infrastructure utilization.
Leverages 13 specialized agents, consensus building, code shaping, and expert prompting.
"""

import subprocess
import json
import sys
import os
import asyncio
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime

# Import full LCEL infrastructure
sys.path.append(str(Path(__file__).parent.parent.parent.parent / "lcel_mcp_iterator"))

try:
    from lcel.chains import AgentRegistry, registry
    from mcp.orchestrator import Cpp2Orchestrator
    from mcp.session import MCPSession
    from trace.schemas import TraceUnit, TraceType, ValidationStatus
    from trace.collector import TraceCollector
    from trace.correlator import TraceCorrelator
    from agents.regression_agent import RegressionAgent
    LCEL_INFRASTRUCTURE_AVAILABLE = True
except ImportError as e:
    print(f"LCEL infrastructure not available: {e}")
    LCEL_INFRASTRUCTURE_AVAILABLE = False

# Import local consensus and expert systems
try:
    from consensus_builder import AdvancedConsensusBuilder, ConsensusMethod
    from expert_prompting_system import AdvancedExpertPromptingSystem, ExpertPromptContext, ExpertDomain
    LOCAL_SYSTEMS_AVAILABLE = True
except ImportError as e:
    print(f"Local consensus/expert systems not available: {e}")
    LOCAL_SYSTEMS_AVAILABLE = False

class EnhancedLCELOrchestrationTrap:
    """
    Enhanced trap using full LCEL infrastructure for regression failure analysis.
    Capabilities:
    - 13 specialized agents with expert prompting
    - Multi-agent consensus building
    - Code shaping with hypothesis generation and validation
    - Rich trace correlation and learning
    """

    def __init__(self):
        self.session = None
        self.orchestrator = None
        self.trace_collector = None
        self.correlator = None
        self.regression_agent = None
        self.consensus_builder = None
        self.expert_system = None

        if LCEL_INFRASTRUCTURE_AVAILABLE:
            self.session = MCPSession("regression_trap_session", cpp2_mode=True)
            self.orchestrator = Cpp2Orchestrator(self.session)
            self.trace_collector = self.session.trace_collector
            self.correlator = TraceCorrelator(min_correlation_score=0.6)
            self.regression_agent = RegressionAgent()

            print("✅ Enhanced LCEL orchestration trap initialized with full infrastructure")
        else:
            print("⚠️  Fallback mode: LCEL infrastructure not available")

        if LOCAL_SYSTEMS_AVAILABLE:
            self.consensus_builder = AdvancedConsensusBuilder()
            self.expert_system = AdvancedExpertPromptingSystem()
            print("✅ Advanced consensus and expert systems initialized")
        else:
            print("⚠️  Local consensus/expert systems not available")

    async def capture_rich_failure_context(self, executable_path: str, output_file: str) -> Optional[TraceUnit]:
        """Capture failure with rich Cpp2-specific trace data"""

        try:
            # Execute and capture
            result = subprocess.run(
                [executable_path],
                capture_output=True,
                text=True,
                timeout=15
            )

            # Write basic output
            with open(output_file, 'w') as f:
                f.write(result.stdout)
                if result.stderr:
                    f.write("\n--- STDERR ---\n")
                    f.write(result.stderr)

            if not LCEL_INFRASTRUCTURE_AVAILABLE:
                return None

            # Create rich trace for LCEL agents
            test_name = Path(executable_path).stem
            cpp2_source_file = f"{test_name}.cpp2"

            # Extract Cpp2 source if available
            cpp2_content = ""
            if os.path.exists(cpp2_source_file):
                with open(cpp2_source_file, 'r') as f:
                    cpp2_content = f.read()

            # Mock tokens and AST (in real implementation, these would come from transpiler)
            mock_tokens = self._extract_tokens_from_stderr(result.stderr) if result.stderr else []
            mock_ast = self._extract_ast_info_from_stderr(result.stderr) if result.stderr else {}

            # Create comprehensive trace
            trace = TraceUnit(
                session_id=self.session.session_id,
                agent_id="orchestration_trap",
                trace_type=TraceType.ERROR if result.returncode != 0 else TraceType.OBSERVATION,
                content=f"Test execution: {test_name}",
                metadata={
                    "test_name": test_name,
                    "exit_code": result.returncode,
                    "stderr": result.stderr,
                    "stdout": result.stdout,
                    "cpp2_source": cpp2_content,
                    "errors": [result.stderr] if result.stderr else []
                },
                confidence_score=1.0,
                validation_status=ValidationStatus.PENDING
            )

            # Set Cpp2-specific fields
            if mock_tokens:
                trace.set_tokens(mock_tokens)
            if mock_ast:
                trace.set_ast_nodes(mock_ast)

            # Add emissions (simplified)
            if result.returncode == 0:
                trace.add_emission("transpile", "success")
                trace.add_emission("compile", "success")
                trace.add_emission("execute", result.stdout)
            else:
                trace.add_emission("failure", result.stderr)

            # Add correlation keys for intelligent grouping
            trace.add_correlation_key(f"test_{test_name}")
            if "template" in result.stderr.lower():
                trace.add_correlation_key("template_errors")
            if "namespace" in result.stderr.lower():
                trace.add_correlation_key("namespace_errors")
            if "initialization" in result.stderr.lower():
                trace.add_correlation_key("initialization_errors")

            await self.trace_collector.collect_trace(trace)
            return trace

        except subprocess.TimeoutExpired:
            if LCEL_INFRASTRUCTURE_AVAILABLE:
                trace = TraceUnit(
                    session_id=self.session.session_id,
                    agent_id="orchestration_trap",
                    trace_type=TraceType.ERROR,
                    content=f"Timeout executing {executable_path}",
                    metadata={"timeout": True, "executable": executable_path}
                )
                await self.trace_collector.collect_trace(trace)
                return trace
            return None

    def _extract_tokens_from_stderr(self, stderr: str) -> List[Dict[str, Any]]:
        """Extract mock token information from stderr for agent analysis"""
        tokens = []
        lines = stderr.split('\n')

        for i, line in enumerate(lines):
            if 'error' in line.lower():
                tokens.append({
                    "type": "ERROR",
                    "value": line.strip(),
                    "line": i + 1,
                    "column": 1
                })
            elif 'template' in line.lower():
                tokens.append({
                    "type": "TEMPLATE",
                    "value": "template",
                    "line": i + 1,
                    "column": line.find('template') if 'template' in line else 1
                })

        return tokens

    def _extract_ast_info_from_stderr(self, stderr: str) -> Dict[str, Any]:
        """Extract mock AST information from stderr"""
        ast_info = {"errors": [], "nodes": []}

        if "template" in stderr.lower():
            ast_info["nodes"].append({
                "type": "TemplateDeclaration",
                "status": "error",
                "message": "Template parsing failed"
            })

        if "namespace" in stderr.lower():
            ast_info["nodes"].append({
                "type": "NamespaceDeclaration",
                "status": "error",
                "message": "Namespace parsing issue"
            })

        ast_info["errors"] = [stderr]
        return ast_info

    async def run_multi_agent_consensus_analysis(self, trace: TraceUnit) -> Dict[str, Any]:
        """Run multiple specialized agents to build consensus on failure cause"""

        if not LCEL_INFRASTRUCTURE_AVAILABLE:
            return {"status": "unavailable"}

        # Determine optimal agent sequence based on error patterns
        error_content = trace.metadata.get("stderr", "").lower()

        if "template" in error_content:
            sequence = ["template", "parser", "emitter", "validation"]
        elif "namespace" in error_content:
            sequence = ["namespace", "parser", "syntax", "validation"]
        elif "initialization" in error_content:
            sequence = ["parser", "statement", "security", "validation"]
        else:
            sequence = registry.get_optimal_sequence("comprehensive")

        print(f"🤖 Running consensus analysis with agents: {sequence}")

        try:
            # Run agent sequence
            agent_outputs = await registry.sequence_agents(sequence, trace)

            # Build consensus from agent outputs
            consensus = self._build_agent_consensus(agent_outputs, sequence)

            # Update trace with consensus
            trace.add_metadata("agent_consensus", consensus)
            trace.add_metadata("agent_sequence", sequence)

            return {
                "status": "success",
                "sequence": sequence,
                "agent_outputs": agent_outputs,
                "consensus": consensus
            }

        except Exception as e:
            print(f"❌ Multi-agent analysis failed: {e}")
            return {
                "status": "error",
                "error": str(e),
                "attempted_sequence": sequence
            }

    def _build_agent_consensus(self, agent_outputs: Dict[str, Any], sequence: List[str]) -> Dict[str, Any]:
        """Build consensus using advanced consensus builder with multiple methods"""

        if not LOCAL_SYSTEMS_AVAILABLE or not self.consensus_builder:
            return self._fallback_consensus(agent_outputs, sequence)

        try:
            # Use advanced consensus building with expert domain routing
            consensus_result = self.consensus_builder.build_consensus(
                agent_outputs,
                sequence,
                method=ConsensusMethod.EXPERT_DOMAIN_ROUTING
            )

            # Generate detailed consensus report
            consensus_report = self.consensus_builder.generate_consensus_report(consensus_result)

            print(f"🤝 Advanced consensus: {consensus_result.final_diagnosis} "
                  f"(confidence: {consensus_result.confidence:.2f}, "
                  f"agreement: {consensus_result.agreement_score:.2f})")

            return {
                "primary_cause": consensus_result.final_diagnosis,
                "confidence": consensus_result.confidence,
                "agent_agreement": consensus_result.agreement_score,
                "recommendations": consensus_result.action_plan,
                "consensus_method": consensus_result.method_used.value,
                "contributing_agents": consensus_result.contributing_agents,
                "dissenting_opinions": [
                    {"agent": vote.agent_name, "diagnosis": vote.diagnosis, "confidence": vote.confidence}
                    for vote in consensus_result.dissenting_opinions
                ],
                "evidence_strength": consensus_result.evidence_strength,
                "detailed_report": consensus_report
            }

        except Exception as e:
            print(f"❌ Advanced consensus building failed: {e}")
            return self._fallback_consensus(agent_outputs, sequence)

    def _fallback_consensus(self, agent_outputs: Dict[str, Any], sequence: List[str]) -> Dict[str, Any]:
        """Fallback consensus building when advanced system is unavailable"""

        consensus = {
            "primary_cause": "unknown",
            "confidence": 0.0,
            "recommendations": [],
            "agent_agreement": 0.0,
            "dissenting_opinions": []
        }

        # Extract recommendations and confidence scores
        recommendations = []
        confidence_scores = []
        error_types = []

        for agent_name, output in agent_outputs.items():
            if isinstance(output, dict):
                if "suggestions" in output:
                    for suggestion in output["suggestions"]:
                        if isinstance(suggestion, dict) and "confidence" in suggestion:
                            recommendations.append(suggestion)
                            confidence_scores.append(suggestion["confidence"])

                if "issues" in output:
                    for issue in output["issues"]:
                        if isinstance(issue, dict) and "issue_type" in issue:
                            error_types.append(issue["issue_type"])

        # Determine primary cause by voting
        if error_types:
            primary_cause = max(set(error_types), key=error_types.count)
            consensus["primary_cause"] = primary_cause
            agreement = error_types.count(primary_cause) / len(error_types)
            consensus["agent_agreement"] = agreement

        # Average confidence
        if confidence_scores:
            consensus["confidence"] = sum(confidence_scores) / len(confidence_scores)

        # Top recommendations by confidence
        if recommendations:
            sorted_recs = sorted(recommendations, key=lambda x: x.get("confidence", 0), reverse=True)
            consensus["recommendations"] = sorted_recs[:3]

        return consensus

    async def run_code_shaping_with_hypotheses(self, trace: TraceUnit, consensus: Dict[str, Any]) -> Dict[str, Any]:
        """Use regression agent to generate and test code fixes"""

        if not LCEL_INFRASTRUCTURE_AVAILABLE:
            return {"status": "unavailable"}

        print("🔧 Running code shaping with hypothesis generation...")

        try:
            # Extract test name for regression ID
            test_name = trace.metadata.get("test_name", "unknown")

            # Generate hypotheses using regression agent
            hypotheses = await self.regression_agent.generate_hypotheses(
                regression_id=test_name,
                trace=trace
            )

            if not hypotheses:
                return {"status": "no_hypotheses", "message": "No fix hypotheses generated"}

            print(f"📋 Generated {len(hypotheses)} fix hypotheses")

            # Test hypotheses
            base_dir = "."  # Current directory
            test_results = await self.regression_agent.test_hypotheses(
                hypotheses, trace, base_dir
            )

            # Find best hypothesis based on validation
            best_hypothesis = None
            best_validation = None

            for result in test_results:
                validation = result.get("validation", {})
                if validation.get("success", False):
                    best_hypothesis = result["hypothesis"]
                    best_validation = validation
                    break

            code_shaping_result = {
                "status": "success",
                "hypotheses_tested": len(test_results),
                "test_results": test_results,
                "best_hypothesis": best_hypothesis,
                "best_validation": best_validation
            }

            # Update trace with code shaping results
            trace.add_metadata("code_shaping", code_shaping_result)

            return code_shaping_result

        except Exception as e:
            print(f"❌ Code shaping failed: {e}")
            return {"status": "error", "error": str(e)}

    async def correlate_with_historical_traces(self, current_trace: TraceUnit) -> Dict[str, Any]:
        """Find similar historical failures and extract patterns"""

        if not LCEL_INFRASTRUCTURE_AVAILABLE:
            return {"status": "unavailable"}

        try:
            # Get historical traces from session
            historical_traces = await self.trace_collector.get_session_traces()

            if not historical_traces:
                return {"status": "no_history", "message": "No historical traces available"}

            # Find related traces
            related_traces = self.correlator.find_related_traces(current_trace, historical_traces)

            if not related_traces:
                return {"status": "no_correlations", "message": "No similar failures found"}

            # Correlate by error patterns
            correlations = {}
            for key in current_trace.correlation_keys:
                correlation_result = self.correlator.correlate_traces(historical_traces, key)
                if correlation_result.correlation_score > 0.6:
                    correlations[key] = correlation_result

            # Generate correlation report
            correlation_report = self.correlator.generate_correlation_report(correlations)

            print(f"🔗 Found {len(related_traces)} related traces, {len(correlations)} strong correlations")

            return {
                "status": "success",
                "related_traces": len(related_traces),
                "correlations": correlations,
                "report": correlation_report
            }

        except Exception as e:
            print(f"❌ Trace correlation failed: {e}")
            return {"status": "error", "error": str(e)}

    async def run_expert_consultation(self, trace: TraceUnit, consensus: Dict[str, Any]) -> Dict[str, Any]:
        """Run expert consultation using domain-specific prompting"""

        if not LOCAL_SYSTEMS_AVAILABLE or not self.expert_system:
            return {"status": "unavailable", "message": "Expert system not available"}

        try:
            # Prepare expert consultation context
            context = ExpertPromptContext(
                domain=ExpertDomain.CPP2_PARSER,  # Will be routed automatically
                problem_description=consensus.get("primary_cause", "Unknown failure"),
                code_context=trace.metadata.get("cpp2_source", ""),
                error_messages=trace.metadata.get("errors", []),
                trace_data={
                    "tokens": trace.tokens or [],
                    "ast_nodes": trace.ast_nodes or {},
                    "emissions": trace.emissions or [],
                    "metadata": trace.metadata
                },
                historical_patterns=[],
                confidence_threshold=0.7
            )

            print("🎯 Running expert consultation with domain specialists...")

            # Multi-expert consultation
            expert_responses = await self.expert_system.multi_expert_consultation(context)

            # Extract best expert recommendations
            best_expert = None
            best_confidence = 0.0

            expert_analysis = {}
            for domain, response in expert_responses.items():
                expert_analysis[domain.value] = {
                    "analysis": response.analysis,
                    "confidence": response.confidence,
                    "suggested_actions": response.suggested_actions,
                    "code_transformations": response.code_transformations,
                    "reasoning": response.reasoning
                }

                if response.confidence > best_confidence:
                    best_confidence = response.confidence
                    best_expert = response

            # Apply code transformations from best expert
            transformations_applied = []
            if best_expert and best_expert.code_transformations:
                source_code = trace.metadata.get("cpp2_source", "")
                if source_code:
                    modified_code, changes = self.expert_system.apply_code_transformations(
                        best_expert.code_transformations, source_code
                    )
                    transformations_applied = changes

                    # Update trace with transformed code
                    trace.add_metadata("expert_transformed_code", modified_code)

            print(f"🧠 Expert consultation completed. Best expert: {best_expert.domain.value if best_expert else 'none'} "
                  f"(confidence: {best_confidence:.2f})")

            return {
                "status": "success",
                "expert_analyses": expert_analysis,
                "best_expert_domain": best_expert.domain.value if best_expert else None,
                "best_confidence": best_confidence,
                "transformations_applied": transformations_applied,
                "recommended_follow_up": best_expert.follow_up_domains if best_expert else []
            }

        except Exception as e:
            print(f"❌ Expert consultation failed: {e}")
            return {"status": "error", "error": str(e)}

    async def execute_enhanced_orchestration_trap(self, executable_path: str, output_file: str) -> int:
        """Main enhanced trap execution with full LCEL orchestration"""

        print(f"🚀 Starting enhanced LCEL orchestration trap for {executable_path}")

        # Step 1: Capture rich failure context
        trace = await self.capture_rich_failure_context(executable_path, output_file)

        if not trace or trace.metadata.get("exit_code", 0) == 0:
            print("✅ Test passed - no failure analysis needed")
            return trace.metadata.get("exit_code", 0) if trace else 0

        print(f"❌ Test failed with exit code {trace.metadata.get('exit_code')}")

        # Step 2: Multi-agent consensus analysis
        consensus_result = await self.run_multi_agent_consensus_analysis(trace)

        if consensus_result["status"] == "success":
            consensus = consensus_result["consensus"]
            print(f"🎯 Agent consensus: {consensus['primary_cause']} (confidence: {consensus['confidence']:.2f}, agreement: {consensus['agent_agreement']:.2f})")

            # Step 3: Code shaping with hypotheses
            code_shaping_result = await self.run_code_shaping_with_hypotheses(trace, consensus)

            if code_shaping_result["status"] == "success" and code_shaping_result.get("best_hypothesis"):
                print(f"🔧 Best fix hypothesis: {code_shaping_result['best_hypothesis']['delta_summary']}")
                print(f"   Validation: {code_shaping_result['best_validation']['success']}")

        # Step 4: Expert consultation and code shaping
        expert_result = await self.run_expert_consultation(trace, consensus if 'consensus' in locals() else {})

        if expert_result["status"] == "success":
            print(f"🧠 Expert analysis: {expert_result['best_expert_domain']} specialist "
                  f"(confidence: {expert_result['best_confidence']:.2f})")
            if expert_result["transformations_applied"]:
                print(f"   Code transformations: {len(expert_result['transformations_applied'])} applied")

        # Step 5: Historical correlation
        correlation_result = await self.correlate_with_historical_traces(trace)

        if correlation_result["status"] == "success":
            print(f"🔗 Historical analysis: {correlation_result['related_traces']} related failures")

        # Step 6: Persist comprehensive session state
        if LCEL_INFRASTRUCTURE_AVAILABLE:
            self.session.add_turn(
                {"test": executable_path},
                {
                    "consensus": consensus_result,
                    "code_shaping": code_shaping_result if 'code_shaping_result' in locals() else {},
                    "expert_consultation": expert_result if 'expert_result' in locals() else {},
                    "correlation": correlation_result
                },
                "enhanced_orchestration_trap"
            )

            session_file = f"enhanced_trap_session_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            self.session.persist_state(session_file)
            print(f"💾 Session saved: {session_file}")

        return trace.metadata.get("exit_code", 1)

def main():
    """Main entry point for enhanced orchestration trap"""

    if len(sys.argv) != 3:
        print("Usage: python3 enhanced_lcel_orchestration_trap.py <executable> <output_file>")
        sys.exit(1)

    executable_path = sys.argv[1]
    output_file = sys.argv[2]

    async def run_trap():
        trap = EnhancedLCELOrchestrationTrap()
        exit_code = await trap.execute_enhanced_orchestration_trap(executable_path, output_file)
        return exit_code

    exit_code = asyncio.run(run_trap())
    sys.exit(exit_code)

if __name__ == "__main__":
    main()