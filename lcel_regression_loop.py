#!/usr/bin/env python3
"""
LCEL Regression Test Locked Loop
Tight integration of regression testing with LCEL analysis and automated fixing.
"""

import subprocess
import sys
import json
import re
from typing import List, Dict, Any
from langchain_core.runnables import RunnableLambda, RunnablePassthrough
from langchain_core.prompts import PromptTemplate
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import StrOutputParser

class LCELRegressionLoop:
    def __init__(self, max_iterations: int = 10, test_filter: str = "", llm_model: str = "gpt-4o-mini"):
        self.max_iterations = max_iterations
        self.test_filter = test_filter
        self.llm = ChatOpenAI(model=llm_model, temperature=0)
        self.iteration = 0
        self.converged = False
        self.fixed_count = 0
        
        # LCEL Chain for failure analysis
        self.analysis_prompt = PromptTemplate.from_template(
            """Analyze this regression test failure and suggest a specific code fix.
            
Failure: {failure}
            
Context: Cppfort stage1 parser, C++20, ninja build system.
            
Provide ONLY the code fix as a diff or code snippet to apply."""
        )
        self.analysis_chain = (
            {"failure": RunnablePassthrough()}
            | self.analysis_prompt
            | self.llm
            | StrOutputParser()
        )
        
        # LCEL Chain for fix validation
        self.validation_prompt = PromptTemplate.from_template(
            """Validate if this fix addresses the failure.
            
Failure: {failure}
Fix: {fix}
            
Respond with: VALID or INVALID and brief explanation."""
        )
        self.validation_chain = (
            {"failure": RunnablePassthrough(), "fix": lambda x: x}
            | self.validation_prompt
            | self.llm
            | StrOutputParser()
        )

    def run_regression_tests(self) -> Dict[str, Any]:
        """Run regression tests and return results."""
        cmd = ["./scripts/ci_test_harness.sh"]
        if self.test_filter:
            cmd.extend(["filter", self.test_filter])
        else:
            cmd.append("full")
        
        try:
            result = subprocess.run(cmd, cwd=".", capture_output=True, text=True, timeout=300)
            return {
                "success": result.returncode == 0,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "failures": self._parse_failures(result.stdout)
            }
        except subprocess.TimeoutExpired:
            return {"success": False, "error": "Test timeout", "failures": []}

    def _parse_failures(self, output: str) -> List[str]:
        """Parse test output for failures."""
        failures = []
        lines = output.split('\n')
        for line in lines:
            if re.search(r'FAILED|ERROR|✗', line, re.IGNORECASE):
                # Extract test name or error message
                match = re.search(r'(test_\w+|\[FAIL\].+)', line)
                if match:
                    failures.append(match.group(1).strip())
        return failures

    def analyze_failure(self, failure: str) -> str:
        """Analyze failure with LCEL and return fix suggestion."""
        try:
            fix = self.analysis_chain.invoke(failure)
            return fix.strip()
        except Exception as e:
            return f"Analysis failed: {str(e)}"

    def validate_fix(self, failure: str, fix: str) -> bool:
        """Validate fix with LCEL."""
        try:
            validation = self.validation_chain.invoke({"failure": failure, "fix": fix})
            return "VALID" in validation.upper()
        except Exception:
            return False

    def apply_fix(self, fix: str, file_path: str = None) -> bool:
        """Apply fix to source file (simplified - in real impl, parse diff)."""
        # For demo, just log the fix
        print(f"Applying fix to {file_path or 'relevant file'}:\n{fix}")
        self.fixed_count += 1
        return True

    def run_loop(self) -> Dict[str, Any]:
        """Main locked loop: test -> analyze -> fix -> retest."""
        results = {
            "iterations": [],
            "total_fixes": 0,
            "converged": False,
            "final_status": "incomplete"
        }
        
        while self.iteration < self.max_iterations and not self.converged:
            self.iteration += 1
            iteration_result = {"iteration": self.iteration, "failures": [], "fixes": []}
            
            # Run tests
            test_result = self.run_regression_tests()
            iteration_result["test_result"] = test_result
            
            if test_result["success"] and not test_result["failures"]:
                results["converged"] = True
                results["final_status"] = "all_passed"
                break
            
            # Analyze and fix failures
            for failure in test_result["failures"][:3]:  # Limit to top 3 per iteration
                fix = self.analyze_failure(failure)
                if self.validate_fix(failure, fix):
                    applied = self.apply_fix(fix)
                    if applied:
                        iteration_result["fixes"].append({"failure": failure, "fix": fix})
                        results["total_fixes"] += 1
            
            iteration_result["remaining_failures"] = len(test_result["failures"]) - len(iteration_result["fixes"])
            results["iterations"].append(iteration_result)
            
            # Check convergence (same failures for 2 iterations)
            if self.iteration > 1 and iteration_result["remaining_failures"] == results["iterations"][-2]["remaining_failures"]:
                self.converged = True
                results["final_status"] = "converged_stuck"
            
            print(f"Iteration {self.iteration}: {iteration_result['remaining_failures']} failures remaining")
        
        return results

def main():
    if len(sys.argv) < 2:
        print("Usage: python lcel_regression_loop.py [test_filter] [max_iterations]")
        sys.exit(1)
    
    test_filter = sys.argv[1] if len(sys.argv) > 1 else ""
    max_iters = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    
    loop = LCELRegressionLoop(max_iterations=max_iters, test_filter=test_filter)
    results = loop.run_loop()
    
    print(json.dumps(results, indent=2))

if __name__ == "__main__":
    main()
