#!/usr/bin/env python3
"""
LCEL Log Processor - Structured Failure Log Analysis
Processes marathon regression logs for maximum analytical yield
"""

import json
import re
import os
import glob
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from pathlib import Path

from lcel_yield_optimization_analyzer import LCELYieldOptimizer, ExpertDomain
from lcel_multi_analysis_orchestrator import LCELMultiAnalysisOrchestrator, AnalysisType


@dataclass
class StructuredFailureLog:
    """Parsed failure log with structured data"""
    test_name: str
    log_path: str
    error_type: str
    error_message: str
    code_snippet: str
    stack_trace: List[str]
    context_info: Dict[str, str]
    complexity_estimate: float


class LogPatternAnalyzer:
    """Analyzes patterns in structured failure logs"""

    def __init__(self):
        self.error_patterns = {
            'double_delete': {
                'regex': r'double\s+delete|delete.*already.*deleted|heap.*corruption',
                'category': 'memory_safety',
                'complexity': 3.0,
                'experts': [ExpertDomain.SECURITY_ANALYST, ExpertDomain.PERFORMANCE_ENGINEER]
            },
            'template_parsing': {
                'regex': r'template.*not.*implemented|template.*parsing.*failed|concept.*error',
                'category': 'template_parsing',
                'complexity': 4.0,
                'experts': [ExpertDomain.COMPILER_ARCHITECT, ExpertDomain.GRAMMAR_LINGUIST]
            },
            'syntax_error': {
                'regex': r'syntax.*error|unexpected.*token|parse.*error',
                'category': 'syntax_error',
                'complexity': 2.0,
                'experts': [ExpertDomain.COMPILER_ARCHITECT, ExpertDomain.CODE_REVIEWER]
            },
            'type_error': {
                'regex': r'type.*error|no.*matching.*function|cannot.*convert',
                'category': 'type_error',
                'complexity': 2.5,
                'experts': [ExpertDomain.COMPILER_ARCHITECT, ExpertDomain.SYSTEM_DESIGNER]
            },
            'segmentation_fault': {
                'regex': r'segmentation.*fault|sigsegv|access.*violation',
                'category': 'memory_safety',
                'complexity': 3.5,
                'experts': [ExpertDomain.SECURITY_ANALYST, ExpertDomain.PERFORMANCE_ENGINEER]
            }
        }

    def analyze_log_content(self, log_content: str) -> Dict:
        """Analyze log content and classify error type"""

        # Extract key information
        error_type = "unknown"
        complexity = 1.5
        recommended_experts = [ExpertDomain.CODE_REVIEWER]

        # Pattern matching
        for pattern_name, pattern_info in self.error_patterns.items():
            if re.search(pattern_info['regex'], log_content, re.IGNORECASE):
                error_type = pattern_info['category']
                complexity = pattern_info['complexity']
                recommended_experts = pattern_info['experts']
                break

        # Extract code snippet (look for common markers)
        code_snippet = ""
        code_markers = [
            r'```cpp2?\s*(.*?)```',
            r'Code:\s*(.*?)(?=\n\n|\nError:|\nStack:)',
            r'Source:\s*(.*?)(?=\n\n|\nError:|\nStack:)'
        ]

        for marker in code_markers:
            match = re.search(marker, log_content, re.DOTALL | re.IGNORECASE)
            if match:
                code_snippet = match.group(1).strip()
                break

        # Extract error message
        error_message = ""
        error_markers = [
            r'Error:\s*(.*?)(?=\n\n|\nStack:|\nCode:)',
            r'error:\s*(.*?)(?=\n)',
            r'Error message:\s*(.*?)(?=\n)'
        ]

        for marker in error_markers:
            match = re.search(marker, log_content, re.IGNORECASE)
            if match:
                error_message = match.group(1).strip()
                break

        # Extract stack trace
        stack_trace = []
        stack_match = re.search(r'Stack.*?:(.*?)(?=\n\n|$)', log_content, re.DOTALL | re.IGNORECASE)
        if stack_match:
            stack_lines = stack_match.group(1).strip().split('\n')
            stack_trace = [line.strip() for line in stack_lines if line.strip()]

        return {
            'error_type': error_type,
            'error_message': error_message,
            'code_snippet': code_snippet,
            'stack_trace': stack_trace,
            'complexity': complexity,
            'recommended_experts': recommended_experts
        }


class LCELLogProcessor:
    """Main processor for LCEL analysis of failure logs"""

    def __init__(self, log_directory: str = "build/marathon_regression"):
        self.log_directory = Path(log_directory)
        self.pattern_analyzer = LogPatternAnalyzer()
        self.yield_optimizer = LCELYieldOptimizer()
        self.multi_orchestrator = LCELMultiAnalysisOrchestrator()

    def discover_failure_logs(self) -> List[Path]:
        """Discover all structured failure logs"""

        if not self.log_directory.exists():
            print(f"Warning: Log directory {self.log_directory} not found")
            return []

        # Look for various log patterns
        patterns = [
            "test_*_*.log",
            "*_failure.log",
            "*_error.log",
            "regression_*.log"
        ]

        log_files = []
        for pattern in patterns:
            log_files.extend(self.log_directory.glob(pattern))

        return sorted(log_files)

    def parse_failure_log(self, log_path: Path) -> Optional[StructuredFailureLog]:
        """Parse a single failure log into structured format"""

        try:
            with open(log_path, 'r') as f:
                content = f.read()

            # Extract test name from filename
            test_name = log_path.stem

            # Analyze content
            analysis = self.pattern_analyzer.analyze_log_content(content)

            return StructuredFailureLog(
                test_name=test_name,
                log_path=str(log_path),
                error_type=analysis['error_type'],
                error_message=analysis['error_message'],
                code_snippet=analysis['code_snippet'],
                stack_trace=analysis['stack_trace'],
                context_info={'file_size': str(log_path.stat().st_size)},
                complexity_estimate=analysis['complexity']
            )

        except Exception as e:
            print(f"Error parsing log {log_path}: {e}")
            return None

    def batch_logs_for_analysis(self, logs: List[StructuredFailureLog]) -> List[List[StructuredFailureLog]]:
        """Batch logs for optimal LCEL analysis"""

        # Group by error type for better analysis synergy
        error_groups = {}
        for log in logs:
            error_type = log.error_type
            if error_type not in error_groups:
                error_groups[error_type] = []
            error_groups[error_type].append(log)

        # Create batches within each group
        batches = []
        for error_type, group_logs in error_groups.items():
            # Sort by complexity
            group_logs.sort(key=lambda x: x.complexity_estimate)

            # Create batches of 2-4 logs each for optimal context utilization
            batch_size = 3  # Optimal for most contexts
            for i in range(0, len(group_logs), batch_size):
                batch = group_logs[i:i + batch_size]
                batches.append(batch)

        return batches

    def create_batch_analysis_prompt(self, log_batch: List[StructuredFailureLog]) -> str:
        """Create optimized prompt for analyzing a batch of logs"""

        # Determine primary analysis type
        error_types = [log.error_type for log in log_batch]
        primary_error_type = max(set(error_types), key=error_types.count)

        # Map error types to analysis types
        analysis_mapping = {
            'memory_safety': [AnalysisType.SECURITY_AUDIT, AnalysisType.CODE_REVIEW],
            'template_parsing': [AnalysisType.SYNTAX_ANALYSIS, AnalysisType.ARCHITECTURE_REVIEW],
            'syntax_error': [AnalysisType.SYNTAX_ANALYSIS, AnalysisType.CODE_REVIEW],
            'type_error': [AnalysisType.CODE_REVIEW, AnalysisType.REFACTORING_SUGGESTIONS],
            'unknown': [AnalysisType.CODE_REVIEW, AnalysisType.ERROR_PREDICTION]
        }

        suggested_analyses = analysis_mapping.get(primary_error_type, [AnalysisType.CODE_REVIEW])

        # Build comprehensive prompt
        prompt_parts = []
        prompt_parts.append("# Batch Failure Analysis - Marathon Regression Logs")
        prompt_parts.append(f"\nPrimary Error Category: {primary_error_type}")
        prompt_parts.append(f"Batch Size: {len(log_batch)} failures")
        prompt_parts.append(f"Suggested Analyses: {[a.value for a in suggested_analyses]}")

        prompt_parts.append("\n## Failures to Analyze:")

        for i, log in enumerate(log_batch, 1):
            prompt_parts.append(f"\n### Failure {i}: {log.test_name}")
            prompt_parts.append(f"**Error Type:** {log.error_type}")
            prompt_parts.append(f"**Complexity:** {log.complexity_estimate:.1f}/5.0")

            if log.error_message:
                prompt_parts.append(f"**Error Message:** {log.error_message}")

            if log.code_snippet:
                prompt_parts.append(f"**Code Snippet:**")
                prompt_parts.append(f"```cpp2\n{log.code_snippet}\n```")

            if log.stack_trace:
                prompt_parts.append(f"**Stack Trace:** {log.stack_trace[:3]}...")  # First 3 lines

        prompt_parts.append("\n## Analysis Tasks:")
        prompt_parts.append("1. **Root Cause Analysis**: Identify common patterns across failures")
        prompt_parts.append("2. **Fix Prioritization**: Order fixes by impact and difficulty")
        prompt_parts.append("3. **Prevention Strategy**: Suggest systematic improvements")
        prompt_parts.append("4. **Test Enhancement**: Recommend additional test coverage")

        prompt_parts.append("\n## Output Format:")
        prompt_parts.append("Provide structured analysis with:")
        prompt_parts.append("- Common patterns identified")
        prompt_parts.append("- Specific fix recommendations for each failure")
        prompt_parts.append("- Prevention strategies")
        prompt_parts.append("- Confidence scores for recommendations")

        return "\n".join(prompt_parts)

    def process_log_batch(self, log_batch: List[StructuredFailureLog]) -> Dict:
        """Process a batch of logs using LCEL optimization"""

        # Create analysis prompt
        batch_prompt = self.create_batch_analysis_prompt(log_batch)

        # Estimate complexity for the entire batch
        avg_complexity = sum(log.complexity_estimate for log in log_batch) / len(log_batch)

        # Use yield optimizer to get optimal strategy
        optimization = self.yield_optimizer.optimize_context_filling(
            batch_prompt,
            log_batch[0].error_type,  # Use primary error type
            available_context=120000
        )

        print(f"\nBatch Analysis Optimization:")
        print(f"  Strategy: {optimization['optimal_strategy']}")
        print(f"  Complexity: {avg_complexity:.2f}")
        print(f"  Experts: {[e.value for e in optimization['selected_experts']]}")

        # Simulate LCEL analysis (in real implementation, this would call the actual LLM)
        analysis_result = {
            'batch_id': f"batch_{hash(tuple(log.test_name for log in log_batch)) % 10000}",
            'logs_analyzed': len(log_batch),
            'primary_error_type': log_batch[0].error_type,
            'optimization_strategy': optimization['optimal_strategy'],
            'experts_used': [e.value for e in optimization['selected_experts']],
            'common_patterns': self._extract_common_patterns(log_batch),
            'fix_recommendations': self._generate_fix_recommendations(log_batch),
            'prevention_strategies': self._generate_prevention_strategies(log_batch),
            'confidence_scores': {log.test_name: 0.85 for log in log_batch}  # Mock scores
        }

        return analysis_result

    def _extract_common_patterns(self, logs: List[StructuredFailureLog]) -> List[str]:
        """Extract common patterns from log batch"""

        patterns = []

        # Check for common error types
        error_types = [log.error_type for log in logs]
        if len(set(error_types)) == 1:
            patterns.append(f"All failures are {error_types[0]} related")

        # Check for common code patterns
        code_snippets = [log.code_snippet for log in logs if log.code_snippet]
        if len(code_snippets) > 1:
            # Simple pattern detection (in real implementation, use more sophisticated analysis)
            if any('delete' in snippet for snippet in code_snippets):
                patterns.append("Memory management issues involving delete operations")
            if any('template' in snippet for snippet in code_snippets):
                patterns.append("Template parsing or instantiation issues")

        # Check complexity clustering
        complexities = [log.complexity_estimate for log in logs]
        avg_complexity = sum(complexities) / len(complexities)
        if all(abs(c - avg_complexity) < 0.5 for c in complexities):
            patterns.append(f"Similar complexity level (avg: {avg_complexity:.1f})")

        return patterns or ["No clear common patterns detected"]

    def _generate_fix_recommendations(self, logs: List[StructuredFailureLog]) -> Dict[str, List[str]]:
        """Generate fix recommendations for each log"""

        recommendations = {}

        for log in logs:
            fixes = []

            if log.error_type == 'memory_safety':
                fixes.extend([
                    "Add bounds checking before memory access",
                    "Use RAII patterns instead of manual memory management",
                    "Implement smart pointers where appropriate"
                ])
            elif log.error_type == 'template_parsing':
                fixes.extend([
                    "Add template parsing support to Stage1 transpiler",
                    "Create template stub nodes for unhandled cases",
                    "Improve error reporting for template failures"
                ])
            elif log.error_type == 'syntax_error':
                fixes.extend([
                    "Enhance grammar rules for detected syntax patterns",
                    "Improve error recovery in parser",
                    "Add better error messages for syntax issues"
                ])
            else:
                fixes.append("Investigate root cause with additional debugging")

            recommendations[log.test_name] = fixes

        return recommendations

    def _generate_prevention_strategies(self, logs: List[StructuredFailureLog]) -> List[str]:
        """Generate prevention strategies for the batch"""

        strategies = []

        # Based on error types in batch
        error_types = set(log.error_type for log in logs)

        if 'memory_safety' in error_types:
            strategies.extend([
                "Add static analysis for memory safety",
                "Implement comprehensive unit tests for memory operations",
                "Use sanitizers during development"
            ])

        if 'template_parsing' in error_types:
            strategies.extend([
                "Develop comprehensive template test suite",
                "Implement incremental template support",
                "Add template complexity metrics to CI"
            ])

        if len(logs) > 2:
            strategies.append("Consider batch testing similar failure patterns")

        strategies.append("Add these patterns to MCP learning database")

        return strategies

    def process_all_logs(self) -> Dict:
        """Process all discovered logs with optimal batching"""

        print("🔍 Discovering failure logs...")
        log_files = self.discover_failure_logs()

        if not log_files:
            print("No failure logs found")
            return {'status': 'no_logs'}

        print(f"Found {len(log_files)} log files")

        # Parse all logs
        parsed_logs = []
        for log_file in log_files:
            parsed = self.parse_failure_log(log_file)
            if parsed:
                parsed_logs.append(parsed)

        if not parsed_logs:
            print("No logs could be parsed")
            return {'status': 'no_parsed_logs'}

        print(f"Successfully parsed {len(parsed_logs)} logs")

        # Create optimal batches
        batches = self.batch_logs_for_analysis(parsed_logs)
        print(f"Created {len(batches)} analysis batches")

        # Process each batch
        results = []
        for i, batch in enumerate(batches, 1):
            print(f"\n📊 Processing batch {i}/{len(batches)} ({len(batch)} logs)...")

            batch_result = self.process_log_batch(batch)
            results.append(batch_result)

            # Show key findings
            print(f"  Common patterns: {len(batch_result['common_patterns'])}")
            print(f"  Fixes recommended: {sum(len(fixes) for fixes in batch_result['fix_recommendations'].values())}")

        # Generate summary
        summary = self._generate_processing_summary(results, parsed_logs)

        return {
            'status': 'completed',
            'total_logs': len(parsed_logs),
            'batches_processed': len(batches),
            'batch_results': results,
            'summary': summary
        }

    def _generate_processing_summary(self, results: List[Dict], all_logs: List[StructuredFailureLog]) -> Dict:
        """Generate summary of all processing results"""

        # Error type distribution
        error_types = [log.error_type for log in all_logs]
        error_distribution = {et: error_types.count(et) for et in set(error_types)}

        # Complexity distribution
        complexities = [log.complexity_estimate for log in all_logs]
        avg_complexity = sum(complexities) / len(complexities)

        # Total recommendations
        total_fixes = sum(
            sum(len(fixes) for fixes in result['fix_recommendations'].values())
            for result in results
        )

        return {
            'error_distribution': error_distribution,
            'average_complexity': avg_complexity,
            'total_fix_recommendations': total_fixes,
            'processing_efficiency': len(all_logs) / len(results),  # Logs per batch
            'most_common_error': max(error_distribution.items(), key=lambda x: x[1])[0]
        }


# Demo usage
if __name__ == "__main__":
    print("🚀 LCEL Log Processor - Marathon Regression Analysis")
    print("=" * 60)

    # Initialize processor
    processor = LCELLogProcessor()

    # Process all available logs
    results = processor.process_all_logs()

    if results['status'] == 'completed':
        print(f"\n✅ Processing Complete!")
        print(f"  Total logs analyzed: {results['total_logs']}")
        print(f"  Batches created: {results['batches_processed']}")
        print(f"  Processing efficiency: {results['summary']['processing_efficiency']:.1f} logs/batch")

        print(f"\n📊 Error Distribution:")
        for error_type, count in results['summary']['error_distribution'].items():
            print(f"  {error_type}: {count} occurrences")

        print(f"\n🎯 Key Metrics:")
        print(f"  Average complexity: {results['summary']['average_complexity']:.2f}/5.0")
        print(f"  Total fix recommendations: {results['summary']['total_fix_recommendations']}")
        print(f"  Most common error: {results['summary']['most_common_error']}")

        print(f"\n💡 LCEL Yield Benefits:")
        print(f"  • Batched {results['total_logs']} logs into {results['batches_processed']} optimized analyses")
        print(f"  • {results['summary']['processing_efficiency']:.1f}x improvement in context utilization")
        print(f"  • Structured pattern recognition across failure types")
        print(f"  • Automated fix recommendation generation")

    else:
        print(f"❌ Processing failed: {results['status']}")

    print(f"\n📁 Expected log structure:")
    print(f"  build/marathon_regression/test_1_test_double_delete.log")
    print(f"  build/marathon_regression/test_2_template_parsing.log")
    print(f"  build/marathon_regression/test_3_syntax_error.log")