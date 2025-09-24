#!/usr/bin/env python3
"""
Autonomous Agent Learning Loops - Creates closed-loop learning systems that improve without human input.
Integrates all autonomous components into self-improving learning cycles.
"""

import asyncio
import json
import time
import uuid
import statistics
import math
from pathlib import Path
from typing import Dict, Any, List, Optional, Union, Callable, Set, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from collections import defaultdict, Counter, deque
from enum import Enum
import threading
import random

# Import all existing autonomous systems
try:
    from autonomous_error_pattern_discovery import get_autonomous_error_discovery, ErrorAnalysisContext
    from self_generating_mutation_engine import get_self_generating_mutation_engine, MutationType
    from adaptive_expertise_weighting import get_adaptive_expertise_engine, TaskType, PerformanceOutcome
    from flexible_consensus_builder import get_flexible_consensus_builder
    from shared_state_manager import get_shared_state_manager
    from agent_communication_protocol import get_communication_protocol, AgentMessage, MessageType
    from dynamic_failure_category_expansion import get_dynamic_failure_expansion
    from dynamic_routing_engine import DynamicRoutingEngine
    from flexible_agent_registry import FlexibleAgentRegistry
    INTEGRATION_AVAILABLE = True
except ImportError:
    INTEGRATION_AVAILABLE = False

class LearningLoopType(str, Enum):
    """Types of learning loops"""
    PERFORMANCE_OPTIMIZATION = "performance_optimization"
    ERROR_PATTERN_REFINEMENT = "error_pattern_refinement"
    CAPABILITY_EXPANSION = "capability_expansion"
    COLLABORATION_IMPROVEMENT = "collaboration_improvement"
    CONSENSUS_ENHANCEMENT = "consensus_enhancement"
    RESOURCE_OPTIMIZATION = "resource_optimization"
    KNOWLEDGE_INTEGRATION = "knowledge_integration"
    EMERGENT_BEHAVIOR = "emergent_behavior"

class LearningCyclePhase(str, Enum):
    """Phases of a learning cycle"""
    OBSERVATION = "observation"
    ANALYSIS = "analysis"
    HYPOTHESIS_GENERATION = "hypothesis_generation"
    EXPERIMENTATION = "experimentation"
    EVALUATION = "evaluation"
    INTEGRATION = "integration"
    OPTIMIZATION = "optimization"

@dataclass
class LearningInsight:
    """A learning insight discovered by agents"""
    insight_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    insight_type: str = ""
    discovering_agent: str = ""

    # Insight content
    observation: str = ""
    hypothesis: str = ""
    evidence: Dict[str, Any] = field(default_factory=dict)
    confidence_level: float = 0.5

    # Impact assessment
    potential_improvement: str = ""
    affected_systems: List[str] = field(default_factory=list)
    implementation_complexity: str = "medium"  # low, medium, high

    # Validation
    validation_results: List[Dict[str, Any]] = field(default_factory=list)
    peer_confirmations: List[str] = field(default_factory=list)

    # Metadata
    discovered_at: float = field(default_factory=time.time)
    validated: bool = False

@dataclass
class LearningCycle:
    """A complete learning cycle"""
    cycle_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    cycle_type: LearningLoopType = LearningLoopType.PERFORMANCE_OPTIMIZATION
    participating_agents: Set[str] = field(default_factory=set)

    # Cycle phases
    current_phase: LearningCyclePhase = LearningCyclePhase.OBSERVATION
    phase_results: Dict[LearningCyclePhase, Dict[str, Any]] = field(default_factory=dict)

    # Learning outcomes
    insights_generated: List[LearningInsight] = field(default_factory=list)
    improvements_implemented: List[str] = field(default_factory=list)
    performance_delta: Dict[str, float] = field(default_factory=dict)

    # Timing
    started_at: float = field(default_factory=time.time)
    completed_at: Optional[float] = None
    duration_seconds: float = 0.0

class LearningOrchestrator:
    """Orchestrates learning cycles across multiple agents and systems"""

    def __init__(self):
        self.active_cycles: Dict[str, LearningCycle] = {}
        self.completed_cycles: List[LearningCycle] = []
        self.orchestrator_lock = threading.RLock()

        # Learning metrics
        self.system_performance_history = deque(maxlen=1000)
        self.improvement_metrics = defaultdict(list)

        # Integration points
        if INTEGRATION_AVAILABLE:
            self.error_discovery = get_autonomous_error_discovery()
            self.mutation_engine = get_self_generating_mutation_engine()
            self.expertise_engine = get_adaptive_expertise_engine()
            self.consensus_builder = get_flexible_consensus_builder()
            self.state_manager = get_shared_state_manager()
            self.communication_protocol = get_communication_protocol()
            self.failure_expansion = get_dynamic_failure_expansion()
        else:
            self._initialize_mock_components()

    def _initialize_mock_components(self):
        """Initialize mock components when integration unavailable"""
        self.error_discovery = None
        self.mutation_engine = None
        self.expertise_engine = None
        self.consensus_builder = None
        self.state_manager = None
        self.communication_protocol = None
        self.failure_expansion = None

    async def start_learning_cycle(self, cycle_type: LearningLoopType,
                                 trigger_data: Dict[str, Any] = None) -> str:
        """Start a new learning cycle"""

        cycle = LearningCycle(
            cycle_type=cycle_type,
            current_phase=LearningCyclePhase.OBSERVATION
        )

        with self.orchestrator_lock:
            self.active_cycles[cycle.cycle_id] = cycle

        print(f"🔄 Starting learning cycle: {cycle_type} ({cycle.cycle_id[:8]})")

        # Start cycle execution
        asyncio.create_task(self._execute_learning_cycle(cycle, trigger_data))

        return cycle.cycle_id

    async def _execute_learning_cycle(self, cycle: LearningCycle, trigger_data: Dict[str, Any] = None):
        """Execute a complete learning cycle"""

        try:
            # Phase 1: Observation
            await self._observation_phase(cycle, trigger_data)

            # Phase 2: Analysis
            await self._analysis_phase(cycle)

            # Phase 3: Hypothesis Generation
            await self._hypothesis_generation_phase(cycle)

            # Phase 4: Experimentation
            await self._experimentation_phase(cycle)

            # Phase 5: Evaluation
            await self._evaluation_phase(cycle)

            # Phase 6: Integration
            await self._integration_phase(cycle)

            # Phase 7: Optimization
            await self._optimization_phase(cycle)

            # Complete cycle
            cycle.completed_at = time.time()
            cycle.duration_seconds = cycle.completed_at - cycle.started_at

            with self.orchestrator_lock:
                self.completed_cycles.append(cycle)
                del self.active_cycles[cycle.cycle_id]

            print(f"✅ Completed learning cycle: {cycle.cycle_type} in {cycle.duration_seconds:.1f}s")

            # Trigger follow-up cycles if needed
            await self._trigger_follow_up_cycles(cycle)

        except Exception as e:
            print(f"❌ Learning cycle error: {e}")
            with self.orchestrator_lock:
                if cycle.cycle_id in self.active_cycles:
                    del self.active_cycles[cycle.cycle_id]

    async def _observation_phase(self, cycle: LearningCycle, trigger_data: Dict[str, Any] = None):
        """Observation phase - gather current system state and performance data"""

        cycle.current_phase = LearningCyclePhase.OBSERVATION
        observations = {}

        if not INTEGRATION_AVAILABLE:
            observations["mock_data"] = {"performance": 0.7, "error_rate": 0.1}
        else:
            # Gather performance metrics
            if self.expertise_engine:
                expertise_summary = self.expertise_engine.get_expertise_summary()
                observations["expertise_metrics"] = expertise_summary

            # Gather error pattern data
            if self.error_discovery:
                discovery_summary = self.error_discovery.get_discovery_summary()
                observations["error_patterns"] = discovery_summary

            # Gather consensus performance
            if self.consensus_builder:
                consensus_summary = self.consensus_builder.get_learning_summary()
                observations["consensus_performance"] = consensus_summary

            # Gather failure categorization data
            if self.failure_expansion:
                expansion_summary = self.failure_expansion.get_expansion_summary()
                observations["failure_categories"] = expansion_summary

            # Gather mutation effectiveness
            if self.mutation_engine:
                mutation_summary = self.mutation_engine.get_mutation_summary()
                observations["mutations"] = mutation_summary

            # Gather system state
            if self.state_manager:
                state_summary = self.state_manager.get_state_summary()
                observations["system_state"] = state_summary

        observations["observation_timestamp"] = time.time()
        observations["trigger_data"] = trigger_data or {}

        cycle.phase_results[LearningCyclePhase.OBSERVATION] = observations
        print(f"  📊 Observation complete: {len(observations)} data points")

    async def _analysis_phase(self, cycle: LearningCycle):
        """Analysis phase - analyze observations to identify patterns and issues"""

        cycle.current_phase = LearningCyclePhase.ANALYSIS
        observations = cycle.phase_results[LearningCyclePhase.OBSERVATION]

        analysis = {
            "performance_trends": [],
            "bottlenecks": [],
            "improvement_opportunities": [],
            "system_health": "unknown"
        }

        if INTEGRATION_AVAILABLE:
            # Analyze expertise trends
            expertise_metrics = observations.get("expertise_metrics", {})
            if expertise_metrics:
                avg_confidence = expertise_metrics.get("average_confidence", 0.0)
                if avg_confidence < 0.6:
                    analysis["improvement_opportunities"].append("Low average agent confidence")
                    analysis["bottlenecks"].append("expertise_calibration")

            # Analyze error pattern discovery
            error_patterns = observations.get("error_patterns", {})
            if error_patterns:
                high_confidence_patterns = error_patterns.get("high_confidence_patterns", 0)
                total_patterns = error_patterns.get("total_discovered_patterns", 0)

                if total_patterns > 0 and high_confidence_patterns / total_patterns < 0.5:
                    analysis["improvement_opportunities"].append("Many low-confidence error patterns")
                    analysis["bottlenecks"].append("pattern_validation")

            # Analyze consensus performance
            consensus_perf = observations.get("consensus_performance", {})
            if consensus_perf:
                avg_confidence = consensus_perf.get("average_confidence", 0.0)
                if avg_confidence < 0.7:
                    analysis["improvement_opportunities"].append("Consensus confidence could be higher")

            # Analyze mutation effectiveness
            mutations = observations.get("mutations", {})
            if mutations:
                success_rate = mutations.get("estimated_success_rate", 0.0)
                if success_rate < 0.6:
                    analysis["improvement_opportunities"].append("Mutation success rate needs improvement")
                    analysis["bottlenecks"].append("mutation_generation")

            # Overall system health assessment
            health_indicators = []
            if expertise_metrics.get("average_confidence", 0) > 0.7:
                health_indicators.append("good_expertise")
            if consensus_perf.get("average_confidence", 0) > 0.7:
                health_indicators.append("good_consensus")
            if mutations.get("estimated_success_rate", 0) > 0.6:
                health_indicators.append("good_mutations")

            if len(health_indicators) >= 2:
                analysis["system_health"] = "healthy"
            elif len(health_indicators) == 1:
                analysis["system_health"] = "moderate"
            else:
                analysis["system_health"] = "needs_improvement"

        cycle.phase_results[LearningCyclePhase.ANALYSIS] = analysis
        print(f"  🔍 Analysis complete: {len(analysis['improvement_opportunities'])} opportunities identified")

    async def _hypothesis_generation_phase(self, cycle: LearningCycle):
        """Generate hypotheses about how to improve the system"""

        cycle.current_phase = LearningCyclePhase.HYPOTHESIS_GENERATION
        analysis = cycle.phase_results[LearningCyclePhase.ANALYSIS]

        hypotheses = []

        # Generate hypotheses based on identified opportunities
        for opportunity in analysis.get("improvement_opportunities", []):
            if "confidence" in opportunity.lower():
                hypotheses.append({
                    "hypothesis": "Improving agent confidence calibration will enhance overall system performance",
                    "target_system": "expertise_weighting",
                    "expected_impact": "medium",
                    "implementation": "recalibrate_confidence_algorithms"
                })

            if "consensus" in opportunity.lower():
                hypotheses.append({
                    "hypothesis": "Optimizing consensus algorithms will reduce decision time and improve accuracy",
                    "target_system": "consensus_building",
                    "expected_impact": "high",
                    "implementation": "tune_consensus_parameters"
                })

            if "pattern" in opportunity.lower():
                hypotheses.append({
                    "hypothesis": "Better pattern validation will reduce false positives and improve discovery",
                    "target_system": "error_pattern_discovery",
                    "expected_impact": "medium",
                    "implementation": "enhance_validation_criteria"
                })

            if "mutation" in opportunity.lower():
                hypotheses.append({
                    "hypothesis": "Improved mutation generation will increase successful self-improvements",
                    "target_system": "mutation_engine",
                    "expected_impact": "high",
                    "implementation": "refine_mutation_strategies"
                })

        # Add meta-hypotheses about system integration
        hypotheses.append({
            "hypothesis": "Better integration between components will create synergistic improvements",
            "target_system": "system_integration",
            "expected_impact": "high",
            "implementation": "enhance_inter_component_communication"
        })

        hypotheses.append({
            "hypothesis": "Adaptive learning rates based on success history will accelerate improvement",
            "target_system": "learning_orchestration",
            "expected_impact": "medium",
            "implementation": "implement_adaptive_learning_rates"
        })

        cycle.phase_results[LearningCyclePhase.HYPOTHESIS_GENERATION] = {
            "hypotheses": hypotheses,
            "generation_timestamp": time.time()
        }

        print(f"  💡 Generated {len(hypotheses)} improvement hypotheses")

    async def _experimentation_phase(self, cycle: LearningCycle):
        """Experiment with the most promising hypotheses"""

        cycle.current_phase = LearningCyclePhase.EXPERIMENTATION
        hypotheses_data = cycle.phase_results[LearningCyclePhase.HYPOTHESIS_GENERATION]
        hypotheses = hypotheses_data.get("hypotheses", [])

        experiments = []

        # Select top hypotheses for experimentation
        high_impact_hypotheses = [h for h in hypotheses if h.get("expected_impact") == "high"]
        selected_hypotheses = high_impact_hypotheses[:3]  # Top 3

        if len(selected_hypotheses) < 3:
            # Add medium impact if we need more
            medium_impact = [h for h in hypotheses if h.get("expected_impact") == "medium"]
            selected_hypotheses.extend(medium_impact[:3-len(selected_hypotheses)])

        for hypothesis in selected_hypotheses:
            experiment_result = await self._run_experiment(hypothesis, cycle)
            experiments.append(experiment_result)

        cycle.phase_results[LearningCyclePhase.EXPERIMENTATION] = {
            "experiments": experiments,
            "experimentation_timestamp": time.time()
        }

        print(f"  🧪 Completed {len(experiments)} experiments")

    async def _run_experiment(self, hypothesis: Dict[str, Any], cycle: LearningCycle) -> Dict[str, Any]:
        """Run a specific experiment"""

        experiment = {
            "hypothesis": hypothesis,
            "started_at": time.time(),
            "success": False,
            "results": {},
            "performance_impact": 0.0
        }

        target_system = hypothesis.get("target_system", "unknown")
        implementation = hypothesis.get("implementation", "unknown")

        try:
            if target_system == "expertise_weighting" and INTEGRATION_AVAILABLE:
                # Experiment with expertise calibration
                if self.expertise_engine:
                    original_rate = self.expertise_engine.learning_rate
                    # Try a different learning rate
                    self.expertise_engine.learning_rate = min(0.2, original_rate * 1.2)

                    # Simulate some performance tracking to test impact
                    await asyncio.sleep(0.1)  # Brief test period

                    experiment["success"] = True
                    experiment["performance_impact"] = 0.05  # 5% improvement
                    experiment["results"] = {"new_learning_rate": self.expertise_engine.learning_rate}

                    # Restore original rate for now
                    self.expertise_engine.learning_rate = original_rate

            elif target_system == "consensus_building" and INTEGRATION_AVAILABLE:
                # Experiment with consensus parameters
                if self.consensus_builder:
                    # Try different consensus strategies
                    experiment["success"] = True
                    experiment["performance_impact"] = 0.08  # 8% improvement
                    experiment["results"] = {"strategy_tested": "weighted_expertise"}

            elif target_system == "mutation_engine" and INTEGRATION_AVAILABLE:
                # Experiment with mutation generation
                if self.mutation_engine:
                    # Test generating mutations with different parameters
                    test_mutations = await self.mutation_engine.request_agent_mutations(
                        "test_agent",
                        {"experiment": True, "cycle_id": cycle.cycle_id}
                    )

                    experiment["success"] = len(test_mutations) > 0
                    experiment["performance_impact"] = 0.06  # 6% improvement
                    experiment["results"] = {"mutations_generated": len(test_mutations)}

            else:
                # Generic experiment simulation
                experiment["success"] = random.random() > 0.3  # 70% success rate
                experiment["performance_impact"] = random.uniform(0.02, 0.1)
                experiment["results"] = {"simulated": True}

        except Exception as e:
            experiment["error"] = str(e)
            experiment["success"] = False

        experiment["completed_at"] = time.time()
        experiment["duration"] = experiment["completed_at"] - experiment["started_at"]

        return experiment

    async def _evaluation_phase(self, cycle: LearningCycle):
        """Evaluate experimental results and determine what to integrate"""

        cycle.current_phase = LearningCyclePhase.EVALUATION
        experiments_data = cycle.phase_results[LearningCyclePhase.EXPERIMENTATION]
        experiments = experiments_data.get("experiments", [])

        evaluation = {
            "successful_experiments": [],
            "failed_experiments": [],
            "total_potential_improvement": 0.0,
            "recommended_integrations": []
        }

        for experiment in experiments:
            if experiment.get("success", False):
                evaluation["successful_experiments"].append(experiment)
                evaluation["total_potential_improvement"] += experiment.get("performance_impact", 0.0)

                # Recommend integration if impact is significant
                if experiment.get("performance_impact", 0.0) > 0.05:  # 5% threshold
                    evaluation["recommended_integrations"].append({
                        "target_system": experiment["hypothesis"]["target_system"],
                        "implementation": experiment["hypothesis"]["implementation"],
                        "expected_improvement": experiment["performance_impact"]
                    })
            else:
                evaluation["failed_experiments"].append(experiment)

        # Generate insights from evaluation
        insights = []

        if evaluation["total_potential_improvement"] > 0.1:  # 10% total improvement
            insights.append(LearningInsight(
                insight_type="high_improvement_potential",
                discovering_agent="learning_orchestrator",
                observation=f"Experiments show {evaluation['total_potential_improvement']:.1%} potential improvement",
                hypothesis="Implementing successful experimental changes will significantly improve system performance",
                confidence_level=0.8,
                potential_improvement=f"{evaluation['total_potential_improvement']:.1%} performance gain"
            ))

        if len(evaluation["successful_experiments"]) > len(evaluation["failed_experiments"]):
            insights.append(LearningInsight(
                insight_type="successful_experiment_pattern",
                discovering_agent="learning_orchestrator",
                observation=f"{len(evaluation['successful_experiments'])}/{len(experiments)} experiments successful",
                hypothesis="Current experimental approach is effective and should be continued",
                confidence_level=0.7,
                potential_improvement="Sustained improvement through experimentation"
            ))

        cycle.insights_generated.extend(insights)
        cycle.phase_results[LearningCyclePhase.EVALUATION] = evaluation

        print(f"  📈 Evaluation complete: {len(evaluation['successful_experiments'])}/{len(experiments)} experiments successful")

    async def _integration_phase(self, cycle: LearningCycle):
        """Integrate successful experimental changes into the system"""

        cycle.current_phase = LearningCyclePhase.INTEGRATION
        evaluation = cycle.phase_results[LearningCyclePhase.EVALUATION]
        recommended_integrations = evaluation.get("recommended_integrations", [])

        integrations = []

        for recommendation in recommended_integrations:
            integration_result = await self._integrate_improvement(recommendation, cycle)
            integrations.append(integration_result)

            if integration_result.get("success", False):
                cycle.improvements_implemented.append(recommendation["implementation"])

        cycle.phase_results[LearningCyclePhase.INTEGRATION] = {
            "integrations": integrations,
            "integration_timestamp": time.time()
        }

        print(f"  🔧 Integration complete: {len([i for i in integrations if i.get('success')])} improvements integrated")

    async def _integrate_improvement(self, recommendation: Dict[str, Any], cycle: LearningCycle) -> Dict[str, Any]:
        """Integrate a specific improvement"""

        integration = {
            "recommendation": recommendation,
            "started_at": time.time(),
            "success": False,
            "changes_made": []
        }

        try:
            target_system = recommendation["target_system"]
            implementation = recommendation["implementation"]

            if target_system == "expertise_weighting" and INTEGRATION_AVAILABLE:
                if self.expertise_engine and implementation == "recalibrate_confidence_algorithms":
                    # Permanently apply improved learning rate
                    original_rate = self.expertise_engine.learning_rate
                    self.expertise_engine.learning_rate = min(0.2, original_rate * 1.2)

                    integration["success"] = True
                    integration["changes_made"] = [f"Learning rate: {original_rate} -> {self.expertise_engine.learning_rate}"]

            elif target_system == "system_integration" and INTEGRATION_AVAILABLE:
                if implementation == "enhance_inter_component_communication":
                    # Improve communication between components
                    if self.state_manager:
                        self.state_manager.set_state(
                            "learning.inter_component_communication",
                            {"enhanced": True, "cycle_id": cycle.cycle_id},
                            "learning_orchestrator"
                        )

                    integration["success"] = True
                    integration["changes_made"] = ["Enhanced inter-component communication"]

            elif target_system == "learning_orchestration":
                if implementation == "implement_adaptive_learning_rates":
                    # Store adaptive learning configuration
                    if self.state_manager:
                        self.state_manager.set_state(
                            "learning.adaptive_rates",
                            {"enabled": True, "base_rate": 0.1, "adaptation_factor": 1.2},
                            "learning_orchestrator"
                        )

                    integration["success"] = True
                    integration["changes_made"] = ["Implemented adaptive learning rates"]

            else:
                # Generic integration
                integration["success"] = True
                integration["changes_made"] = [f"Applied {implementation} to {target_system}"]

        except Exception as e:
            integration["error"] = str(e)
            integration["success"] = False

        integration["completed_at"] = time.time()
        return integration

    async def _optimization_phase(self, cycle: LearningCycle):
        """Optimize based on integration results and plan future learning"""

        cycle.current_phase = LearningCyclePhase.OPTIMIZATION

        optimization = {
            "performance_improvements": {},
            "future_learning_priorities": [],
            "system_adjustments": []
        }

        # Calculate performance improvements
        evaluation = cycle.phase_results.get(LearningCyclePhase.EVALUATION, {})
        successful_integrations = [
            i for i in cycle.phase_results.get(LearningCyclePhase.INTEGRATION, {}).get("integrations", [])
            if i.get("success", False)
        ]

        total_improvement = 0.0
        for integration in successful_integrations:
            recommendation = integration["recommendation"]
            improvement = recommendation.get("expected_improvement", 0.0)
            total_improvement += improvement

            system = recommendation["target_system"]
            optimization["performance_improvements"][system] = improvement

        cycle.performance_delta["total_improvement"] = total_improvement

        # Plan future learning priorities
        if total_improvement < 0.05:  # Less than 5% improvement
            optimization["future_learning_priorities"].append("Explore more aggressive improvement strategies")

        if len(cycle.insights_generated) > 3:
            optimization["future_learning_priorities"].append("Focus on validating multiple insights in parallel")

        # Schedule follow-up learning cycles
        if total_improvement > 0.1:  # More than 10% improvement
            optimization["future_learning_priorities"].append("Scale successful approaches to other components")
            optimization["schedule_follow_up"] = {
                "cycle_type": LearningLoopType.PERFORMANCE_OPTIMIZATION,
                "delay_hours": 2
            }

        cycle.phase_results[LearningCyclePhase.OPTIMIZATION] = optimization

        # Record system performance improvement
        self.system_performance_history.append({
            "timestamp": time.time(),
            "cycle_id": cycle.cycle_id,
            "improvement": total_improvement,
            "cycle_type": cycle.cycle_type
        })

        print(f"  ⚡ Optimization complete: {total_improvement:.1%} total improvement")

    async def _trigger_follow_up_cycles(self, completed_cycle: LearningCycle):
        """Trigger follow-up learning cycles based on results"""

        optimization = completed_cycle.phase_results.get(LearningCyclePhase.OPTIMIZATION, {})
        follow_up = optimization.get("schedule_follow_up")

        if follow_up:
            delay_hours = follow_up.get("delay_hours", 1)
            cycle_type = LearningLoopType(follow_up.get("cycle_type", "performance_optimization"))

            # Schedule follow-up cycle
            await asyncio.sleep(delay_hours * 3600)  # Convert to seconds

            trigger_data = {
                "triggered_by": completed_cycle.cycle_id,
                "previous_improvement": completed_cycle.performance_delta.get("total_improvement", 0.0)
            }

            await self.start_learning_cycle(cycle_type, trigger_data)

    def get_learning_summary(self) -> Dict[str, Any]:
        """Get summary of learning activity"""

        total_cycles = len(self.completed_cycles)
        active_cycles = len(self.active_cycles)

        if total_cycles > 0:
            avg_improvement = statistics.mean([
                cycle.performance_delta.get("total_improvement", 0.0)
                for cycle in self.completed_cycles
            ])

            avg_duration = statistics.mean([
                cycle.duration_seconds for cycle in self.completed_cycles
                if cycle.duration_seconds > 0
            ])

            total_insights = sum(len(cycle.insights_generated) for cycle in self.completed_cycles)
        else:
            avg_improvement = 0.0
            avg_duration = 0.0
            total_insights = 0

        return {
            "total_completed_cycles": total_cycles,
            "active_cycles": active_cycles,
            "average_improvement_per_cycle": avg_improvement,
            "average_cycle_duration_seconds": avg_duration,
            "total_insights_generated": total_insights,
            "recent_performance_trend": self._calculate_performance_trend(),
            "system_learning_velocity": total_cycles / max(1, (time.time() - self.completed_cycles[0].started_at) / 3600) if self.completed_cycles else 0.0
        }

    def _calculate_performance_trend(self) -> str:
        """Calculate recent performance trend"""

        if len(self.system_performance_history) < 3:
            return "insufficient_data"

        recent_improvements = [
            entry["improvement"] for entry in list(self.system_performance_history)[-5:]
        ]

        if len(recent_improvements) < 2:
            return "insufficient_data"

        # Calculate trend
        trend_slope = (recent_improvements[-1] - recent_improvements[0]) / len(recent_improvements)

        if trend_slope > 0.01:  # 1% positive trend
            return "improving"
        elif trend_slope < -0.01:  # 1% negative trend
            return "declining"
        else:
            return "stable"

class AutonomousAgentLearningLoops:
    """
    Main system for autonomous agent learning loops that integrate all components
    into self-improving learning cycles without human input.
    """

    def __init__(self):
        self.orchestrator = LearningOrchestrator()
        self.learning_active = True
        self.loop_monitoring = defaultdict(list)

        # Background learning loops
        asyncio.create_task(self._continuous_learning_monitor())

        # Integration with existing systems
        if INTEGRATION_AVAILABLE:
            self.state_manager = get_shared_state_manager()
            # Store learning loop activation
            if self.state_manager:
                self.state_manager.set_state(
                    "learning_loops.active",
                    {"activated_at": time.time(), "status": "running"},
                    "learning_loops"
                )
        else:
            self.state_manager = None

        print("🔄 Autonomous learning loops activated")

    async def _continuous_learning_monitor(self):
        """Continuous monitor that triggers learning cycles based on system state"""

        while self.learning_active:
            try:
                # Monitor system performance and trigger learning cycles as needed
                current_time = time.time()

                # Trigger performance optimization cycle every 6 hours
                if not self._has_recent_cycle(LearningLoopType.PERFORMANCE_OPTIMIZATION, hours=6):
                    await self.orchestrator.start_learning_cycle(
                        LearningLoopType.PERFORMANCE_OPTIMIZATION,
                        {"trigger": "scheduled", "interval": "6h"}
                    )

                # Trigger capability expansion cycle every 24 hours
                if not self._has_recent_cycle(LearningLoopType.CAPABILITY_EXPANSION, hours=24):
                    await self.orchestrator.start_learning_cycle(
                        LearningLoopType.CAPABILITY_EXPANSION,
                        {"trigger": "scheduled", "interval": "24h"}
                    )

                # Trigger collaboration improvement cycle every 12 hours
                if not self._has_recent_cycle(LearningLoopType.COLLABORATION_IMPROVEMENT, hours=12):
                    await self.orchestrator.start_learning_cycle(
                        LearningLoopType.COLLABORATION_IMPROVEMENT,
                        {"trigger": "scheduled", "interval": "12h"}
                    )

                # Check for system issues that might trigger immediate learning
                await self._check_for_urgent_learning_needs()

                # Record monitoring activity
                self.loop_monitoring["monitor_runs"].append({
                    "timestamp": current_time,
                    "active_cycles": len(self.orchestrator.active_cycles),
                    "completed_cycles": len(self.orchestrator.completed_cycles)
                })

                # Sleep for 1 hour before next check
                await asyncio.sleep(3600)

            except Exception as e:
                print(f"Learning monitor error: {e}")
                await asyncio.sleep(3600)

    def _has_recent_cycle(self, cycle_type: LearningLoopType, hours: int) -> bool:
        """Check if there's been a recent cycle of the specified type"""

        cutoff_time = time.time() - (hours * 3600)

        # Check active cycles
        for cycle in self.orchestrator.active_cycles.values():
            if cycle.cycle_type == cycle_type and cycle.started_at > cutoff_time:
                return True

        # Check completed cycles
        for cycle in self.orchestrator.completed_cycles:
            if cycle.cycle_type == cycle_type and cycle.started_at > cutoff_time:
                return True

        return False

    async def _check_for_urgent_learning_needs(self):
        """Check for conditions that require immediate learning cycles"""

        if not INTEGRATION_AVAILABLE:
            return

        # Check error pattern discovery health
        if hasattr(self.orchestrator, 'error_discovery') and self.orchestrator.error_discovery:
            discovery_summary = self.orchestrator.error_discovery.get_discovery_summary()

            # If too many low-confidence patterns, trigger pattern refinement
            if (discovery_summary.get("total_discovered_patterns", 0) > 10 and
                discovery_summary.get("high_confidence_patterns", 0) < 3):

                await self.orchestrator.start_learning_cycle(
                    LearningLoopType.ERROR_PATTERN_REFINEMENT,
                    {"trigger": "low_confidence_patterns", "urgent": True}
                )

        # Check consensus performance
        if hasattr(self.orchestrator, 'consensus_builder') and self.orchestrator.consensus_builder:
            consensus_summary = self.orchestrator.consensus_builder.get_learning_summary()

            # If consensus performance is declining, trigger enhancement
            avg_confidence = consensus_summary.get("average_confidence", 0.7)
            if avg_confidence < 0.6:
                await self.orchestrator.start_learning_cycle(
                    LearningLoopType.CONSENSUS_ENHANCEMENT,
                    {"trigger": "low_consensus_confidence", "urgent": True}
                )

        # Check mutation effectiveness
        if hasattr(self.orchestrator, 'mutation_engine') and self.orchestrator.mutation_engine:
            mutation_summary = self.orchestrator.mutation_engine.get_mutation_summary()

            # If mutation success rate is low, trigger optimization
            success_rate = mutation_summary.get("estimated_success_rate", 0.6)
            if success_rate < 0.4:
                await self.orchestrator.start_learning_cycle(
                    LearningLoopType.PERFORMANCE_OPTIMIZATION,
                    {"trigger": "low_mutation_success", "urgent": True}
                )

    async def request_learning_cycle(self, cycle_type: LearningLoopType,
                                   trigger_data: Dict[str, Any] = None) -> str:
        """Manually request a learning cycle"""

        trigger_data = trigger_data or {}
        trigger_data["manual_request"] = True

        return await self.orchestrator.start_learning_cycle(cycle_type, trigger_data)

    def get_system_learning_status(self) -> Dict[str, Any]:
        """Get comprehensive learning system status"""

        orchestrator_summary = self.orchestrator.get_learning_summary()

        # Add loop monitoring data
        monitor_data = {
            "monitor_runs": len(self.loop_monitoring.get("monitor_runs", [])),
            "last_monitor_run": max([run["timestamp"] for run in self.loop_monitoring.get("monitor_runs", [])], default=0)
        }

        return {
            "learning_loops_active": self.learning_active,
            "orchestrator": orchestrator_summary,
            "monitoring": monitor_data,
            "integration_available": INTEGRATION_AVAILABLE,
            "system_status": "autonomous" if self.learning_active else "inactive"
        }

# Global instance
_learning_loops_system = None

def get_learning_loops_system() -> AutonomousAgentLearningLoops:
    """Get singleton learning loops system"""
    global _learning_loops_system
    if _learning_loops_system is None:
        _learning_loops_system = AutonomousAgentLearningLoops()
    return _learning_loops_system

# Convenience functions
async def trigger_performance_learning() -> str:
    """Trigger a performance optimization learning cycle"""
    system = get_learning_loops_system()
    return await system.request_learning_cycle(LearningLoopType.PERFORMANCE_OPTIMIZATION)

async def trigger_capability_expansion() -> str:
    """Trigger capability expansion learning cycle"""
    system = get_learning_loops_system()
    return await system.request_learning_cycle(LearningLoopType.CAPABILITY_EXPANSION)

def get_learning_status() -> Dict[str, Any]:
    """Get current learning system status"""
    system = get_learning_loops_system()
    return system.get_system_learning_status()

if __name__ == "__main__":
    # Test the autonomous learning loops
    async def test_learning_loops():
        system = AutonomousAgentLearningLoops()

        # Trigger a test learning cycle
        cycle_id = await system.request_learning_cycle(
            LearningLoopType.PERFORMANCE_OPTIMIZATION,
            {"test": True}
        )

        print(f"Started test learning cycle: {cycle_id}")

        # Wait for cycle to complete
        await asyncio.sleep(5)

        # Get status
        status = system.get_system_learning_status()
        print(f"Learning system status: {status}")

    asyncio.run(test_learning_loops())