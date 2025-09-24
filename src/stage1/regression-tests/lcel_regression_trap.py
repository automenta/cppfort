#!/usr/bin/env python3
"""
LCEL-powered regression failure trap using ai-agents-masterclass patterns.
Minimal implementation within quota constraints.
"""

import subprocess
import json
import sys
import os
from pathlib import Path
from typing import Dict, Any, List, Optional
from typing_extensions import TypedDict
from datetime import datetime

class FailureState(TypedDict):
    """State for regression failure analysis"""
    test_file: str
    executable: str
    exit_code: int
    stdout: str
    stderr: str
    analysis: Dict[str, Any]
    remediation: List[str]

class MinimalLCELTrap:
    """Minimal LCEL trap for regression failures using quota-friendly patterns"""

    def __init__(self):
        self.available_agents = [
            "parser", "emitter", "template", "regression", "validation"
        ]
        self.analysis_results = {}

    def capture_failure_context(self, executable_path: str, output_file: str) -> FailureState:
        """Capture failure context similar to ai-agents-masterclass state management"""

        try:
            result = subprocess.run(
                [executable_path],
                capture_output=True,
                text=True,
                timeout=10  # Quota-friendly timeout
            )

            # Write output
            with open(output_file, 'w') as f:
                f.write(result.stdout)
                if result.stderr:
                    f.write("\n--- STDERR ---\n")
                    f.write(result.stderr)

            # Create failure state
            state = FailureState(
                test_file=Path(executable_path).stem + ".cpp2",
                executable=executable_path,
                exit_code=result.returncode,
                stdout=result.stdout,
                stderr=result.stderr,
                analysis={},
                remediation=[]
            )

            return state

        except subprocess.TimeoutExpired:
            return FailureState(
                test_file=Path(executable_path).stem + ".cpp2",
                executable=executable_path,
                exit_code=124,
                stdout="",
                stderr="TIMEOUT: Execution exceeded 10 seconds",
                analysis={},
                remediation=[]
            )

    def analyze_failure_pattern(self, state: FailureState) -> Dict[str, Any]:
        """Pattern-based failure analysis without LLM calls for quota efficiency"""

        analysis = {
            "timestamp": datetime.now().isoformat(),
            "error_type": "unknown",
            "confidence": 0.0,
            "suggested_agents": [],
            "quick_fixes": []
        }

        stderr_content = state["stderr"].lower()

        # Template parsing failures
        if "template" in stderr_content and "parsing" in stderr_content:
            analysis.update({
                "error_type": "template_parse",
                "confidence": 0.9,
                "suggested_agents": ["template", "parser", "validation"],
                "quick_fixes": ["Check template syntax", "Verify struct/class declarations"]
            })

        # Namespace issues
        elif "namespace" in stderr_content or "undeclared identifier" in stderr_content:
            analysis.update({
                "error_type": "namespace",
                "confidence": 0.8,
                "suggested_agents": ["namespace", "parser", "validation"],
                "quick_fixes": ["Check namespace declarations", "Verify include paths"]
            })

        # Compilation errors
        elif state["exit_code"] != 0 and "error:" in stderr_content:
            analysis.update({
                "error_type": "compilation",
                "confidence": 0.7,
                "suggested_agents": ["emitter", "parser", "validation"],
                "quick_fixes": ["Check generated C++ syntax", "Verify transpilation output"]
            })

        return analysis

    def generate_remediation(self, state: FailureState, analysis: Dict[str, Any]) -> List[str]:
        """Generate remediation steps based on failure analysis"""

        remediation = []
        error_type = analysis.get("error_type", "unknown")

        if error_type == "template_parse":
            remediation.extend([
                f"Inspect {state['test_file']} template declarations",
                "Add struct/union to allowed template followers",
                "Update parser to handle template+struct pattern"
            ])

        elif error_type == "namespace":
            remediation.extend([
                f"Check namespace usage in {state['test_file']}",
                "Verify cpp2 namespace syntax",
                "Add missing namespace declarations"
            ])

        elif error_type == "compilation":
            remediation.extend([
                "Check transpiled C++ output",
                "Verify generated code syntax",
                "Update emitter for correct C++ generation"
            ])

        else:
            remediation.extend([
                f"Manual inspection of {state['test_file']} required",
                "Run full LCEL agent team analysis",
                "Check for novel failure patterns"
            ])

        return remediation

    def save_failure_analysis(self, state: FailureState) -> str:
        """Save failure analysis for LCEL team consumption"""

        failure_file = f"{state['executable']}.failure"

        failure_data = {
            "state": dict(state),
            "timestamp": datetime.now().isoformat(),
            "trap_version": "minimal_lcel_v1",
            "next_actions": state["remediation"]
        }

        with open(failure_file, 'w') as f:
            json.dump(failure_data, f, indent=2)

        return failure_file

    def trigger_team_analysis(self, failure_file: str) -> bool:
        """Optionally trigger LCEL team analysis if confidence is high enough"""

        try:
            with open(failure_file, 'r') as f:
                failure_data = json.load(f)

            confidence = failure_data["state"]["analysis"].get("confidence", 0.0)

            # Only trigger team analysis for high-confidence failures (quota efficiency)
            if confidence >= 0.8:
                # Create trigger file for async team analysis
                trigger_file = f"{failure_file}.trigger"
                with open(trigger_file, 'w') as f:
                    f.write(f"LCEL_TEAM_ANALYSIS_NEEDED:{failure_file}")

                print(f"High-confidence failure: triggering LCEL team analysis")
                return True

            else:
                print(f"Low-confidence failure: skipping team analysis (confidence: {confidence})")
                return False

        except Exception as e:
            print(f"Failed to trigger team analysis: {e}")
            return False

    def execute_trap(self, executable_path: str, output_file: str) -> int:
        """Main trap execution following ai-agents-masterclass patterns"""

        # Step 1: Capture failure context (similar to GraphState)
        state = self.capture_failure_context(executable_path, output_file)

        # Step 2: Analyze failure if needed (tool-like function)
        if state["exit_code"] != 0:
            analysis = self.analyze_failure_pattern(state)
            state["analysis"] = analysis

            # Step 3: Generate remediation (agent-like function)
            remediation = self.generate_remediation(state, analysis)
            state["remediation"] = remediation

            # Step 4: Save for LCEL team (similar to checkpoint)
            failure_file = self.save_failure_analysis(state)

            # Step 5: Optionally trigger team analysis for high-confidence failures
            team_triggered = self.trigger_team_analysis(failure_file)

            print(f"Failure trapped: {analysis['error_type']} (confidence: {analysis['confidence']})")
            print(f"Analysis saved: {failure_file}")
            print(f"Suggested agents: {', '.join(analysis['suggested_agents'])}")
            if team_triggered:
                print("LCEL team analysis triggered for high-confidence failure")

        return state["exit_code"]

def main():
    """Main entry point for trap execution"""

    if len(sys.argv) != 3:
        print("Usage: python3 lcel_regression_trap.py <executable> <output_file>")
        sys.exit(1)

    executable_path = sys.argv[1]
    output_file = sys.argv[2]

    trap = MinimalLCELTrap()
    exit_code = trap.execute_trap(executable_path, output_file)

    sys.exit(exit_code)

if __name__ == "__main__":
    main()