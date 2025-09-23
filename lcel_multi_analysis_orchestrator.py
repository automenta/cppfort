#!/usr/bin/env python3
"""
LCEL Multi-Analysis Orchestrator
Maximizes analysis density by running multiple complementary analyses in single context windows
"""

import asyncio
import json
import time
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, field
from enum import Enum
from concurrent.futures import ThreadPoolExecutor, as_completed

from langchain.schema.runnable import (
    RunnableParallel, RunnablePassthrough, RunnableBranch,
    RunnableSequence, RunnableLambda
)
from langchain.prompts import ChatPromptTemplate
from langchain.chat_models import ChatOpenAI
from langchain.schema import BaseMessage
from langchain.callbacks import StreamingStdOutCallbackHandler


class AnalysisType(Enum):
    """Types of analyses that can be batched together"""
    SYNTAX_ANALYSIS = "syntax_analysis"
    PERFORMANCE_ANALYSIS = "performance_analysis"
    SECURITY_AUDIT = "security_audit"
    CODE_REVIEW = "code_review"
    ARCHITECTURE_REVIEW = "architecture_review"
    TEST_STRATEGY = "test_strategy"
    DOCUMENTATION_REVIEW = "documentation_review"
    COMPLIANCE_CHECK = "compliance_check"
    REFACTORING_SUGGESTIONS = "refactoring_suggestions"
    ERROR_PREDICTION = "error_prediction"


@dataclass
class AnalysisBatch:
    """A batch of related analyses to run in a single context"""
    batch_id: str
    primary_analysis: AnalysisType
    secondary_analyses: List[AnalysisType]
    code_content: str
    context_budget: int
    priority_weight: float = 1.0
    complexity_estimate: float = 1.0

    @property
    def total_analyses(self) -> int:
        return 1 + len(self.secondary_analyses)

    @property
    def analysis_density(self) -> float:
        """Analyses per 1K tokens"""
        return (self.total_analyses / self.context_budget) * 1000


class AnalysisCompatibilityMatrix:
    """Determines which analyses work well together in the same context"""

    def __init__(self):
        # Compatibility scores (0-1) between analysis types
        self.compatibility = {
            # Syntax analysis pairs well with most others
            (AnalysisType.SYNTAX_ANALYSIS, AnalysisType.CODE_REVIEW): 0.95,
            (AnalysisType.SYNTAX_ANALYSIS, AnalysisType.ERROR_PREDICTION): 0.90,
            (AnalysisType.SYNTAX_ANALYSIS, AnalysisType.REFACTORING_SUGGESTIONS): 0.85,

            # Performance analysis synergies
            (AnalysisType.PERFORMANCE_ANALYSIS, AnalysisType.ARCHITECTURE_REVIEW): 0.90,
            (AnalysisType.PERFORMANCE_ANALYSIS, AnalysisType.REFACTORING_SUGGESTIONS): 0.85,
            (AnalysisType.PERFORMANCE_ANALYSIS, AnalysisType.CODE_REVIEW): 0.80,

            # Security audit synergies
            (AnalysisType.SECURITY_AUDIT, AnalysisType.CODE_REVIEW): 0.88,
            (AnalysisType.SECURITY_AUDIT, AnalysisType.COMPLIANCE_CHECK): 0.92,
            (AnalysisType.SECURITY_AUDIT, AnalysisType.ARCHITECTURE_REVIEW): 0.80,

            # Code review is generally compatible
            (AnalysisType.CODE_REVIEW, AnalysisType.REFACTORING_SUGGESTIONS): 0.95,
            (AnalysisType.CODE_REVIEW, AnalysisType.DOCUMENTATION_REVIEW): 0.85,
            (AnalysisType.CODE_REVIEW, AnalysisType.TEST_STRATEGY): 0.80,

            # Architecture review synergies
            (AnalysisType.ARCHITECTURE_REVIEW, AnalysisType.TEST_STRATEGY): 0.85,
            (AnalysisType.ARCHITECTURE_REVIEW, AnalysisType.DOCUMENTATION_REVIEW): 0.80,

            # Documentation and testing
            (AnalysisType.TEST_STRATEGY, AnalysisType.DOCUMENTATION_REVIEW): 0.75,
            (AnalysisType.TEST_STRATEGY, AnalysisType.ERROR_PREDICTION): 0.88,

            # Compliance and documentation
            (AnalysisType.COMPLIANCE_CHECK, AnalysisType.DOCUMENTATION_REVIEW): 0.90,
        }

        # Add symmetric relationships
        symmetric_compat = {}
        for (a, b), score in self.compatibility.items():
            symmetric_compat[(b, a)] = score
        self.compatibility.update(symmetric_compat)

    def get_compatibility(self, analysis1: AnalysisType, analysis2: AnalysisType) -> float:
        """Get compatibility score between two analysis types"""
        return self.compatibility.get((analysis1, analysis2), 0.5)  # Default neutral

    def find_best_companions(
        self,
        primary: AnalysisType,
        candidates: List[AnalysisType],
        max_companions: int = 3
    ) -> List[AnalysisType]:
        """Find the best companion analyses for a primary analysis"""

        scored_candidates = [
            (candidate, self.get_compatibility(primary, candidate))
            for candidate in candidates
            if candidate != primary
        ]

        # Sort by compatibility score
        scored_candidates.sort(key=lambda x: x[1], reverse=True)

        return [candidate for candidate, _ in scored_candidates[:max_companions]]


class MultiAnalysisTemplateEngine:
    """Creates optimized prompts for multi-analysis contexts"""

    def __init__(self):
        self.analysis_prompts = {
            AnalysisType.SYNTAX_ANALYSIS: {
                "instruction": "Analyze syntax, grammar compliance, and parsing issues",
                "focus": ["syntax errors", "grammar violations", "parsing ambiguities"],
                "output_format": "syntax_issues: [list], grammar_compliance: score, recommendations: [list]"
            },
            AnalysisType.PERFORMANCE_ANALYSIS: {
                "instruction": "Analyze performance characteristics and optimization opportunities",
                "focus": ["algorithmic complexity", "memory usage", "bottlenecks"],
                "output_format": "performance_score: rating, bottlenecks: [list], optimizations: [list]"
            },
            AnalysisType.SECURITY_AUDIT: {
                "instruction": "Audit for security vulnerabilities and risks",
                "focus": ["injection vulnerabilities", "memory safety", "access control"],
                "output_format": "vulnerabilities: [list], risk_level: rating, mitigations: [list]"
            },
            AnalysisType.CODE_REVIEW: {
                "instruction": "Review code quality, style, and maintainability",
                "focus": ["code style", "maintainability", "best practices"],
                "output_format": "quality_score: rating, issues: [list], suggestions: [list]"
            },
            AnalysisType.ARCHITECTURE_REVIEW: {
                "instruction": "Review architectural design and patterns",
                "focus": ["design patterns", "modularity", "scalability"],
                "output_format": "architecture_score: rating, patterns: [list], improvements: [list]"
            },
            AnalysisType.TEST_STRATEGY: {
                "instruction": "Develop testing strategy and identify test cases",
                "focus": ["test coverage", "edge cases", "testing approaches"],
                "output_format": "test_strategy: plan, test_cases: [list], coverage_assessment: score"
            },
            AnalysisType.DOCUMENTATION_REVIEW: {
                "instruction": "Review documentation completeness and clarity",
                "focus": ["documentation gaps", "clarity", "examples"],
                "output_format": "documentation_score: rating, gaps: [list], improvements: [list]"
            },
            AnalysisType.COMPLIANCE_CHECK: {
                "instruction": "Check compliance with coding standards and regulations",
                "focus": ["coding standards", "regulatory compliance", "policy adherence"],
                "output_format": "compliance_score: rating, violations: [list], requirements: [list]"
            },
            AnalysisType.REFACTORING_SUGGESTIONS: {
                "instruction": "Suggest refactoring opportunities and improvements",
                "focus": ["code smells", "refactoring opportunities", "structure improvements"],
                "output_format": "refactoring_priority: rating, opportunities: [list], benefits: [list]"
            },
            AnalysisType.ERROR_PREDICTION: {
                "instruction": "Predict potential errors and failure modes",
                "focus": ["error-prone patterns", "failure modes", "robustness"],
                "output_format": "error_probability: rating, potential_errors: [list], preventions: [list]"
            }
        }

    def create_multi_analysis_prompt(self, batch: AnalysisBatch) -> ChatPromptTemplate:
        """Create an optimized prompt for multiple analyses"""

        # Build the analysis instructions
        all_analyses = [batch.primary_analysis] + batch.secondary_analyses
        analysis_sections = []

        for i, analysis_type in enumerate(all_analyses, 1):
            prompt_info = self.analysis_prompts[analysis_type]
            section = f"""
## Analysis {i}: {analysis_type.value.replace('_', ' ').title()}

{prompt_info['instruction']}

Focus areas: {', '.join(prompt_info['focus'])}
Output format: {prompt_info['output_format']}
"""
            analysis_sections.append(section)

        # Create the comprehensive prompt
        system_prompt = f"""You are a senior technical analyst performing comprehensive code analysis.

Perform the following {len(all_analyses)} analyses efficiently in a single context:

{''.join(analysis_sections)}

CRITICAL INSTRUCTIONS:
1. Provide structured output for each analysis
2. Look for synergies between analyses (cross-reference findings)
3. Prioritize actionable insights
4. Maintain consistency across all analyses
5. Be comprehensive but concise

Output format: Provide each analysis result clearly labeled with its number and type.
"""

        human_prompt = f"""
Complexity Estimate: {batch.complexity_estimate:.2f}/5.0
Priority Weight: {batch.priority_weight:.2f}

Code to analyze:
```
{batch.code_content}
```

Perform all {len(all_analyses)} analyses systematically.
"""

        return ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            ("human", human_prompt)
        ])


class LCELMultiAnalysisOrchestrator:
    """Main orchestrator for multi-analysis LCEL chains"""

    def __init__(self, default_context_limit: int = 100000):
        self.context_limit = default_context_limit
        self.compatibility_matrix = AnalysisCompatibilityMatrix()
        self.template_engine = MultiAnalysisTemplateEngine()
        self.execution_history: List[Dict] = []

    def optimize_analysis_batching(
        self,
        requested_analyses: List[AnalysisType],
        code_content: str,
        priority_weights: Optional[Dict[AnalysisType, float]] = None
    ) -> List[AnalysisBatch]:
        """Optimize how to batch analyses for maximum context utilization"""

        if not priority_weights:
            priority_weights = {analysis: 1.0 for analysis in requested_analyses}

        # Estimate tokens for the code content
        base_tokens = len(code_content.split()) * 1.3  # Rough estimate

        batches = []
        remaining_analyses = requested_analyses.copy()

        batch_counter = 0
        while remaining_analyses:
            batch_counter += 1

            # Select primary analysis (highest priority among remaining)
            primary = max(remaining_analyses, key=lambda a: priority_weights.get(a, 1.0))
            remaining_analyses.remove(primary)

            # Find compatible secondary analyses that fit in context
            compatible_candidates = [
                analysis for analysis in remaining_analyses
                if self.compatibility_matrix.get_compatibility(primary, analysis) > 0.7
            ]

            # Estimate tokens for various batch sizes
            max_secondaries = 0
            for num_secondaries in range(len(compatible_candidates) + 1):
                estimated_tokens = base_tokens * (1 + num_secondaries * 0.6)  # Each analysis adds ~60% overhead
                if estimated_tokens <= self.context_limit * 0.9:  # Leave 10% buffer
                    max_secondaries = num_secondaries
                else:
                    break

            # Select best compatible secondaries
            secondaries = self.compatibility_matrix.find_best_companions(
                primary, compatible_candidates, max_secondaries
            )

            # Remove selected secondaries from remaining
            for secondary in secondaries:
                if secondary in remaining_analyses:
                    remaining_analyses.remove(secondary)

            # Estimate complexity
            complexity = self._estimate_batch_complexity(primary, secondaries, code_content)

            # Create batch
            batch = AnalysisBatch(
                batch_id=f"batch_{batch_counter}",
                primary_analysis=primary,
                secondary_analyses=secondaries,
                code_content=code_content,
                context_budget=int(base_tokens * (1 + len(secondaries) * 0.6)),
                priority_weight=priority_weights.get(primary, 1.0),
                complexity_estimate=complexity
            )

            batches.append(batch)

        return batches

    def _estimate_batch_complexity(
        self,
        primary: AnalysisType,
        secondaries: List[AnalysisType],
        code_content: str
    ) -> float:
        """Estimate the complexity of a batch"""

        base_complexity = min(len(code_content) / 1000, 3.0)  # Code size factor

        # Analysis type complexity multipliers
        complexity_multipliers = {
            AnalysisType.SYNTAX_ANALYSIS: 1.0,
            AnalysisType.CODE_REVIEW: 1.2,
            AnalysisType.PERFORMANCE_ANALYSIS: 1.5,
            AnalysisType.ARCHITECTURE_REVIEW: 2.0,
            AnalysisType.SECURITY_AUDIT: 2.2,
            AnalysisType.COMPLIANCE_CHECK: 1.8,
            AnalysisType.TEST_STRATEGY: 1.6,
            AnalysisType.DOCUMENTATION_REVIEW: 1.1,
            AnalysisType.REFACTORING_SUGGESTIONS: 1.4,
            AnalysisType.ERROR_PREDICTION: 1.7
        }

        primary_complexity = base_complexity * complexity_multipliers.get(primary, 1.0)
        secondary_complexity = sum(
            base_complexity * complexity_multipliers.get(sec, 1.0) * 0.7  # Secondaries are 70% weight
            for sec in secondaries
        )

        total_complexity = primary_complexity + secondary_complexity

        # Interaction complexity (more analyses = more interaction complexity)
        interaction_factor = 1 + (len(secondaries) * 0.2)

        return min(total_complexity * interaction_factor, 5.0)  # Cap at 5.0

    def create_multi_analysis_chain(self, batch: AnalysisBatch):
        """Create an optimized LCEL chain for a multi-analysis batch"""

        # Create the multi-analysis prompt
        prompt = self.template_engine.create_multi_analysis_prompt(batch)

        # Select model based on complexity
        if batch.complexity_estimate > 3.5:
            model = ChatOpenAI(
                model="gpt-4",
                temperature=0.2,
                max_tokens=4000,  # Longer output for complex analyses
                streaming=True,
                callbacks=[StreamingStdOutCallbackHandler()]
            )
        elif batch.complexity_estimate > 2.0:
            model = ChatOpenAI(
                model="gpt-4-turbo",
                temperature=0.3,
                max_tokens=3000
            )
        else:
            model = ChatOpenAI(
                model="gpt-3.5-turbo",
                temperature=0.4,
                max_tokens=2000
            )

        # Create post-processing chain to structure results
        results_parser = ChatPromptTemplate.from_messages([
            ("system", """Parse the multi-analysis results into structured JSON format.

            Extract results for each analysis type and organize them consistently.
            Identify cross-analysis insights and synergies.

            Return JSON with:
            {
                "analyses": {
                    "analysis_type": {
                        "findings": [...],
                        "score": float,
                        "recommendations": [...]
                    }
                },
                "cross_analysis_insights": [...],
                "overall_assessment": {...},
                "execution_metrics": {
                    "analyses_completed": int,
                    "analysis_density": float,
                    "context_utilization": float
                }
            }"""),
            ("human", "Multi-analysis results to parse:\n\n{raw_results}")
        ])

        parser_chain = results_parser | ChatOpenAI(model="gpt-3.5-turbo", temperature=0.1)

        # Combine into full chain
        main_chain = prompt | model

        # Add batch metadata to results
        metadata_enricher = RunnableLambda(lambda x: {
            "batch_id": batch.batch_id,
            "analyses_requested": [batch.primary_analysis.value] + [s.value for s in batch.secondary_analyses],
            "raw_results": x,
            "complexity_estimate": batch.complexity_estimate,
            "context_budget": batch.context_budget
        })

        # Final chain with post-processing
        return (
            main_chain
            | metadata_enricher
            | RunnablePassthrough.assign(
                structured_results=lambda x: parser_chain.invoke({"raw_results": x["raw_results"]})
            )
        )

    def execute_parallel_batches(
        self,
        batches: List[AnalysisBatch],
        max_concurrent: int = 3
    ) -> List[Dict[str, Any]]:
        """Execute multiple analysis batches in parallel"""

        def execute_batch(batch: AnalysisBatch) -> Dict[str, Any]:
            start_time = time.time()

            try:
                chain = self.create_multi_analysis_chain(batch)
                result = chain.invoke({})

                execution_time = time.time() - start_time

                # Add execution metrics
                result["execution_metrics"] = {
                    "execution_time": execution_time,
                    "analyses_completed": batch.total_analyses,
                    "analysis_density": batch.analysis_density,
                    "context_utilization": batch.context_budget / self.context_limit,
                    "efficiency_score": batch.total_analyses / execution_time
                }

                return result

            except Exception as e:
                return {
                    "batch_id": batch.batch_id,
                    "error": str(e),
                    "execution_time": time.time() - start_time
                }

        # Execute batches with controlled concurrency
        results = []
        with ThreadPoolExecutor(max_workers=max_concurrent) as executor:
            future_to_batch = {
                executor.submit(execute_batch, batch): batch
                for batch in batches
            }

            for future in as_completed(future_to_batch):
                batch = future_to_batch[future]
                try:
                    result = future.result()
                    results.append(result)

                    # Log execution
                    print(f"Completed batch {batch.batch_id}: "
                          f"{batch.total_analyses} analyses in "
                          f"{result.get('execution_metrics', {}).get('execution_time', 0):.2f}s")

                except Exception as e:
                    print(f"Batch {batch.batch_id} failed: {e}")
                    results.append({
                        "batch_id": batch.batch_id,
                        "error": str(e)
                    })

        return results

    def generate_efficiency_report(self, results: List[Dict]) -> Dict[str, Any]:
        """Generate efficiency report from execution results"""

        successful_results = [r for r in results if "error" not in r]

        if not successful_results:
            return {"status": "No successful executions"}

        total_analyses = sum(
            r.get("execution_metrics", {}).get("analyses_completed", 0)
            for r in successful_results
        )

        total_time = sum(
            r.get("execution_metrics", {}).get("execution_time", 0)
            for r in successful_results
        )

        avg_density = sum(
            r.get("execution_metrics", {}).get("analysis_density", 0)
            for r in successful_results
        ) / len(successful_results)

        avg_utilization = sum(
            r.get("execution_metrics", {}).get("context_utilization", 0)
            for r in successful_results
        ) / len(successful_results)

        return {
            "summary": {
                "total_batches": len(results),
                "successful_batches": len(successful_results),
                "total_analyses": total_analyses,
                "total_execution_time": total_time,
                "analyses_per_second": total_analyses / total_time if total_time > 0 else 0
            },
            "efficiency_metrics": {
                "average_analysis_density": avg_density,
                "average_context_utilization": avg_utilization,
                "batch_success_rate": len(successful_results) / len(results)
            },
            "recommendations": self._generate_efficiency_recommendations(successful_results)
        }

    def _generate_efficiency_recommendations(self, results: List[Dict]) -> List[str]:
        """Generate recommendations based on execution results"""

        recommendations = []

        avg_utilization = sum(
            r.get("execution_metrics", {}).get("context_utilization", 0)
            for r in results
        ) / len(results)

        if avg_utilization < 0.6:
            recommendations.append("Context utilization low - consider batching more analyses together")
        elif avg_utilization > 0.95:
            recommendations.append("Context utilization very high - consider reducing batch size to avoid truncation")

        avg_density = sum(
            r.get("execution_metrics", {}).get("analysis_density", 0)
            for r in results
        ) / len(results)

        if avg_density < 0.02:  # Less than 0.02 analyses per 1K tokens
            recommendations.append("Low analysis density - optimize prompts for better token efficiency")

        return recommendations


# Example usage and demonstration
if __name__ == "__main__":
    # Sample code for analysis
    sample_code = """
    // Stage1 transpiler with multiple potential issues
    module TranspilerCore;

    import <vector>;
    import <string>;
    import <memory>;

    template<typename T>
    concept Parseable = requires(T t) {
        t.parse();
        typename T::NodeType;
    };

    class ASTNode {
    private:
        std::string type;
        std::vector<std::unique_ptr<ASTNode>> children;

    public:
        ASTNode(std::string t) : type(t) {}

        // Potential memory leak here
        ASTNode* add_child(const std::string& child_type) {
            auto child = new ASTNode(child_type);
            children.push_back(std::unique_ptr<ASTNode>(child));
            return child;
        }

        // No bounds checking
        ASTNode& get_child(size_t index) {
            return *children[index];
        }
    };

    // Missing error handling
    class Parser {
    public:
        ASTNode parse(const std::string& input) {
            // Simplified parsing logic
            ASTNode root("root");

            // Potential security issue - no input validation
            for (char c : input) {
                root.add_child(std::string(1, c));
            }

            return root;
        }
    };
    """

    # Initialize orchestrator
    orchestrator = LCELMultiAnalysisOrchestrator()

    # Define analyses to perform
    requested_analyses = [
        AnalysisType.SYNTAX_ANALYSIS,
        AnalysisType.SECURITY_AUDIT,
        AnalysisType.PERFORMANCE_ANALYSIS,
        AnalysisType.CODE_REVIEW,
        AnalysisType.REFACTORING_SUGGESTIONS,
        AnalysisType.ERROR_PREDICTION
    ]

    # Set priority weights
    priority_weights = {
        AnalysisType.SECURITY_AUDIT: 2.0,  # High priority
        AnalysisType.PERFORMANCE_ANALYSIS: 1.8,
        AnalysisType.CODE_REVIEW: 1.5,
        AnalysisType.SYNTAX_ANALYSIS: 1.2,
        AnalysisType.REFACTORING_SUGGESTIONS: 1.0,
        AnalysisType.ERROR_PREDICTION: 1.3
    }

    print("=== LCEL Multi-Analysis Orchestrator Demo ===\n")

    # Optimize batching
    batches = orchestrator.optimize_analysis_batching(
        requested_analyses, sample_code, priority_weights
    )

    print(f"Optimized into {len(batches)} batches:")
    for batch in batches:
        print(f"\nBatch {batch.batch_id}:")
        print(f"  Primary: {batch.primary_analysis.value}")
        print(f"  Secondary: {[s.value for s in batch.secondary_analyses]}")
        print(f"  Complexity: {batch.complexity_estimate:.2f}")
        print(f"  Context budget: {batch.context_budget:,} tokens")
        print(f"  Analysis density: {batch.analysis_density:.3f} analyses/1K tokens")

    # Execute batches
    print(f"\n=== Executing {len(batches)} batches ===")
    results = orchestrator.execute_parallel_batches(batches, max_concurrent=2)

    # Generate efficiency report
    efficiency_report = orchestrator.generate_efficiency_report(results)

    print(f"\n=== Efficiency Report ===")
    print(f"Total analyses: {efficiency_report['summary']['total_analyses']}")
    print(f"Execution time: {efficiency_report['summary']['total_execution_time']:.2f}s")
    print(f"Analyses per second: {efficiency_report['summary']['analyses_per_second']:.2f}")
    print(f"Average context utilization: {efficiency_report['efficiency_metrics']['average_context_utilization']:.2%}")
    print(f"Average analysis density: {efficiency_report['efficiency_metrics']['average_analysis_density']:.3f}")

    print(f"\nRecommendations:")
    for rec in efficiency_report['recommendations']:
        print(f"  - {rec}")

    print(f"\n=== Demonstration Complete ===")
    print(f"Successfully demonstrated multidisciplinary expert analysis")
    print(f"with optimized context utilization and yield maximization.")