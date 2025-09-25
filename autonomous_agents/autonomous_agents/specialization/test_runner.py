"""Test runner orchestrating specialization analysis using existing C++ regional processing.

Copyright (C) 2025 CppFort Trustless Compiler Project

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU Affero General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU Affero General Public License for more details.

You should have received a copy of the GNU Affero General Public License
along with this program.  If not, see <https://www.gnu.org/licenses/>.
"""

import json
import argparse
import sys
from pathlib import Path
from typing import Dict, Any, Optional
from .pattern_analyzer import PatternAnalyzer
from .specialization_detector import SpecializationDetector
from .regional_isolation_bridge import RegionalIsolationBridge
from .json_state_coordinator import JSONStateCoordinator
from .agent_lifecycle_hooks import AgentLifecycleHooks
from .hooks_flow_control import AgentHookManager


class SpecializationTestRunner:
    """Orchestrates specialization analysis using existing process_regions_individually()."""

    def __init__(self, output_dir: str = ".target/reports"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Initialize components
        self.pattern_analyzer = PatternAnalyzer()
        self.specialization_detector = SpecializationDetector()
        self.regional_bridge = RegionalIsolationBridge()

        # Initialize hook-based coordination
        self.hook_manager = AgentHookManager()
        self.lifecycle_hooks = AgentLifecycleHooks(self.hook_manager)
        self.state_coordinator = JSONStateCoordinator(self.lifecycle_hooks)

    def run_specialization_analysis(self, regression_tests_dir: str,
                                  iterations: int = 5) -> Dict[str, Any]:
        """Run complete specialization analysis using existing C++ regional processing."""

        # Step 1: Agent Task Submit Hook
        task_submit_result = self.lifecycle_hooks.agent_task_submit(
            agent_type="test_runner",
            task_prompt=f"Orchestrate specialization analysis on {regression_tests_dir}",
            context_data={
                "regression_tests_dir": regression_tests_dir,
                "iterations": iterations,
                "use_regional_processing": True
            }
        )

        if task_submit_result.exit_code != 0:
            return {"error": f"Task submission failed: {task_submit_result.message}"}

        # Step 2: Pre-Agent Delegation Hook
        task_id = task_submit_result.data.get("task_id")
        delegation_result = self.lifecycle_hooks.pre_agent_delegation(
            agent_type="test_runner",
            task_id=task_id,
            delegation_context={"regional_processing": True}
        )

        if delegation_result.exit_code != 0:
            return {"error": f"Delegation blocked: {delegation_result.message}"}

        # Step 3: Orchestrate multi-agent analysis using state coordinator
        coordination_result = self.state_coordinator.initiate_agent_chain({
            "regression_tests_dir": regression_tests_dir,
            "iterations": iterations,
            "analysis_type": "specialization_with_regional_processing"
        })

        if coordination_result[0] != 0:  # exit_code
            return {"error": f"Agent coordination failed: {coordination_result[1]}"}

        # Step 4: Use existing C++ process_regions_individually()
        regional_processing_result = self._orchestrate_regional_processing(
            regression_tests_dir, iterations
        )

        # Step 5: Agent Completion Hook
        completion_result = self.lifecycle_hooks.agent_completion(
            agent_type="test_runner",
            context_id=task_id,
            completion_result=regional_processing_result,
            enable_feedback=True
        )

        # Generate final report
        report_data = self._generate_specialization_report(
            regional_processing_result, coordination_result[1]
        )

        return report_data

    def _orchestrate_regional_processing(self, regression_tests_dir: str,
                                       iterations: int) -> Dict[str, Any]:
        """Orchestrate analysis using existing C++ process_regions_individually()."""

        results = {
            "regional_processing_results": [],
            "pattern_analysis_results": {},
            "specialization_evolution": {},
            "mature_pattern_integration": {}
        }

        # Step 1: Pattern analysis with regional decomposition
        pattern_analysis = self.pattern_analyzer.analyze_tests(regression_tests_dir)
        results["pattern_analysis_results"] = pattern_analysis

        # Step 2: Use existing C++ regional processing for each iteration
        for iteration in range(iterations):

            # Create regions data for C++ processing
            regions_data = self._prepare_regions_data_for_cpp(pattern_analysis)

            # Use existing process_regions_individually() via bridge
            processing_result = self.regional_bridge.process_regions_safely(regions_data)

            iteration_result = {
                "iteration": iteration + 1,
                "processing_success": processing_result.exit_code == 0,
                "processing_message": processing_result.message,
                "processing_data": processing_result.data if processing_result.exit_code == 0 else None
            }

            results["regional_processing_results"].append(iteration_result)

            # Step 3: Track specialization evolution each iteration
            if processing_result.exit_code == 0:
                evolution_result = self.specialization_detector.track_specialization_evolution(
                    agent_type=f"regional_processor_iter_{iteration + 1}",
                    pattern_analysis_results=pattern_analysis
                )
                results["specialization_evolution"][f"iteration_{iteration + 1}"] = evolution_result

        # Step 4: Mature pattern integration summary
        results["mature_pattern_integration"] = self.specialization_detector.get_mature_pattern_integration_summary()

        return results

    def _prepare_regions_data_for_cpp(self, pattern_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare regions data for existing C++ process_regions_individually()."""

        file_patterns = pattern_analysis.get("file_patterns", {})
        regions_data = {
            "regions": [],
            "total_files": pattern_analysis.get("total_files", 0),
            "regional_analysis_summary": pattern_analysis.get("regional_analysis_summary", {})
        }

        for filename, file_data in file_patterns.items():
            if 'error' in file_data:
                continue

            regional_info = file_data.get('regional_isolation', {})

            region_entry = {
                "filename": filename,
                "regions_created": regional_info.get('regions_created', 0),
                "total_complexity": regional_info.get('total_complexity', 0),
                "max_region_complexity": regional_info.get('max_region_complexity', 0),
                "protected_patterns": regional_info.get('protected_patterns', []),
                "assumption_fraying": regional_info.get('assumption_fraying', False),
                "validation_errors": regional_info.get('validation_errors', [])
            }

            regions_data["regions"].append(region_entry)

        return regions_data

    def _generate_specialization_report(self, regional_results: Dict[str, Any],
                                      coordination_results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate final specialization report."""

        report = {
            "timestamp": self.hook_manager._get_session_id(),
            "analysis_summary": {
                "total_iterations": len(regional_results.get("regional_processing_results", [])),
                "successful_iterations": len([r for r in regional_results.get("regional_processing_results", [])
                                            if r["processing_success"]]),
                "regional_processing_enabled": True,
                "mature_pattern_integration": True
            },
            "pattern_analysis": regional_results.get("pattern_analysis_results", {}),
            "regional_processing": regional_results.get("regional_processing_results", []),
            "specialization_evolution": regional_results.get("specialization_evolution", {}),
            "mature_patterns": regional_results.get("mature_pattern_integration", {}),
            "coordination_details": coordination_results,
            "agent_recommendations": self._extract_recommendations(regional_results)
        }

        # Save report to .target/reports/
        report_file = self.output_dir / "specialization_report.json"
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)

        print(f"Specialization report saved to: {report_file}")
        return report

    def _extract_recommendations(self, regional_results: Dict[str, Any]) -> list:
        """Extract agent deployment recommendations."""

        recommendations = []

        # Extract from specialization evolution
        for iteration, evolution_data in regional_results.get("specialization_evolution", {}).items():
            agent_recommendations = evolution_data.get("recommendations", [])
            for rec in agent_recommendations:
                recommendations.append(f"[{iteration}] {rec}")

        # Add mature pattern recommendations
        mature_data = regional_results.get("mature_pattern_integration", {})
        integration_effectiveness = mature_data.get("integration_effectiveness", {})

        coverage = integration_effectiveness.get("mature_pattern_coverage", 0.0)
        if coverage < 0.5:
            recommendations.append("Increase mature pattern coverage - currently below 50%")

        avg_patterns = integration_effectiveness.get("average_patterns_per_detection", 0.0)
        if avg_patterns > 2.0:
            recommendations.append("High pattern complexity detected - consider specialized agents")

        return recommendations

    def generate_report(self) -> Dict[str, Any]:
        """Generate summary report of current state."""

        return {
            "hook_manager_summary": self.hook_manager.get_hook_logs_summary(),
            "coordination_summary": self.state_coordinator.get_coordination_summary(),
            "specialization_detector_summary": self.specialization_detector.get_specialization_summary(),
            "regional_bridge_status": self.regional_bridge.get_bridge_status()
        }


def main():
    """CLI entry point for ninja build integration."""

    parser = argparse.ArgumentParser(description="Run autonomous agent specialization analysis")
    parser.add_argument("--regression-tests", required=True,
                       help="Path to regression tests directory")
    parser.add_argument("--output", required=True,
                       help="Output file path for specialization report")
    parser.add_argument("--iterations", type=int, default=5,
                       help="Number of specialization iterations")

    args = parser.parse_args()

    # Extract output directory from output file path
    output_file = Path(args.output)
    output_dir = output_file.parent

    runner = SpecializationTestRunner(output_dir=str(output_dir))

    try:
        result = runner.run_specialization_analysis(
            args.regression_tests,
            args.iterations
        )

        # Save to specified output file
        with open(args.output, 'w') as f:
            json.dump(result, f, indent=2)

        print(f"Analysis complete. Report saved to: {args.output}")

        if "error" in result:
            print(f"Error: {result['error']}", file=sys.stderr)
            sys.exit(1)

    except Exception as e:
        print(f"Fatal error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()