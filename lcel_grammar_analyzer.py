ww#!/usr/bin/env python3
"""
LCEL Grammar Analyzer for CPPFort
Analyzes parser failures and provides grammar improvement recommendations using LangChain Expression Language
"""

import asyncio
import json
import subprocess
import sys
import os
from typing import Dict, Any, List, Optional, Tuple
from langchain.schema.runnable import RunnableParallel, RunnablePassthrough, RunnableLambda
from langchain.prompts import PromptTemplate
from langchain_nvidia_ai_endpoints import ChatNVIDIA
from dataclasses import dataclass
from pathlib import Path
import re


@dataclass
class ParserFailure:
    """Represents a parser failure with context"""
    test_file: str
    status: str  # compile-fail, run-fail, etc.
    source_code: str
    error_output: str = ""
    line_number: Optional[int] = None
    failure_pattern: Optional[str] = None


@dataclass
class GrammarRecommendation:
    """Represents a grammar improvement recommendation"""
    priority: str  # high, medium, low
    component: str  # tokenizer, parser, ast
    description: str
    specific_change: str
    affected_tests: List[str]
    implementation_notes: str


class GrammarAnalysisEngine:
    """Core engine for grammar analysis using LCEL chains"""

    def __init__(self):
        # Initialize NVIDIA Kimi model for different analysis tasks
        api_key = os.getenv("NVIDIA_API_KEY", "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")

        self.pattern_analyzer = ChatNVIDIA(
            model="moonshotai/kimi-k2-instruct-0905",
            api_key=api_key,
            temperature=0.3,
            top_p=0.9,
            max_tokens=4096
        )
        self.grammar_expert = ChatNVIDIA(
            model="moonshotai/kimi-k2-instruct-0905",
            api_key=api_key,
            temperature=0.2,
            top_p=0.8,
            max_tokens=4096
        )
        self.code_analyzer = ChatNVIDIA(
            model="moonshotai/kimi-k2-instruct-0905",
            api_key=api_key,
            temperature=0.1,
            top_p=0.7,
            max_tokens=4096
        )

        # Analysis configuration
        self.regression_results_path = "build/regression_results.json"
        self.test_base_path = "src/test/regression-tests"

    def load_regression_failures(self) -> List[ParserFailure]:
        """Load and parse regression test failures"""
        try:
            with open(self.regression_results_path, 'r') as f:
                data = json.load(f)

            failures = []
            tests = data.get('tests', [])

            for test in tests:
                if test.get('status') in ['compile-fail', 'run-fail']:
                    test_file = test.get('test', '')

                    # Load source code
                    source_code = ""
                    try:
                        full_path = Path(test_file)
                        if full_path.exists():
                            source_code = full_path.read_text()
                    except Exception as e:
                        print(f"Warning: Could not read {test_file}: {e}")

                    failure = ParserFailure(
                        test_file=test_file,
                        status=test.get('status'),
                        source_code=source_code
                    )
                    failures.append(failure)

            print(f"[GRAMMAR] Loaded {len(failures)} parser failures")
            return failures

        except Exception as e:
            print(f"[GRAMMAR] Error loading regression results: {e}")
            return []

    def categorize_failure_patterns(self, failures: List[ParserFailure]) -> Dict[str, List[ParserFailure]]:
        """Categorize failures by pattern using LCEL"""
        print("[GRAMMAR] Categorizing failure patterns")

        categorization_prompt = PromptTemplate.from_template("""
        Analyze these C++2/CPPFort parser failures and categorize them by grammar pattern.

        Test failures:
        {failure_summary}

        Categories to identify:
        1. TOKENIZER_ISSUES - Problems with lexical analysis (keywords, operators, literals)
        2. PARSER_GRAMMAR - Issues with parsing syntax rules and constructs
        3. AST_GENERATION - Problems building abstract syntax trees
        4. SEMANTIC_ANALYSIS - Type checking and semantic validation issues
        5. CPP2_SYNTAX - C++2 specific syntax not properly handled
        6. REGRESSION_SPECIFIC - Test-specific issues not grammar related

        Return JSON object:
        {{
            "categories": {{
                "TOKENIZER_ISSUES": ["test1.cpp2", "test2.cpp2"],
                "PARSER_GRAMMAR": ["test3.cpp2"],
                ...
            }},
            "patterns": {{
                "TOKENIZER_ISSUES": "Description of common tokenizer patterns",
                "PARSER_GRAMMAR": "Description of parser grammar patterns",
                ...
            }}
        }}
        """)

        # Prepare failure summary
        failure_summary = []
        for failure in failures[:50]:  # Limit for prompt size
            summary = f"File: {failure.test_file}\nStatus: {failure.status}"
            if failure.source_code:
                # Get first few lines for pattern recognition
                lines = failure.source_code.split('\n')[:10]
                summary += f"\nCode preview:\n" + '\n'.join(lines)
            failure_summary.append(summary)

        categorization_chain = categorization_prompt | self.pattern_analyzer

        try:
            result = categorization_chain.invoke({
                "failure_summary": "\n\n---\n\n".join(failure_summary)
            })

            # Parse JSON response
            categories_data = json.loads(result.content if hasattr(result, 'content') else str(result))

            # Map failures to categories
            categorized = {}
            for category, test_files in categories_data.get("categories", {}).items():
                categorized[category] = []
                for failure in failures:
                    if any(test_file in failure.test_file for test_file in test_files):
                        categorized[category].append(failure)

            print(f"[GRAMMAR] Categorized failures into {len(categorized)} categories")
            return categorized

        except Exception as e:
            print(f"[GRAMMAR] Error in categorization: {e}")
            # Fallback: simple categorization by file patterns
            return self._simple_categorization(failures)

    def _simple_categorization(self, failures: List[ParserFailure]) -> Dict[str, List[ParserFailure]]:
        """Fallback simple categorization based on file patterns"""
        categories = {
            "PARSER_GRAMMAR": [],
            "CPP2_SYNTAX": [],
            "REGRESSION_SPECIFIC": []
        }

        for failure in failures:
            if "parse-error" in failure.test_file or "statement" in failure.test_file:
                categories["PARSER_GRAMMAR"].append(failure)
            elif "pure2-" in failure.test_file:
                categories["CPP2_SYNTAX"].append(failure)
            else:
                categories["REGRESSION_SPECIFIC"].append(failure)

        return categories

    def analyze_tokenizer_issues(self, failures: List[ParserFailure]) -> List[GrammarRecommendation]:
        """Analyze tokenizer-specific issues"""
        if not failures:
            return []

        print(f"[GRAMMAR] Analyzing {len(failures)} tokenizer issues")

        tokenizer_analysis_prompt = PromptTemplate.from_template("""
        Analyze these tokenizer-related failures and recommend specific improvements:

        Current tokenizer supports:
        - Keywords: namespace, struct, enum, class, template, requires, inspect, if, else, for, while, return, main, type, in, inout, move, forward, copy, out, unsafe
        - Operators: ::, :=, ->, =>
        - Punctuation: (){}[]<>,;
        - Literals: strings, numbers
        - Comments: // and /* */

        Failing tests:
        {tokenizer_failures}

        Provide specific recommendations in JSON format:
        {{
            "missing_keywords": ["keyword1", "keyword2"],
            "missing_operators": ["op1", "op2"],
            "tokenization_rules": ["rule improvement 1", "rule improvement 2"],
            "priority_fixes": [
                {{
                    "description": "Fix description",
                    "component": "tokenizer",
                    "change": "Specific change needed",
                    "affected_tests": ["test1.cpp2"]
                }}
            ]
        }}
        """)

        # Prepare tokenizer failure data
        tokenizer_data = []
        for failure in failures[:20]:  # Limit for analysis
            data = f"File: {failure.test_file}\n"
            if failure.source_code:
                # Extract potential tokenizer issues
                lines = failure.source_code.split('\n')
                data += "Code:\n" + '\n'.join(lines[:15])
            tokenizer_data.append(data)

        analysis_chain = tokenizer_analysis_prompt | self.grammar_expert

        try:
            result = analysis_chain.invoke({
                "tokenizer_failures": "\n\n---\n\n".join(tokenizer_data)
            })

            analysis = json.loads(result.content if hasattr(result, 'content') else str(result))

            recommendations = []
            for fix in analysis.get("priority_fixes", []):
                rec = GrammarRecommendation(
                    priority="high",
                    component="tokenizer",
                    description=fix.get("description", ""),
                    specific_change=fix.get("change", ""),
                    affected_tests=fix.get("affected_tests", []),
                    implementation_notes=f"Keywords to add: {analysis.get('missing_keywords', [])}\nOperators to add: {analysis.get('missing_operators', [])}"
                )
                recommendations.append(rec)

            return recommendations

        except Exception as e:
            print(f"[GRAMMAR] Error analyzing tokenizer: {e}")
            return []

    def analyze_parser_grammar(self, failures: List[ParserFailure]) -> List[GrammarRecommendation]:
        """Analyze parser grammar issues"""
        if not failures:
            return []

        print(f"[GRAMMAR] Analyzing {len(failures)} parser grammar issues")

        parser_analysis_prompt = PromptTemplate.from_template("""
        Analyze these parser grammar failures for C++2/CPPFort syntax:

        Current parser handles:
        - Function declarations: name: (params) -> return_type = body
        - Variable declarations: name: type = value
        - Struct declarations: name: struct = {{ fields }}
        - Basic control flow: if, for, while
        - Basic expressions and statements

        Failing tests:
        {parser_failures}

        Identify grammar rules that need to be added or fixed. Return JSON:
        {{
            "missing_constructs": ["construct1", "construct2"],
            "grammar_rule_fixes": [
                {{
                    "rule_name": "rule that needs fixing",
                    "current_issue": "what's wrong",
                    "proposed_fix": "how to fix it",
                    "syntax_example": "example of correct syntax"
                }}
            ],
            "priority_recommendations": [
                {{
                    "description": "Parser improvement",
                    "component": "parser",
                    "change": "Specific grammar change",
                    "affected_tests": ["test1.cpp2"],
                    "implementation": "Implementation notes"
                }}
            ]
        }}
        """)

        # Prepare parser failure data
        parser_data = []
        for failure in failures[:25]:  # Limit for analysis
            data = f"File: {failure.test_file}\nStatus: {failure.status}\n"
            if failure.source_code:
                lines = failure.source_code.split('\n')
                data += "Code:\n" + '\n'.join(lines[:20])
            parser_data.append(data)

        analysis_chain = parser_analysis_prompt | self.grammar_expert

        try:
            result = analysis_chain.invoke({
                "parser_failures": "\n\n---\n\n".join(parser_data)
            })

            analysis = json.loads(result.content if hasattr(result, 'content') else str(result))

            recommendations = []
            for rec_data in analysis.get("priority_recommendations", []):
                rec = GrammarRecommendation(
                    priority="high",
                    component="parser",
                    description=rec_data.get("description", ""),
                    specific_change=rec_data.get("change", ""),
                    affected_tests=rec_data.get("affected_tests", []),
                    implementation_notes=rec_data.get("implementation", "")
                )
                recommendations.append(rec)

            return recommendations

        except Exception as e:
            print(f"[GRAMMAR] Error analyzing parser: {e}")
            return []

    def create_improvement_plan(self, all_recommendations: List[GrammarRecommendation]) -> Dict[str, Any]:
        """Create a comprehensive improvement plan"""
        print("[GRAMMAR] Creating comprehensive improvement plan")

        planning_prompt = PromptTemplate.from_template("""
        Create a comprehensive grammar improvement plan based on these recommendations:

        {recommendations_summary}

        Consider:
        1. Implementation order and dependencies
        2. Risk assessment for each change
        3. Testing strategy
        4. Backward compatibility
        5. Performance implications

        Return a JSON plan with:
        {{
            "phases": [
                {{
                    "phase": 1,
                    "title": "Phase title",
                    "description": "What this phase accomplishes",
                    "changes": ["change1", "change2"],
                    "estimated_effort": "low/medium/high",
                    "risk_level": "low/medium/high",
                    "success_criteria": ["criteria1", "criteria2"]
                }}
            ],
            "immediate_actions": ["action1", "action2"],
            "testing_strategy": "How to validate improvements",
            "rollback_plan": "How to handle issues"
        }}
        """)

        # Summarize recommendations
        rec_summary = []
        for rec in all_recommendations:
            summary = f"Component: {rec.component}\n"
            summary += f"Priority: {rec.priority}\n"
            summary += f"Description: {rec.description}\n"
            summary += f"Change: {rec.specific_change}\n"
            summary += f"Tests affected: {len(rec.affected_tests)}"
            rec_summary.append(summary)

        planning_chain = planning_prompt | self.grammar_expert

        try:
            result = planning_chain.invoke({
                "recommendations_summary": "\n\n---\n\n".join(rec_summary)
            })

            plan = json.loads(result.content if hasattr(result, 'content') else str(result))
            return plan

        except Exception as e:
            print(f"[GRAMMAR] Error creating plan: {e}")
            return {
                "phases": [],
                "immediate_actions": ["Manual review required"],
                "testing_strategy": "Run regression tests after each change",
                "rollback_plan": "Revert to previous version"
            }

    def orchestrate_grammar_analysis(self) -> Dict[str, Any]:
        """Main orchestration method using LCEL"""
        print("[GRAMMAR] Starting grammar analysis orchestration")

        # Create the LCEL analysis chain
        analysis_chain = RunnableParallel({
            "failures": RunnableLambda(lambda _: self.load_regression_failures()),
            "categorization": RunnableLambda(lambda x: self.categorize_failure_patterns(x["failures"])),
        }) | RunnableParallel({
            "tokenizer_recs": RunnableLambda(lambda x: self.analyze_tokenizer_issues(
                x["categorization"].get("TOKENIZER_ISSUES", [])
            )),
            "parser_recs": RunnableLambda(lambda x: self.analyze_parser_grammar(
                x["categorization"].get("PARSER_GRAMMAR", []) +
                x["categorization"].get("CPP2_SYNTAX", [])
            )),
            "categorization": RunnablePassthrough()["categorization"]
        }) | RunnableLambda(lambda x: {
            "all_recommendations": x["tokenizer_recs"] + x["parser_recs"],
            "categorization": x["categorization"],
            "tokenizer_recs": x["tokenizer_recs"],
            "parser_recs": x["parser_recs"]
        }) | RunnableParallel({
            "analysis_results": RunnablePassthrough(),
            "improvement_plan": RunnableLambda(lambda x: self.create_improvement_plan(x["all_recommendations"]))
        })

        try:
            result = analysis_chain.invoke({})
            print("[GRAMMAR] Grammar analysis orchestration completed")
            return result
        except Exception as e:
            print(f"[GRAMMAR] Orchestration failed: {e}")
            return {
                "error": str(e),
                "status": "failed"
            }


async def main():
    """Main execution function"""
    print("🔍 LCEL Grammar Analyzer for CPPFort")
    print("=" * 50)

    analyzer = GrammarAnalysisEngine()

    # Execute the grammar analysis
    result = analyzer.orchestrate_grammar_analysis()

    # Print summary
    print("\n📊 GRAMMAR ANALYSIS RESULTS:")

    if "error" in result:
        print(f"❌ Analysis failed: {result['error']}")
        return

    analysis = result.get("analysis_results", {})
    plan = result.get("improvement_plan", {})

    print(f"\n🔧 Recommendations Generated:")
    print(f"  - Tokenizer fixes: {len(analysis.get('tokenizer_recs', []))}")
    print(f"  - Parser fixes: {len(analysis.get('parser_recs', []))}")
    print(f"  - Total recommendations: {len(analysis.get('all_recommendations', []))}")

    print(f"\n📋 Implementation Plan:")
    phases = plan.get("phases", [])
    print(f"  - Phases planned: {len(phases)}")

    for i, phase in enumerate(phases[:3], 1):  # Show first 3 phases
        print(f"  - Phase {i}: {phase.get('title', 'Unnamed phase')}")

    # Save detailed results
    os.makedirs("build", exist_ok=True)

    with open("build/lcel_grammar_analysis.json", "w") as f:
        json.dump(result, f, indent=2, default=str)

    print("\n✅ LCEL Grammar Analysis completed")
    print("📄 Detailed results saved to build/lcel_grammar_analysis.json")

    # Return actionable summary
    return {
        "recommendations_count": len(analysis.get('all_recommendations', [])),
        "phases_planned": len(phases),
        "immediate_actions": plan.get("immediate_actions", []),
        "status": "completed"
    }


if __name__ == "__main__":
    asyncio.run(main())