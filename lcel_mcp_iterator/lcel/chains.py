"""LCEL chain definitions for different analysis tasks."""
from typing import Dict, Any, List, Optional
from langchain.schema.runnable import RunnableParallel, RunnablePassthrough, RunnableLambda
from langchain.prompts import PromptTemplate, ChatPromptTemplate
from langchain.schema import BaseOutputParser
from langchain.output_parsers import PydanticOutputParser
from pydantic import BaseModel, Field
import json
import re


class BuildAnalysisResult(BaseModel):
    """Structured result from build analysis."""
    overall_status: str = Field(description="success, partial_success, or failure")
    error_type: Optional[str] = Field(description="Type of error if any")
    critical_errors: List[str] = Field(description="List of critical errors")
    warnings: List[str] = Field(description="List of warnings")
    recommendations: List[str] = Field(description="Actionable recommendations")
    confidence: float = Field(description="Confidence level 0-1")


class StrategyDecision(BaseModel):
    """Strategy decision for build iteration."""
    strategy: str = Field(description="FORWARD, RETRY, BACKWARD, LCEL_FIX, MCP_ADJUST, NINJA_REBUILD")
    reason: str = Field(description="Reasoning for the decision")
    confidence: float = Field(description="Confidence in decision 0-1")
    priority: str = Field(description="high, medium, low")
    expected_duration: int = Field(description="Expected execution time in seconds")


class ConversationAnalysis(BaseModel):
    """Analysis result from conversation with MCP server."""
    analysis_type: str = Field(description="Type of analysis performed")
    key_findings: List[str] = Field(description="Key findings from analysis")
    suggested_actions: List[str] = Field(description="Suggested next actions")
    priority_actions: List[str] = Field(description="High priority actions to try first", default=[])
    confidence: float = Field(description="Confidence in analysis 0-1")
    confidence_reasoning: str = Field(description="Explanation of confidence level")
    requires_human_review: bool = Field(description="Whether human review is needed")
    evidence_items: List[str] = Field(description="Specific evidence supporting the analysis")


class EvidenceBasedRecommendation(BaseModel):
    """Evidence-based recommendation for resolving build failures."""
    recommendation_id: str = Field(description="Unique identifier for this recommendation")
    description: str = Field(description="Description of the recommended action")
    confidence: float = Field(description="Confidence in recommendation 0-1")
    confidence_reasoning: str = Field(description="Explanation of confidence level")
    evidence_items: List[str] = Field(description="Specific evidence supporting this recommendation")
    implementation_steps: List[str] = Field(description="Steps to implement this recommendation")
    estimated_time: int = Field(description="Estimated time to implement in minutes")
    priority: str = Field(description="Priority level: high, medium, low")


class LCELChains:
    """Factory for creating LCEL chains for different tasks."""

    @staticmethod
    def create_build_analysis_chain(trace_collector: Optional['TraceCollector'] = None):
        """Create chain for analyzing build output with optional trace collection."""
        analysis_prompt = ChatPromptTemplate.from_template("""
        You are an expert C++2 compiler build analyst. Analyze this build output and provide structured analysis.

        Build Command: {command}
        Exit Code: {exit_code}

        STDOUT:
        {stdout}

        STDERR:
        {stderr}

        Analyze for:
        1. Overall build status (success/partial_success/failure)
        2. Error type classification (compilation, linking, missing files, etc.)
        3. Critical errors that block progress
        4. Warnings that should be addressed
        5. Specific actionable recommendations

        Focus on C++2 specific issues:
        - cppfront transpilation errors
        - Template instantiation problems
        - Modern C++ feature usage
        - Build system configuration

        Respond with a JSON object matching this schema:
        {{
            "overall_status": "success|partial_success|failure",
            "error_type": "compilation|linking|missing_files|configuration|other|null",
            "critical_errors": ["list of critical errors"],
            "warnings": ["list of warnings"],
            "recommendations": ["specific actionable recommendations"],
            "confidence": 0.95
        }}

        Be precise and actionable in your recommendations.
        """)

        # Output parser for structured results
        parser = PydanticOutputParser(pydantic_object=BuildAnalysisResult)

        async def parse_analysis_output_with_trace(response, trace_unit: Optional[TraceUnit] = None):
            """Parse LLM response into structured format with trace collection."""
            try:
                # Try to extract JSON from response
                if hasattr(response, 'content'):
                    content = response.content
                else:
                    content = str(response)

                # Look for JSON in the response
                json_match = re.search(r'\{.*\}', content, re.DOTALL)
                if json_match:
                    json_str = json_match.group()
                    data = json.loads(json_str)
                    result = BuildAnalysisResult(**data)
                else:
                    # Fallback: create result from text
                    result = BuildAnalysisResult(
                        overall_status="failure",
                        error_type="unknown",
                        critical_errors=[content[:200]],
                        warnings=[],
                        recommendations=["Manual review required"],
                        confidence=0.1
                    )
                
                # Collect trace if available
                if trace_collector and trace_unit:
                    trace_unit.metadata.update({
                        'analysis_result': result.model_dump(),
                        'response_content': content[:500]  # Truncate for storage
                    })
                    await trace_collector.collect_trace(trace_unit)
                
                return result
            except Exception as e:
                error_result = BuildAnalysisResult(
                    overall_status="failure",
                    error_type="analysis_error",
                    critical_errors=[f"Analysis parsing failed: {str(e)}"],
                    warnings=[],
                    recommendations=["Retry analysis with different approach"],
                    confidence=0.0
                )
                
                # Collect error trace if available
                if trace_collector and trace_unit:
                    trace_unit.metadata.update({
                        'analysis_error': str(e),
                        'response_content': str(response)[:500]
                    })
                    trace_unit.validation_status = 'rejected'
                    await trace_collector.collect_trace(trace_unit)
                
                return error_result

        # Wrap parser with trace support
        def sync_wrapper(response):
            # Since chains are sync, but trace is async, we'll defer async parts
            # In practice, this would be called within an async context
            return parse_analysis_output(response)  # Simplified for now; full async in integration

        return analysis_prompt | RunnableLambda(sync_wrapper)

    @staticmethod
    def create_strategy_decision_chain(trace_collector: Optional['TraceCollector'] = None):
        """Create chain for deciding build iteration strategy with optional trace collection."""
        strategy_prompt = ChatPromptTemplate.from_template("""
        You are an adaptive build system strategist. Given the build context and history, decide the best iteration strategy.

        Current Context:
        - Issue Type: {issue_type}
        - Build Output: {build_output}
        - Previous Strategies: {strategy_history}
        - Iteration Count: {iteration_count}
        - Max Iterations: {max_iterations}

        Available Strategies:
        - FORWARD: Continue with current target
        - RETRY: Clean and retry current target
        - BACKWARD: Try simpler/dependency targets first
        - LCEL_FIX: Debug the LCEL decision system itself
        - MCP_ADJUST: Adjust MCP server parameters
        - NINJA_REBUILD: Rebuild ninja configuration

        Strategy Selection Criteria:
        1. Issue type patterns (compilation vs configuration vs missing files)
        2. Avoid recent strategies unless strong reason
        3. Progressive complexity (try simple first)
        4. Time/resource constraints
        5. Historical success patterns

        Respond with JSON:
        {{
            "strategy": "chosen_strategy",
            "reason": "detailed reasoning for choice",
            "confidence": 0.85,
            "priority": "high|medium|low",
            "expected_duration": 120
        }}

        Be decisive and explain your reasoning clearly.
        """)

        async def parse_strategy_output_with_trace(response, trace_unit: Optional[TraceUnit] = None):
            """Parse strategy decision from LLM response with trace collection."""
            try:
                if hasattr(response, 'content'):
                    content = response.content
                else:
                    content = str(response)

                json_match = re.search(r'\{.*\}', content, re.DOTALL)
                if json_match:
                    json_str = json_match.group()
                    data = json.loads(json_str)
                    result = StrategyDecision(**data)
                else:
                    # Fallback to RETRY
                    result = StrategyDecision(
                        strategy="RETRY",
                        reason="Fallback decision - failed to parse LLM response",
                        confidence=0.3,
                        priority="medium",
                        expected_duration=60
                    )
                
                # Collect trace if available
                if trace_collector and trace_unit:
                    trace_unit.metadata.update({
                        'strategy_result': result.model_dump(),
                        'response_content': content[:500]
                    })
                    await trace_collector.collect_trace(trace_unit)
                
                return result
            except Exception as e:
                error_result = StrategyDecision(
                    strategy="RETRY",
                    reason=f"Error parsing decision: {str(e)}",
                    confidence=0.1,
                    priority="low",
                    expected_duration=30
                )
                
                # Collect error trace if available
                if trace_collector and trace_unit:
                    trace_unit.metadata.update({
                        'strategy_error': str(e),
                        'response_content': str(response)[:500]
                    })
                    trace_unit.validation_status = 'rejected'
                    await trace_collector.collect_trace(trace_unit)
                
                return error_result

        # Wrap parser with trace support (sync wrapper for chain compatibility)
        def sync_wrapper(response):
            # Defer async trace collection to integration layer
            return parse_strategy_output(response)  # Simplified; full async in session integration

        return strategy_prompt | RunnableLambda(sync_wrapper)

    @staticmethod
    def create_conversation_analysis_chain():
        """Create chain for analyzing MCP conversation results."""
        conversation_prompt = ChatPromptTemplate.from_template("""
        You are an expert at interpreting MCP debug server conversations and translating them into actionable insights.
        Your goal is to provide evidence-based recommendations for resolving build failures in a C++2 transpiler.

        Conversation Context:
        - Session ID: {session_id}
        - Target: {target}
        - Analysis Type: {analysis_type}

        MCP Server Response:
        {mcp_response}

        Error Context:
        {error_context}

        Build Context:
        {build_context}

        Your task:
        1. Extract key technical insights from the MCP conversation and build context
        2. Identify specific actionable steps to resolve the build failure
        3. Prioritize recommendations based on likelihood of success
        4. Determine if human expert review is needed
        5. Assess confidence in the analysis with reasoning

        Focus on:
        - Compiler diagnostic interpretations
        - Build dependency issues
        - Configuration problems
        - Code structure concerns
        - Pattern matching with known failure modes

        Respond with JSON:
        {{
            "analysis_type": "provided_type",
            "key_findings": ["finding 1", "finding 2"],
            "suggested_actions": ["action 1", "action 2"],
            "priority_actions": ["high priority action 1"],
            "confidence": 0.80,
            "confidence_reasoning": "Explanation of confidence level",
            "requires_human_review": false,
            "evidence_items": ["specific evidence 1", "specific evidence 2"]
        }}

        Be specific and actionable in your suggestions. Reference concrete evidence from the MCP response and build context.
        """)

        def parse_conversation_output(response):
            """Parse conversation analysis from LLM response."""
            try:
                if hasattr(response, 'content'):
                    content = response.content
                else:
                    content = str(response)

                json_match = re.search(r'\{.*\}', content, re.DOTALL)
                if json_match:
                    json_str = json_match.group()
                    data = json.loads(json_str)
                    return ConversationAnalysis(**data)
                else:
                    return ConversationAnalysis(
                        analysis_type="unknown",
                        key_findings=["Failed to parse MCP response"],
                        suggested_actions=["Manual review required"],
                        priority_actions=["Review MCP response manually"],
                        confidence=0.1,
                        confidence_reasoning="Failed to parse LLM response",
                        evidence_items=["Response parsing failed"],
                        requires_human_review=True
                    )
            except Exception as e:
                return ConversationAnalysis(
                    analysis_type="error",
                    key_findings=[f"Analysis error: {str(e)}"],
                    suggested_actions=["Retry conversation analysis"],
                    priority_actions=["Fix analysis chain"],
                    confidence=0.0,
                    confidence_reasoning=f"Exception occurred: {str(e)}",
                    evidence_items=[f"Error: {str(e)}"],
                    requires_human_review=True
                )

        return conversation_prompt | RunnableLambda(parse_conversation_output)

    @staticmethod
    def create_error_recovery_chain():
        """Create chain for error recovery strategies."""
        class RecoveryStrategy(BaseModel):
            """Structured recovery strategy."""
            strategy_id: str = Field(description="Unique ID for strategy")
            description: str = Field(description="Description of recovery action")
            estimated_success_rate: float = Field(description="Success probability 0-1")
            requires_manual_intervention: bool = Field(description="Needs human input")
            implementation_steps: List[str] = Field(description="Steps to implement")
            priority: str = Field(description="high|medium|low")

        error_prompt = ChatPromptTemplate.from_template("""
        You are a build error recovery specialist. Given this error scenario, provide recovery strategies.

        Error Details:
        - Error Type: {error_type}
        - Error Message: {error_message}
        - Failed Strategy: {failed_strategy}
        - Context: {context}

        Provide recovery strategies in order of preference:
        1. Quick fixes (under 30 seconds)
        2. Medium fixes (1-5 minutes)
        3. Complex fixes (5+ minutes)
        4. Alternative approaches

        Consider:
        - Dependency issues
        - Configuration problems
        - Environment issues
        - Resource constraints

        Respond with JSON array of strategies:
        [
            {{
                "strategy_id": "quick_fix_1",
                "description": "Clear cache and retry",
                "estimated_success_rate": 0.8,
                "requires_manual_intervention": false,
                "implementation_steps": ["rm -rf build/", "ninja"],
                "priority": "high"
            }}
        ]
        """)

        def parse_recovery_output(response):
            """Parse error recovery strategies."""
            try:
                if hasattr(response, 'content'):
                    content = response.content
                else:
                    content = str(response)

                json_match = re.search(r'\[.*\]', content, re.DOTALL)
                if json_match:
                    json_str = json_match.group()
                    data = json.loads(json_str)
                    strategies = [RecoveryStrategy(**item) for item in data]
                    return strategies
                else:
                    return [
                        RecoveryStrategy(
                            strategy_id="fallback",
                            description="Manual review required",
                            estimated_success_rate=0.1,
                            requires_manual_intervention=True,
                            implementation_steps=["Review error manually"],
                            priority="low"
                        )
                    ]
            except Exception as e:
                return [
                    RecoveryStrategy(
                        strategy_id="error",
                        description=f"Recovery parsing failed: {str(e)}",
                        estimated_success_rate=0.0,
                        requires_manual_intervention=True,
                        implementation_steps=["Fix parsing logic"],
                        priority="high"
                    )
                ]

        return error_prompt | RunnableLambda(parse_recovery_output)

    @staticmethod
    def create_evidence_based_recommendation_chain():
        """Create chain for generating evidence-based recommendations from multiple sources."""
        recommendation_prompt = ChatPromptTemplate.from_template("""
        You are an expert build failure analyst. Analyze multiple sources of evidence and generate prioritized recommendations
        for resolving a C++2 transpiler build failure.

        Build Context:
        {build_context}

        Build Analysis:
        {build_analysis}

        MCP Conversation Analysis:
        {conversation_analysis}

        Strategy History:
        {strategy_history}

        Your task:
        1. Synthesize insights from all evidence sources
        2. Generate 3-5 specific, actionable recommendations
        3. Prioritize recommendations by likelihood of success
        4. Provide detailed implementation steps for each recommendation
        5. Estimate time required for each recommendation

        For each recommendation, provide:
        - Clear description of the action
        - Confidence level (0-1) with reasoning
        - Specific evidence supporting the recommendation
        - Implementation steps
        - Estimated time in minutes

        Respond with JSON:
        {{
            "recommendations": [
                {{
                    "recommendation_id": "unique_id_1",
                    "description": "Clear description of action",
                    "confidence": 0.95,
                    "confidence_reasoning": "Why this confidence level",
                    "evidence_items": ["Evidence 1", "Evidence 2"],
                    "implementation_steps": ["Step 1", "Step 2"],
                    "estimated_time": 30,
                    "priority": "high"
                }}
            ]
        }}

        Ensure recommendations are specific, actionable, and directly supported by the evidence.
        """)

        def parse_recommendation_output(response):
            """Parse evidence-based recommendations from LLM response."""
            try:
                if hasattr(response, 'content'):
                    content = response.content
                else:
                    content = str(response)

                json_match = re.search(r'\{.*\}', content, re.DOTALL)
                if json_match:
                    json_str = json_match.group()
                    data = json.loads(json_str)
                    # Convert recommendations to EvidenceBasedRecommendation objects
                    recommendations = []
                    for rec_data in data.get("recommendations", []):
                        recommendations.append(EvidenceBasedRecommendation(**rec_data))
                    return recommendations
                else:
                    # Fallback to default recommendation
                    return [
                        EvidenceBasedRecommendation(
                            recommendation_id="manual_review",
                            description="Manual review of build failure",
                            confidence=0.1,
                            confidence_reasoning="Failed to parse LLM response",
                            evidence_items=["Response parsing failed"],
                            implementation_steps=["Review build output manually", "Consult with human expert"],
                            estimated_time=60,
                            priority="high"
                        )
                    ]
            except Exception as e:
                return [
                    EvidenceBasedRecommendation(
                        recommendation_id="error_recovery",
                        description="Recover from analysis error",
                        confidence=0.0,
                        confidence_reasoning=f"Exception occurred: {str(e)}",
                        evidence_items=[f"Error: {str(e)}"],
                        implementation_steps=["Retry analysis with different approach", "Check input data"],
                        estimated_time=15,
                        priority="medium"
                    )
                ]

        return recommendation_prompt | RunnableLambda(parse_recommendation_output)