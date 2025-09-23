#!/usr/bin/env python3
"""
LCEL Yield Optimization Analyzer
Maximizes utility by measuring yields per context filling and tracking error tendency curves
"""

import json
import math
import statistics
from typing import Dict, List, Optional, Tuple, Any, NamedTuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum

from langchain.schema.runnable import RunnableParallel, RunnablePassthrough, RunnableBranch
from langchain.prompts import ChatPromptTemplate
from langchain.chat_models import ChatOpenAI
from langchain.output_parsers import PydanticOutputParser
from pydantic import BaseModel, Field


class ExpertDomain(Enum):
    """Multidisciplinary expert domains"""
    COMPILER_ARCHITECT = "compiler_architect"
    PERFORMANCE_ENGINEER = "performance_engineer"
    SECURITY_ANALYST = "security_analyst"
    QA_SPECIALIST = "qa_specialist"
    DEVOPS_ENGINEER = "devops_engineer"
    CODE_REVIEWER = "code_reviewer"
    GRAMMAR_LINGUIST = "grammar_linguist"
    SYSTEM_DESIGNER = "system_designer"


@dataclass
class ContextUtilization:
    """Tracks how context windows are utilized"""
    total_tokens: int
    analysis_tokens: int
    code_tokens: int
    metadata_tokens: int
    waste_tokens: int = 0

    @property
    def efficiency_ratio(self) -> float:
        """Ratio of useful analysis to total tokens"""
        if self.total_tokens == 0:
            return 0.0
        return (self.analysis_tokens + self.code_tokens) / self.total_tokens

    @property
    def density_score(self) -> float:
        """Information density score"""
        useful_tokens = self.analysis_tokens + self.code_tokens
        return useful_tokens / self.total_tokens if self.total_tokens > 0 else 0.0


@dataclass
class AnalysisYield:
    """Tracks the yield from a single analysis session"""
    session_id: str
    expert_domain: ExpertDomain
    input_size: int
    fixes_identified: int
    errors_introduced: int
    confidence_score: float
    context_utilization: ContextUtilization
    execution_time: float

    @property
    def net_yield(self) -> float:
        """Net positive yield (fixes - errors introduced)"""
        return self.fixes_identified - (self.errors_introduced * 2)  # Weight errors higher

    @property
    def efficiency_score(self) -> float:
        """Yield per token utilized"""
        if self.context_utilization.total_tokens == 0:
            return 0.0
        return self.net_yield / self.context_utilization.total_tokens * 1000  # Per 1K tokens


class ErrorTendencyCurve:
    """Tracks error introduction probability curves"""

    def __init__(self):
        self.data_points: List[Tuple[float, float]] = []  # (complexity, error_rate)
        self.expert_curves: Dict[ExpertDomain, List[Tuple[float, float]]] = {}

    def add_observation(self, complexity: float, error_rate: float, expert: ExpertDomain):
        """Add a new observation to the curve"""
        self.data_points.append((complexity, error_rate))

        if expert not in self.expert_curves:
            self.expert_curves[expert] = []
        self.expert_curves[expert].append((complexity, error_rate))

    def predict_error_rate(self, complexity: float, expert: ExpertDomain = None) -> float:
        """Predict error rate for given complexity"""
        if expert and expert in self.expert_curves:
            curve_data = self.expert_curves[expert]
        else:
            curve_data = self.data_points

        if not curve_data:
            return 0.1  # Default 10% error rate

        # Simple linear interpolation
        curve_data.sort()

        if complexity <= curve_data[0][0]:
            return curve_data[0][1]
        if complexity >= curve_data[-1][0]:
            return curve_data[-1][1]

        # Find surrounding points
        for i in range(len(curve_data) - 1):
            x1, y1 = curve_data[i]
            x2, y2 = curve_data[i + 1]

            if x1 <= complexity <= x2:
                # Linear interpolation
                t = (complexity - x1) / (x2 - x1)
                return y1 + t * (y2 - y1)

        return 0.1  # Fallback


class MultidisciplinaryExpertSystem:
    """System managing multiple expert models for comprehensive analysis"""

    def __init__(self):
        self.experts = {
            ExpertDomain.COMPILER_ARCHITECT: {
                "prompt_prefix": "As a compiler architecture expert specializing in transpilation and AST design:",
                "focus_areas": ["parser design", "AST optimization", "code generation", "type systems"],
                "context_efficiency": 0.95,  # Very efficient with compiler topics
            },
            ExpertDomain.PERFORMANCE_ENGINEER: {
                "prompt_prefix": "As a performance engineering expert focusing on optimization and profiling:",
                "focus_areas": ["performance bottlenecks", "memory optimization", "algorithmic efficiency"],
                "context_efficiency": 0.88,
            },
            ExpertDomain.SECURITY_ANALYST: {
                "prompt_prefix": "As a security analyst expert in code security and vulnerability assessment:",
                "focus_areas": ["injection vulnerabilities", "memory safety", "authentication", "cryptography"],
                "context_efficiency": 0.92,
            },
            ExpertDomain.QA_SPECIALIST: {
                "prompt_prefix": "As a QA specialist expert in testing strategies and quality assurance:",
                "focus_areas": ["test design", "regression testing", "quality metrics", "test automation"],
                "context_efficiency": 0.85,
            },
            ExpertDomain.DEVOPS_ENGINEER: {
                "prompt_prefix": "As a DevOps engineer expert in deployment and infrastructure:",
                "focus_areas": ["CI/CD", "deployment automation", "monitoring", "infrastructure as code"],
                "context_efficiency": 0.80,
            },
            ExpertDomain.CODE_REVIEWER: {
                "prompt_prefix": "As a senior code reviewer expert in code quality and best practices:",
                "focus_areas": ["code style", "maintainability", "design patterns", "code smells"],
                "context_efficiency": 0.90,
            },
            ExpertDomain.GRAMMAR_LINGUIST: {
                "prompt_prefix": "As a programming language grammar expert specializing in syntax design:",
                "focus_areas": ["grammar rules", "syntax parsing", "language design", "formal grammars"],
                "context_efficiency": 0.93,
            },
            ExpertDomain.SYSTEM_DESIGNER: {
                "prompt_prefix": "As a system architecture expert in large-scale system design:",
                "focus_areas": ["system architecture", "scalability", "distributed systems", "API design"],
                "context_efficiency": 0.87,
            }
        }


class LCELYieldOptimizer:
    """Main optimizer for maximizing LCEL utility through yield analysis"""

    def __init__(self):
        self.yield_history: List[AnalysisYield] = []
        self.error_curve = ErrorTendencyCurve()
        self.expert_system = MultidisciplinaryExpertSystem()
        self.context_strategies = self._initialize_context_strategies()

    def _initialize_context_strategies(self) -> Dict[str, Dict]:
        """Initialize different context filling strategies"""
        return {
            "sequential": {
                "description": "One analysis per context window",
                "efficiency": 0.7,
                "error_risk": 0.1,
                "throughput": 1.0
            },
            "batched": {
                "description": "Multiple related analyses per context",
                "efficiency": 0.85,
                "error_risk": 0.15,
                "throughput": 2.5
            },
            "hierarchical": {
                "description": "Main analysis with sub-analyses",
                "efficiency": 0.9,
                "error_risk": 0.2,
                "throughput": 3.0
            },
            "expert_parallel": {
                "description": "Multiple expert perspectives in parallel",
                "efficiency": 0.95,
                "error_risk": 0.08,
                "throughput": 4.0
            },
            "adaptive_depth": {
                "description": "Variable depth based on complexity",
                "efficiency": 0.92,
                "error_risk": 0.12,
                "throughput": 3.5
            }
        }

    def estimate_complexity(self, code_content: str, failure_type: str) -> float:
        """Estimate complexity of the analysis task"""
        # Base complexity from code size
        base_complexity = min(len(code_content) / 1000, 5.0)  # 0-5 scale

        # Adjust based on failure type
        complexity_multipliers = {
            "syntax_error": 1.0,
            "type_error": 1.5,
            "template_parsing": 2.0,
            "memory_safety": 2.5,
            "performance_issue": 2.0,
            "security_vulnerability": 3.0,
            "architecture_design": 4.0,
            "novel_grammar": 5.0
        }

        multiplier = complexity_multipliers.get(failure_type, 1.5)
        return base_complexity * multiplier

    def select_optimal_experts(self, failure_type: str, complexity: float) -> List[ExpertDomain]:
        """Select optimal expert combination based on failure type and complexity"""

        expert_mappings = {
            "syntax_error": [ExpertDomain.COMPILER_ARCHITECT, ExpertDomain.GRAMMAR_LINGUIST],
            "type_error": [ExpertDomain.COMPILER_ARCHITECT, ExpertDomain.CODE_REVIEWER],
            "template_parsing": [ExpertDomain.COMPILER_ARCHITECT, ExpertDomain.GRAMMAR_LINGUIST, ExpertDomain.SYSTEM_DESIGNER],
            "memory_safety": [ExpertDomain.SECURITY_ANALYST, ExpertDomain.PERFORMANCE_ENGINEER],
            "performance_issue": [ExpertDomain.PERFORMANCE_ENGINEER, ExpertDomain.SYSTEM_DESIGNER],
            "security_vulnerability": [ExpertDomain.SECURITY_ANALYST, ExpertDomain.CODE_REVIEWER],
            "architecture_design": [ExpertDomain.SYSTEM_DESIGNER, ExpertDomain.COMPILER_ARCHITECT],
            "novel_grammar": [ExpertDomain.GRAMMAR_LINGUIST, ExpertDomain.COMPILER_ARCHITECT, ExpertDomain.SYSTEM_DESIGNER]
        }

        base_experts = expert_mappings.get(failure_type, [ExpertDomain.CODE_REVIEWER])

        # Add QA specialist for high complexity issues
        if complexity > 3.0 and ExpertDomain.QA_SPECIALIST not in base_experts:
            base_experts.append(ExpertDomain.QA_SPECIALIST)

        return base_experts[:4]  # Limit to 4 experts max for context efficiency

    def optimize_context_filling(
        self,
        code_content: str,
        failure_type: str,
        available_context: int = 100000
    ) -> Dict[str, Any]:
        """Optimize how to fill the context window for maximum yield"""

        complexity = self.estimate_complexity(code_content, failure_type)
        selected_experts = self.select_optimal_experts(failure_type, complexity)

        # Estimate context requirements for different strategies
        strategy_analysis = {}

        for strategy_name, strategy in self.context_strategies.items():
            # Calculate expected tokens usage
            base_tokens = len(code_content.split()) * 1.3  # Rough token estimate

            if strategy_name == "expert_parallel":
                context_needed = base_tokens * len(selected_experts) * 1.2
            elif strategy_name == "hierarchical":
                context_needed = base_tokens * 2.5
            elif strategy_name == "batched":
                context_needed = base_tokens * 1.8
            else:
                context_needed = base_tokens

            if context_needed <= available_context:
                # Calculate expected yield
                predicted_error_rate = self.error_curve.predict_error_rate(complexity)
                expected_fixes = complexity * strategy["efficiency"] * len(selected_experts)
                expected_errors = expected_fixes * predicted_error_rate * strategy["error_risk"]

                net_yield = expected_fixes - (expected_errors * 2)
                efficiency = net_yield / context_needed * 1000  # Per 1K tokens

                strategy_analysis[strategy_name] = {
                    "context_needed": context_needed,
                    "expected_yield": net_yield,
                    "efficiency": efficiency,
                    "fits_context": True,
                    "experts": selected_experts,
                    "risk_score": predicted_error_rate * strategy["error_risk"]
                }
            else:
                strategy_analysis[strategy_name] = {
                    "context_needed": context_needed,
                    "fits_context": False,
                    "efficiency": 0.0
                }

        # Select best viable strategy
        viable_strategies = {k: v for k, v in strategy_analysis.items() if v.get("fits_context", False)}

        if viable_strategies:
            best_strategy = max(viable_strategies.items(), key=lambda x: x[1]["efficiency"])
            optimal_strategy_name, optimal_strategy = best_strategy
        else:
            # Fallback to sequential
            optimal_strategy_name = "sequential"
            optimal_strategy = strategy_analysis["sequential"]

        return {
            "optimal_strategy": optimal_strategy_name,
            "strategy_details": optimal_strategy,
            "all_strategies": strategy_analysis,
            "complexity": complexity,
            "selected_experts": selected_experts,
            "recommendations": self._generate_optimization_recommendations(
                complexity, selected_experts, optimal_strategy_name
            )
        }

    def _generate_optimization_recommendations(
        self,
        complexity: float,
        experts: List[ExpertDomain],
        strategy: str
    ) -> List[str]:
        """Generate specific recommendations for optimization"""

        recommendations = []

        if complexity > 4.0:
            recommendations.append("Consider breaking down into smaller, focused analyses")

        if len(experts) > 3:
            recommendations.append("High expert count detected - ensure parallel processing")

        if strategy == "expert_parallel":
            recommendations.append("Use structured output parsing to aggregate expert opinions")

        if complexity < 2.0:
            recommendations.append("Simple issue - consider batching with related analyses")

        # Add domain-specific recommendations
        if ExpertDomain.SECURITY_ANALYST in experts:
            recommendations.append("Include security testing scenarios in analysis")

        if ExpertDomain.PERFORMANCE_ENGINEER in experts:
            recommendations.append("Add performance benchmarking to validation")

        return recommendations

    def create_optimized_lcel_chain(
        self,
        code_content: str,
        failure_type: str,
        available_context: int = 100000
    ):
        """Create an optimized LCEL chain based on yield analysis"""

        optimization = self.optimize_context_filling(code_content, failure_type, available_context)
        strategy = optimization["optimal_strategy"]
        experts = optimization["selected_experts"]

        print(f"\n=== LCEL Yield Optimization Results ===")
        print(f"Strategy: {strategy}")
        print(f"Complexity: {optimization['complexity']:.2f}")
        print(f"Expected Efficiency: {optimization['strategy_details']['efficiency']:.2f}")
        print(f"Experts: {[e.value for e in experts]}")
        print(f"Recommendations: {optimization['recommendations']}")

        if strategy == "expert_parallel":
            return self._create_parallel_expert_chain(experts, code_content, failure_type)
        elif strategy == "hierarchical":
            return self._create_hierarchical_chain(experts, code_content, failure_type)
        elif strategy == "batched":
            return self._create_batched_chain(experts, code_content, failure_type)
        else:
            return self._create_sequential_chain(experts[0] if experts else ExpertDomain.CODE_REVIEWER,
                                               code_content, failure_type)

    def _create_parallel_expert_chain(self, experts: List[ExpertDomain], code: str, failure_type: str):
        """Create parallel expert analysis chain"""

        expert_chains = {}
        for expert in experts:
            expert_info = self.expert_system.experts[expert]

            prompt = ChatPromptTemplate.from_messages([
                ("system", f"""{expert_info['prompt_prefix']}

                Focus on: {', '.join(expert_info['focus_areas'])}

                Analyze the following code failure and provide:
                1. Root cause analysis from your expertise perspective
                2. Specific fix recommendations
                3. Prevention strategies
                4. Confidence score (0-1)

                Be concise but thorough. Optimize for actionable insights.
                """),
                ("human", f"Failure Type: {failure_type}\n\nCode:\n{code}")
            ])

            expert_chains[expert.value] = prompt | ChatOpenAI(model="gpt-4", temperature=0.2)

        # Parallel execution
        parallel_chain = RunnableParallel(expert_chains)

        # Aggregation chain
        aggregation_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a senior technical lead aggregating expert analyses.

            Synthesize the expert opinions into:
            1. Consensus findings
            2. Conflicting opinions (if any)
            3. Prioritized action plan
            4. Overall confidence assessment

            Focus on maximizing actionable yield from the combined analysis."""),
            ("human", "Expert Analyses:\n{expert_outputs}")
        ])

        aggregation_chain = aggregation_prompt | ChatOpenAI(model="gpt-4", temperature=0.1)

        # Complete chain
        return parallel_chain | (lambda outputs: {"expert_outputs": json.dumps(outputs, indent=2)}) | aggregation_chain

    def _create_hierarchical_chain(self, experts: List[ExpertDomain], code: str, failure_type: str):
        """Create hierarchical analysis chain"""

        # Primary analysis
        primary_expert = experts[0]
        primary_info = self.expert_system.experts[primary_expert]

        primary_prompt = ChatPromptTemplate.from_messages([
            ("system", f"""{primary_info['prompt_prefix']}

            Provide a comprehensive analysis that will guide secondary experts:
            1. Initial assessment and hypothesis
            2. Key areas requiring secondary analysis
            3. Specific questions for other experts
            """),
            ("human", f"Failure Type: {failure_type}\n\nCode:\n{code}")
        ])

        # Secondary analyses based on primary findings
        secondary_chains = {}
        for expert in experts[1:]:
            expert_info = self.expert_system.experts[expert]

            secondary_prompt = ChatPromptTemplate.from_messages([
                ("system", f"""{expert_info['prompt_prefix']}

                Based on the primary analysis, provide detailed insights on your expertise areas.
                """),
                ("human", "Primary Analysis:\n{primary_analysis}\n\nOriginal Issue:\n{original_code}")
            ])

            secondary_chains[expert.value] = secondary_prompt | ChatOpenAI(model="gpt-4", temperature=0.2)

        # Build hierarchical chain
        primary_chain = primary_prompt | ChatOpenAI(model="gpt-4", temperature=0.1)

        if secondary_chains:
            secondary_parallel = RunnableParallel(secondary_chains)

            final_synthesis = ChatPromptTemplate.from_messages([
                ("system", "Synthesize primary and secondary analyses into actionable recommendations."),
                ("human", "Primary: {primary}\nSecondary: {secondary}")
            ]) | ChatOpenAI(model="gpt-4", temperature=0.1)

            return (
                {"primary_analysis": primary_chain, "original_code": lambda x: code}
                | RunnablePassthrough.assign(
                    secondary=secondary_parallel
                )
                | {"primary": lambda x: x["primary_analysis"], "secondary": lambda x: json.dumps(x["secondary"], indent=2)}
                | final_synthesis
            )
        else:
            return primary_chain

    def _create_batched_chain(self, experts: List[ExpertDomain], code: str, failure_type: str):
        """Create batched analysis chain for multiple related issues"""

        # This would analyze multiple related issues in a single context
        # For now, create an enhanced single analysis
        primary_expert = experts[0]
        expert_info = self.expert_system.experts[primary_expert]

        prompt = ChatPromptTemplate.from_messages([
            ("system", f"""{expert_info['prompt_prefix']}

            Perform a comprehensive batched analysis covering:
            1. Primary issue analysis
            2. Related potential issues
            3. Systematic prevention strategies
            4. Broader architectural implications

            Maximize the utility of this analysis session.
            """),
            ("human", f"Failure Type: {failure_type}\n\nCode:\n{code}")
        ])

        return prompt | ChatOpenAI(model="gpt-4", temperature=0.2)

    def _create_sequential_chain(self, expert: ExpertDomain, code: str, failure_type: str):
        """Create simple sequential analysis chain"""

        expert_info = self.expert_system.experts[expert]

        prompt = ChatPromptTemplate.from_messages([
            ("system", f"""{expert_info['prompt_prefix']}

            Provide focused analysis optimized for quick resolution:
            1. Root cause identification
            2. Immediate fix
            3. Quick verification steps
            """),
            ("human", f"Failure Type: {failure_type}\n\nCode:\n{code}")
        ])

        return prompt | ChatOpenAI(model="gpt-4", temperature=0.1)

    def track_yield(self, session_id: str, analysis_result: Dict, execution_metrics: Dict):
        """Track the yield from an analysis session"""

        yield_record = AnalysisYield(
            session_id=session_id,
            expert_domain=analysis_result.get("expert_domain", ExpertDomain.CODE_REVIEWER),
            input_size=execution_metrics.get("input_tokens", 0),
            fixes_identified=analysis_result.get("fixes_count", 0),
            errors_introduced=analysis_result.get("errors_count", 0),
            confidence_score=analysis_result.get("confidence", 0.5),
            context_utilization=ContextUtilization(
                total_tokens=execution_metrics.get("total_tokens", 0),
                analysis_tokens=execution_metrics.get("analysis_tokens", 0),
                code_tokens=execution_metrics.get("code_tokens", 0),
                metadata_tokens=execution_metrics.get("metadata_tokens", 0)
            ),
            execution_time=execution_metrics.get("execution_time", 0.0)
        )

        self.yield_history.append(yield_record)

        # Update error tendency curve
        complexity = analysis_result.get("complexity", 1.0)
        error_rate = yield_record.errors_introduced / max(yield_record.fixes_identified, 1)
        self.error_curve.add_observation(complexity, error_rate, yield_record.expert_domain)

    def generate_yield_report(self) -> Dict[str, Any]:
        """Generate comprehensive yield analysis report"""

        if not self.yield_history:
            return {"status": "No yield data available"}

        # Calculate overall metrics
        total_sessions = len(self.yield_history)
        avg_efficiency = statistics.mean([y.efficiency_score for y in self.yield_history])
        avg_net_yield = statistics.mean([y.net_yield for y in self.yield_history])

        # Expert performance analysis
        expert_performance = {}
        for expert in ExpertDomain:
            expert_yields = [y for y in self.yield_history if y.expert_domain == expert]
            if expert_yields:
                expert_performance[expert.value] = {
                    "sessions": len(expert_yields),
                    "avg_efficiency": statistics.mean([y.efficiency_score for y in expert_yields]),
                    "avg_net_yield": statistics.mean([y.net_yield for y in expert_yields]),
                    "success_rate": len([y for y in expert_yields if y.net_yield > 0]) / len(expert_yields)
                }

        # Context utilization analysis
        context_metrics = {
            "avg_efficiency_ratio": statistics.mean([y.context_utilization.efficiency_ratio for y in self.yield_history]),
            "avg_density_score": statistics.mean([y.context_utilization.density_score for y in self.yield_history])
        }

        return {
            "overall_metrics": {
                "total_sessions": total_sessions,
                "avg_efficiency": avg_efficiency,
                "avg_net_yield": avg_net_yield
            },
            "expert_performance": expert_performance,
            "context_utilization": context_metrics,
            "error_curve_data": self.error_curve.data_points,
            "recommendations": self._generate_yield_recommendations()
        }

    def _generate_yield_recommendations(self) -> List[str]:
        """Generate recommendations based on yield analysis"""

        recommendations = []

        if not self.yield_history:
            return ["Insufficient data for recommendations"]

        avg_efficiency = statistics.mean([y.efficiency_score for y in self.yield_history])

        if avg_efficiency < 0.1:
            recommendations.append("Low efficiency detected - consider batching related analyses")

        if avg_efficiency > 0.5:
            recommendations.append("High efficiency achieved - current strategy is optimal")

        # Context utilization recommendations
        avg_density = statistics.mean([y.context_utilization.density_score for y in self.yield_history])

        if avg_density < 0.7:
            recommendations.append("Context windows underutilized - increase analysis depth")

        if avg_density > 0.95:
            recommendations.append("Context windows may be overpacked - risk of information loss")

        return recommendations


# Example usage and demonstration
if __name__ == "__main__":
    optimizer = LCELYieldOptimizer()

    # Example code with failure
    sample_code = """
    // Stage1 transpiler issue
    main: () -> int = {
        template<typename T>
        concept Printable = requires(T t) {
            std::cout << t;
        };

        print: (x: Printable auto) = {
            std::cout << x << "\\n";
        };

        print("Hello");
        return 0;
    }
    """

    # Analyze optimal strategy
    result = optimizer.optimize_context_filling(
        sample_code,
        "template_parsing",
        available_context=120000
    )

    print("=== LCEL Yield Optimization Analysis ===\n")
    print(f"Optimal Strategy: {result['optimal_strategy']}")
    print(f"Complexity Score: {result['complexity']:.2f}")
    print(f"Selected Experts: {[e.value for e in result['selected_experts']]}")
    print(f"\nRecommendations:")
    for rec in result['recommendations']:
        print(f"  - {rec}")

    # Create and demonstrate the optimized chain
    chain = optimizer.create_optimized_lcel_chain(sample_code, "template_parsing")

    # Show strategy comparison
    print(f"\n=== Strategy Comparison ===")
    for strategy, details in result['all_strategies'].items():
        if details.get('fits_context', False):
            print(f"{strategy:15} - Efficiency: {details['efficiency']:6.2f}, "
                  f"Risk: {details.get('risk_score', 0):.2f}, "
                  f"Context: {details['context_needed']:,} tokens")

    print(f"\n=== Multidisciplinary Expert System ===")
    print(f"Available Experts: {len(optimizer.expert_system.experts)}")
    for expert, info in optimizer.expert_system.experts.items():
        print(f"  {expert.value:20} - Efficiency: {info['context_efficiency']:.2f}")