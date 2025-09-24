#!/usr/bin/env python3
"""
Brute-Force Iterator for Stage1 Transpiler Evolution.
Circular synergy: tests → failures → LCEL convergence → fixes → more tests.
"""

import asyncio
import json
import subprocess
import time
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from datetime import datetime

@dataclass
class IterationMetrics:
    """Track progress across iterations."""
    iteration: int
    tests_passed: int
    tests_total: int
    pass_rate: float
    docs_compliance: float
    convergence_time: float
    fixes_applied: int
    lcel_efficiency: float

class BruteForceIterator:
    """Main brute-force evolution loop."""

    def __init__(self):
        self.iteration = 0
        self.metrics_history = []
        self.wheel_path = Path("mcp-lcel-bridge/dist/lcel_mcp_bridge-0.1.0-py3-none-any.whl")
        self.regression_dir = Path("src/test/regression-tests")
        self.docs_dir = Path("docs")

    async def run_evolution_loop(self, max_iterations: int = 1000):
        """Main evolution loop with circular synergy."""

        print("🌀 Starting Brute-Force Evolution Loop")
        print("="*60)
        print(f"Max iterations: {max_iterations}")
        print(f"Wheel: {self.wheel_path}")
        print(f"Regression tests: {self.regression_dir}")
        print("="*60)

        while self.iteration < max_iterations:
            self.iteration += 1
            start_time = time.time()

            print(f"\n🔄 ITERATION {self.iteration}")
            print("-"*40)

            # Phase 1: Run regression tests
            test_results = await self._run_regression_tests()

            # Phase 2: Validate against documentation
            docs_compliance = await self._check_docs_compliance()

            # Phase 3: If failures, trigger LCEL convergence
            if test_results['failures'] > 0:
                fixes = await self._trigger_lcel_convergence(test_results)
                await self._apply_fixes(fixes)

            # Phase 4: Measure progress
            metrics = self._calculate_metrics(
                test_results, docs_compliance, time.time() - start_time
            )
            self.metrics_history.append(metrics)

            # Phase 5: Check for convergence/success
            if await self._check_success_criteria(metrics):
                print(f"\n🎯 SUCCESS! Converged in {self.iteration} iterations")
                break

            # Phase 6: Adapt LCEL system based on learning
            await self._evolve_lcel_efficiency()

            print(f"📊 Progress: {metrics.pass_rate:.1%} tests passing")

        print("\n🏁 Evolution loop completed")
        await self._generate_final_report()

    async def _run_regression_tests(self) -> Dict[str, Any]:
        """Run regression tests and capture results."""
        print("  🧪 Running regression tests...")

        # Use ninja to build and test
        result = subprocess.run(
            ['ninja', '-C', 'build', 'test'],
            capture_output=True,
            text=True,
            timeout=300
        )

        # Parse test results
        passed = result.stdout.count('PASS')
        failed = result.stdout.count('FAIL')
        total = passed + failed

        # Capture specific failures for LCEL analysis
        failures = []
        if result.returncode != 0:
            failures = self._parse_test_failures(result.stderr)

        return {
            'passed': passed,
            'failed': failed,
            'total': total,
            'failures': failures,
            'raw_output': result.stdout + result.stderr
        }

    async def _check_docs_compliance(self) -> float:
        """Check compliance with documentation specs."""
        print("  📚 Checking documentation compliance...")

        # Read cpp2 spec files
        spec_files = list(self.docs_dir.glob("cpp*.md"))
        total_rules = 0
        compliant_rules = 0

        for spec_file in spec_files:
            rules = await self._extract_spec_rules(spec_file)
            total_rules += len(rules)

            for rule in rules:
                if await self._test_rule_compliance(rule):
                    compliant_rules += 1

        compliance = compliant_rules / total_rules if total_rules > 0 else 1.0
        print(f"    📏 Compliance: {compliance:.1%} ({compliant_rules}/{total_rules})")
        return compliance

    async def _trigger_lcel_convergence(self, test_results: Dict) -> List[Dict]:
        """Trigger LCEL agent convergence on failures."""
        print("  🤖 Triggering LCEL convergence...")

        fixes = []

        for failure in test_results['failures']:
            print(f"    🔍 Analyzing: {failure['test_name']}")

            # Create failure context for LCEL
            failure_context = {
                'test_name': failure['test_name'],
                'error_type': failure['error_type'],
                'stacktrace': failure.get('stacktrace', ''),
                'cpp2_source': failure.get('source', ''),
                'expected_output': failure.get('expected', ''),
                'actual_output': failure.get('actual', '')
            }

            # Run orchestrated convergence
            from lcel_mcp_iterator.orchestrated_convergence import OrchestratedConvergence
            orchestrator = OrchestratedConvergence()

            fix = await orchestrator.converge_on_fix(failure_context)

            if fix.get('consensus') or fix.get('best_effort'):
                fixes.append(fix)
                print(f"    ✅ Fix converged for {failure['test_name']}")
            else:
                print(f"    ❌ No fix found for {failure['test_name']}")

        return fixes

    async def _apply_fixes(self, fixes: List[Dict]):
        """Apply LCEL-converged fixes to Stage1 transpiler."""
        print("  🔧 Applying fixes...")

        for fix in fixes:
            if 'patch' in fix:
                # Apply code patch
                patch_file = f"/tmp/fix_{int(time.time())}.patch"
                with open(patch_file, 'w') as f:
                    f.write(fix['patch'])

                result = subprocess.run(['patch', '-p1', '-i', patch_file])
                if result.returncode == 0:
                    print(f"    ✅ Applied patch")
                else:
                    print(f"    ❌ Failed to apply patch")

            elif 'code_changes' in fix:
                # Apply direct code changes
                for change in fix['code_changes']:
                    file_path = change['file']
                    new_content = change['content']

                    Path(file_path).write_text(new_content)
                    print(f"    ✅ Updated {file_path}")

        # Rebuild Stage1 transpiler
        print("  🔨 Rebuilding Stage1 transpiler...")
        subprocess.run(['ninja', '-C', 'build', 'stage1_transpiler'])

    def _calculate_metrics(self, test_results: Dict, docs_compliance: float,
                          iteration_time: float) -> IterationMetrics:
        """Calculate metrics for this iteration."""

        total_tests = test_results['total']
        passed_tests = test_results['passed']
        pass_rate = passed_tests / total_tests if total_tests > 0 else 0.0

        # Calculate LCEL efficiency (how fast it converges)
        baseline_time = 60.0  # 1 minute baseline
        efficiency = max(0.0, (baseline_time - iteration_time) / baseline_time)

        return IterationMetrics(
            iteration=self.iteration,
            tests_passed=passed_tests,
            tests_total=total_tests,
            pass_rate=pass_rate,
            docs_compliance=docs_compliance,
            convergence_time=iteration_time,
            fixes_applied=len(test_results.get('failures', [])),
            lcel_efficiency=efficiency
        )

    async def _check_success_criteria(self, metrics: IterationMetrics) -> bool:
        """Check if we've achieved success."""

        # Success criteria
        if metrics.pass_rate >= 0.95:  # 95% tests passing
            if metrics.docs_compliance >= 0.90:  # 90% docs compliance
                return True

        # Check if we're making progress
        if len(self.metrics_history) >= 10:
            recent = self.metrics_history[-10:]
            if all(m.pass_rate == recent[0].pass_rate for m in recent):
                print("  ⚠️  No progress in last 10 iterations")
                return False

        return False

    async def _evolve_lcel_efficiency(self):
        """Evolve LCEL system based on what's working."""
        print("  🧠 Evolving LCEL efficiency...")

        if len(self.metrics_history) >= 2:
            current = self.metrics_history[-1]
            previous = self.metrics_history[-2]

            # If efficiency improved, reinforce successful patterns
            if current.lcel_efficiency > previous.lcel_efficiency:
                await self._reinforce_successful_patterns()
            else:
                await self._adjust_convergence_strategy()

    async def _reinforce_successful_patterns(self):
        """Reinforce patterns that led to success."""
        # This would update LCEL agent weightings/prompts
        print("    ✅ Reinforcing successful patterns")

    async def _adjust_convergence_strategy(self):
        """Adjust strategy when not making progress."""
        # This would modify agent selection, tool usage, etc.
        print("    🔄 Adjusting convergence strategy")

    def _parse_test_failures(self, stderr: str) -> List[Dict]:
        """Parse test failures from stderr."""
        failures = []
        lines = stderr.split('\n')

        current_test = None
        for line in lines:
            if 'FAIL:' in line:
                current_test = {
                    'test_name': line.split('FAIL:')[-1].strip(),
                    'error_type': 'unknown',
                    'stacktrace': ''
                }
            elif current_test and ('error:' in line or 'failed:' in line):
                current_test['error_type'] = 'compile_error'
                current_test['stacktrace'] += line + '\n'
            elif current_test and line.strip() == '':
                failures.append(current_test)
                current_test = None

        return failures

    async def _extract_spec_rules(self, spec_file: Path) -> List[Dict]:
        """Extract testable rules from spec file."""
        content = spec_file.read_text()
        rules = []

        # Simple rule extraction - look for code examples
        lines = content.split('\n')
        for i, line in enumerate(lines):
            if line.strip().startswith('```cpp2'):
                # Found cpp2 code block
                code_block = []
                j = i + 1
                while j < len(lines) and not lines[j].strip().startswith('```'):
                    code_block.append(lines[j])
                    j += 1

                rules.append({
                    'type': 'code_example',
                    'source': '\n'.join(code_block),
                    'file': spec_file.name,
                    'line': i + 1
                })

        return rules

    async def _test_rule_compliance(self, rule: Dict) -> bool:
        """Test if transpiler complies with a spec rule."""
        if rule['type'] == 'code_example':
            # Try to transpile the example
            temp_file = Path(f"/tmp/test_{int(time.time())}.cpp2")
            temp_file.write_text(rule['source'])

            result = subprocess.run(
                ['./build/stage1_transpiler', str(temp_file)],
                capture_output=True
            )

            temp_file.unlink()
            return result.returncode == 0

        return True

    async def _generate_final_report(self):
        """Generate final evolution report."""
        report_file = Path(f"build/evolution_report_{int(time.time())}.json")

        report = {
            'total_iterations': self.iteration,
            'final_metrics': asdict(self.metrics_history[-1]) if self.metrics_history else {},
            'metrics_history': [asdict(m) for m in self.metrics_history],
            'success': self.metrics_history[-1].pass_rate >= 0.95 if self.metrics_history else False
        }

        report_file.write_text(json.dumps(report, indent=2))
        print(f"📊 Final report saved to {report_file}")

async def main():
    """Entry point for brute-force evolution."""
    iterator = BruteForceIterator()
    await iterator.run_evolution_loop()

if __name__ == '__main__':
    asyncio.run(main())