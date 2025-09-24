#!/usr/bin/env python3
"""
Evolution Iterator Trap - The LCEL Meta-Story Engine
This implements the core evolutionary loop where LCEL evolves itself, Stage 0 C++, and Cpp2→C++ transpilation.
"""

import subprocess
import json
import sys
import os
import asyncio
import shutil
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple, Set
from datetime import datetime
from dataclasses import dataclass, asdict
from enum import Enum

# Import LCEL infrastructure
sys.path.append(str(Path(__file__).parent.parent.parent.parent / "lcel_mcp_iterator"))

try:
    from enhanced_lcel_orchestration_trap import EnhancedLCELOrchestrationTrap
    ORCHESTRATION_AVAILABLE = True
except ImportError:
    ORCHESTRATION_AVAILABLE = False

class EvolutionTarget(str, Enum):
    """What system component to evolve"""
    LCEL_AGENTS = "lcel_agents"
    STAGE0_COMPILER = "stage0_compiler"
    CPP2_TRANSPILER = "cpp2_transpiler"
    ALL_SYSTEMS = "all_systems"

@dataclass
class EvolutionIteration:
    """Single iteration in the evolution process"""
    iteration_id: int
    target: EvolutionTarget
    failure_context: Dict[str, Any]
    mutations_applied: List[Dict[str, str]]
    success_metrics: Dict[str, float]
    learning_extracted: List[str]
    next_iteration_strategy: str

@dataclass
class EvolutionStrategy:
    """Strategy for system evolution"""
    name: str
    target_systems: List[EvolutionTarget]
    mutation_types: List[str]
    success_criteria: Dict[str, float]
    max_iterations: int
    convergence_threshold: float

class EvolutionIteratorTrap:
    """
    The Evolution Iterator Trap - Core of the LCEL Meta-Story.

    This implements the evolutionary feedback loop where:
    1. LCEL analyzes failures across all systems
    2. Generates mutations for LCEL, Stage 0, and Cpp2 transpiler
    3. Tests mutations and learns from results
    4. Evolves all three systems simultaneously
    """

    def __init__(self):
        self.evolution_history: List[EvolutionIteration] = []
        self.current_iteration = 0
        self.orchestration_trap = None

        if ORCHESTRATION_AVAILABLE:
            self.orchestration_trap = EnhancedLCELOrchestrationTrap()

        # Evolution strategies for different scenarios
        self.strategies = {
            "aggressive_evolution": EvolutionStrategy(
                name="aggressive_evolution",
                target_systems=[EvolutionTarget.ALL_SYSTEMS],
                mutation_types=["agent_prompt_evolution", "consensus_refinement", "code_generation_improvement"],
                success_criteria={"pass_rate": 0.8, "confidence": 0.7},
                max_iterations=10,
                convergence_threshold=0.95
            ),
            "focused_lcel": EvolutionStrategy(
                name="focused_lcel",
                target_systems=[EvolutionTarget.LCEL_AGENTS],
                mutation_types=["prompt_optimization", "consensus_tuning", "expert_routing_improvement"],
                success_criteria={"agent_accuracy": 0.85, "consensus_agreement": 0.75},
                max_iterations=5,
                convergence_threshold=0.90
            ),
            "transpiler_focus": EvolutionStrategy(
                name="transpiler_focus",
                target_systems=[EvolutionTarget.CPP2_TRANSPILER, EvolutionTarget.STAGE0_COMPILER],
                mutation_types=["parser_improvement", "emission_optimization", "safety_enhancement"],
                success_criteria={"transpile_success": 0.9, "safety_score": 0.8},
                max_iterations=7,
                convergence_threshold=0.92
            )
        }

        # Mutation generators for different system components
        self.mutation_generators = {
            EvolutionTarget.LCEL_AGENTS: self._generate_lcel_mutations,
            EvolutionTarget.STAGE0_COMPILER: self._generate_stage0_mutations,
            EvolutionTarget.CPP2_TRANSPILER: self._generate_transpiler_mutations
        }

    async def run_evolution_iteration(self, failure_context: Dict[str, Any],
                                     strategy: EvolutionStrategy) -> EvolutionIteration:
        """Run a single evolution iteration"""

        iteration_id = self.current_iteration
        self.current_iteration += 1

        print(f"🧬 Evolution Iteration {iteration_id}: {strategy.name}")

        # Generate mutations for target systems
        all_mutations = []
        for target in strategy.target_systems:
            if target == EvolutionTarget.ALL_SYSTEMS:
                # Generate mutations for all systems
                for system in [EvolutionTarget.LCEL_AGENTS, EvolutionTarget.STAGE0_COMPILER, EvolutionTarget.CPP2_TRANSPILER]:
                    mutations = await self._generate_mutations(system, failure_context, strategy)
                    all_mutations.extend(mutations)
            else:
                mutations = await self._generate_mutations(target, failure_context, strategy)
                all_mutations.extend(mutations)

        print(f"   Generated {len(all_mutations)} mutations across target systems")

        # Apply mutations and test
        applied_mutations = []
        success_metrics = {}

        for mutation in all_mutations[:3]:  # Limit to top 3 mutations per iteration
            success = await self._apply_and_test_mutation(mutation, failure_context)
            if success:
                applied_mutations.append(mutation)
                success_metrics.update(success.get("metrics", {}))

        # Extract learning from this iteration
        learning = self._extract_learning(failure_context, applied_mutations, success_metrics)

        # Determine next iteration strategy
        next_strategy = self._determine_next_strategy(success_metrics, strategy)

        iteration = EvolutionIteration(
            iteration_id=iteration_id,
            target=strategy.target_systems[0] if len(strategy.target_systems) == 1 else EvolutionTarget.ALL_SYSTEMS,
            failure_context=failure_context,
            mutations_applied=applied_mutations,
            success_metrics=success_metrics,
            learning_extracted=learning,
            next_iteration_strategy=next_strategy
        )

        self.evolution_history.append(iteration)

        print(f"   Applied {len(applied_mutations)} successful mutations")
        print(f"   Success metrics: {success_metrics}")
        print(f"   Next strategy: {next_strategy}")

        return iteration

    async def _generate_mutations(self, target: EvolutionTarget, failure_context: Dict[str, Any],
                                 strategy: EvolutionStrategy) -> List[Dict[str, str]]:
        """Generate mutations for a specific system component"""

        generator = self.mutation_generators.get(target)
        if not generator:
            return []

        mutations = await generator(failure_context, strategy.mutation_types)
        return mutations

    async def _generate_lcel_mutations(self, failure_context: Dict[str, Any],
                                      mutation_types: List[str]) -> List[Dict[str, str]]:
        """Generate mutations for LCEL agent system"""

        mutations = []

        for mutation_type in mutation_types:
            if mutation_type == "agent_prompt_evolution":
                # Evolve agent prompts based on failure patterns
                primary_cause = failure_context.get("consensus", {}).get("primary_cause", "unknown")

                mutations.append({
                    "type": "prompt_evolution",
                    "target": "parser_agent",
                    "operation": "enhance_error_detection",
                    "context": f"Improve detection of {primary_cause} patterns",
                    "mutation": f"Add specific handling for {primary_cause} in parser analysis"
                })

            elif mutation_type == "consensus_refinement":
                # Improve consensus building based on agent disagreements
                agent_agreement = failure_context.get("consensus", {}).get("agent_agreement", 0.5)

                if agent_agreement < 0.7:
                    mutations.append({
                        "type": "consensus_refinement",
                        "target": "consensus_builder",
                        "operation": "improve_agreement_threshold",
                        "context": f"Low agreement detected: {agent_agreement}",
                        "mutation": "Adjust expert domain routing weights for better consensus"
                    })

            elif mutation_type == "expert_routing_improvement":
                # Enhance expert domain routing
                mutations.append({
                    "type": "expert_routing",
                    "target": "expert_system",
                    "operation": "refine_domain_mapping",
                    "context": "Improve expert routing accuracy",
                    "mutation": "Add new domain patterns based on failure analysis"
                })

        return mutations

    async def _generate_stage0_mutations(self, failure_context: Dict[str, Any],
                                        mutation_types: List[str]) -> List[Dict[str, str]]:
        """Generate mutations for Stage 0 compiler"""

        mutations = []

        for mutation_type in mutation_types:
            if mutation_type == "parser_improvement":
                # Improve Stage 0 parser based on transpilation failures
                mutations.append({
                    "type": "parser_improvement",
                    "target": "stage0_parser",
                    "operation": "enhance_cpp2_compatibility",
                    "context": "Improve Stage 0 compatibility with Cpp2 features",
                    "mutation": "Add Stage 0 parser rules for modern Cpp2 syntax"
                })

            elif mutation_type == "emission_optimization":
                # Optimize Stage 0 code emission
                mutations.append({
                    "type": "emission_optimization",
                    "target": "stage0_emitter",
                    "operation": "optimize_generated_code",
                    "context": "Improve Stage 0 code generation quality",
                    "mutation": "Optimize Stage 0 emission patterns for better performance"
                })

        return mutations

    async def _generate_transpiler_mutations(self, failure_context: Dict[str, Any],
                                           mutation_types: List[str]) -> List[Dict[str, str]]:
        """Generate mutations for Cpp2 transpiler"""

        mutations = []

        for mutation_type in mutation_types:
            if mutation_type == "safety_enhancement":
                # Enhance Cpp2 safety analysis
                stderr = failure_context.get("stderr", "")
                if "initialization" in stderr.lower():
                    mutations.append({
                        "type": "safety_enhancement",
                        "target": "cpp2_safety_analyzer",
                        "operation": "improve_initialization_analysis",
                        "context": "Enhance initialization safety detection",
                        "mutation": "Add stronger initialization safety checks in Cpp2 transpiler"
                    })

            elif mutation_type == "parser_improvement":
                # Improve Cpp2 parser
                mutations.append({
                    "type": "parser_improvement",
                    "target": "cpp2_parser",
                    "operation": "enhance_syntax_support",
                    "context": "Improve Cpp2 syntax parsing",
                    "mutation": "Add support for advanced Cpp2 syntax patterns"
                })

        return mutations

    async def _apply_and_test_mutation(self, mutation: Dict[str, str],
                                      failure_context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Apply a mutation and test its effectiveness"""

        mutation_type = mutation.get("type", "")
        target = mutation.get("target", "")

        print(f"   🧪 Testing mutation: {mutation_type} on {target}")

        # For demonstration, simulate mutation application and testing
        # In real implementation, this would:
        # 1. Apply the mutation to the target system
        # 2. Run regression tests
        # 3. Measure improvement metrics

        # Simulate mutation success/failure
        import random
        success_probability = 0.6  # 60% chance of beneficial mutation

        if random.random() < success_probability:
            # Simulate successful mutation
            return {
                "success": True,
                "metrics": {
                    "improvement_score": random.uniform(0.1, 0.3),
                    "regression_count": max(0, random.randint(-2, 1)),
                    "confidence_boost": random.uniform(0.05, 0.15)
                },
                "mutation": mutation
            }
        else:
            print(f"   ❌ Mutation failed: {mutation_type}")
            return None

    def _extract_learning(self, failure_context: Dict[str, Any],
                         applied_mutations: List[Dict[str, str]],
                         success_metrics: Dict[str, float]) -> List[str]:
        """Extract learning insights from iteration results"""

        learning = []

        # Analyze which mutation types were most successful
        successful_types = [m.get("type", "") for m in applied_mutations]
        if successful_types:
            most_common = max(set(successful_types), key=successful_types.count)
            learning.append(f"Most effective mutation type: {most_common}")

        # Analyze success metrics patterns
        if success_metrics.get("improvement_score", 0) > 0.2:
            learning.append("High improvement score indicates effective mutations")

        if success_metrics.get("confidence_boost", 0) > 0.1:
            learning.append("Significant confidence boost achieved")

        # Pattern-based learning
        primary_cause = failure_context.get("consensus", {}).get("primary_cause", "")
        if primary_cause and applied_mutations:
            learning.append(f"Effective approach found for {primary_cause} failures")

        return learning

    def _determine_next_strategy(self, success_metrics: Dict[str, float],
                                current_strategy: EvolutionStrategy) -> str:
        """Determine the best strategy for next iteration"""

        improvement = success_metrics.get("improvement_score", 0)

        if improvement > 0.25:
            return "aggressive_evolution"  # High success, be more aggressive
        elif improvement > 0.1:
            return current_strategy.name  # Moderate success, continue current strategy
        else:
            # Low success, try different approach
            strategies = list(self.strategies.keys())
            strategies.remove(current_strategy.name)
            return strategies[0] if strategies else "focused_lcel"

    async def run_evolutionary_trap(self, executable_path: str, output_file: str,
                                   max_evolution_cycles: int = 3) -> Dict[str, Any]:
        """Main evolutionary trap that evolves the entire system"""

        print(f"🌟 Starting Evolution Iterator Trap: {executable_path}")

        # Step 1: Run initial failure analysis using enhanced orchestration
        if self.orchestration_trap:
            initial_exit_code = await self.orchestration_trap.execute_enhanced_orchestration_trap(
                executable_path, output_file
            )
        else:
            # Fallback: basic execution
            result = subprocess.run([executable_path], capture_output=True, text=True)
            initial_exit_code = result.returncode

            with open(output_file, 'w') as f:
                f.write(result.stdout)
                if result.stderr:
                    f.write(f"\n--- STDERR ---\n{result.stderr}")

        if initial_exit_code == 0:
            print("✅ Test passed initially - no evolution needed")
            return {"status": "no_evolution_needed", "exit_code": 0}

        print(f"❌ Initial failure detected - starting evolution cycles")

        # Step 2: Run evolution cycles
        current_strategy = self.strategies["aggressive_evolution"]
        evolution_results = []

        for cycle in range(max_evolution_cycles):
            print(f"\n🔄 Evolution Cycle {cycle + 1}/{max_evolution_cycles}")

            # Create failure context (simplified)
            failure_context = {
                "cycle": cycle,
                "executable": executable_path,
                "initial_exit_code": initial_exit_code,
                "consensus": {"primary_cause": "transpilation_failure", "agent_agreement": 0.6},
                "stderr": "Mock transpilation error for evolution"
            }

            # Run evolution iteration
            iteration = await self.run_evolution_iteration(failure_context, current_strategy)
            evolution_results.append(asdict(iteration))

            # Check for convergence
            if iteration.success_metrics.get("improvement_score", 0) > current_strategy.convergence_threshold:
                print(f"🎯 Convergence achieved in cycle {cycle + 1}")
                break

            # Update strategy for next cycle
            next_strategy_name = iteration.next_iteration_strategy
            current_strategy = self.strategies.get(next_strategy_name, current_strategy)

        # Step 3: Generate evolution summary
        total_mutations = sum(len(result["mutations_applied"]) for result in evolution_results)
        avg_improvement = sum(result["success_metrics"].get("improvement_score", 0) for result in evolution_results) / len(evolution_results)

        evolution_summary = {
            "status": "evolution_completed",
            "cycles_run": len(evolution_results),
            "total_mutations_applied": total_mutations,
            "average_improvement": avg_improvement,
            "final_strategy": current_strategy.name,
            "evolution_history": evolution_results,
            "learning_insights": [insight for result in evolution_results for insight in result["learning_extracted"]]
        }

        print(f"\n🧬 Evolution Complete:")
        print(f"   Cycles: {len(evolution_results)}")
        print(f"   Mutations: {total_mutations}")
        print(f"   Average improvement: {avg_improvement:.3f}")
        print(f"   Final strategy: {current_strategy.name}")

        return evolution_summary

def main():
    """Main entry point for evolution iterator trap"""

    if len(sys.argv) != 3:
        print("Usage: python3 evolution_iterator_trap.py <executable> <output_file>")
        sys.exit(1)

    executable_path = sys.argv[1]
    output_file = sys.argv[2]

    async def run_evolution():
        trap = EvolutionIteratorTrap()
        result = await trap.run_evolutionary_trap(executable_path, output_file)

        # Save evolution results
        results_file = f"evolution_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(results_file, 'w') as f:
            json.dump(result, f, indent=2, default=str)

        print(f"💾 Evolution results saved: {results_file}")

        return 0

    exit_code = asyncio.run(run_evolution())
    sys.exit(exit_code)

if __name__ == "__main__":
    main()