#!/usr/bin/env python3

import asyncio
import logging
from typing import Dict, List, Any, Optional, Callable, Union, Set, Tuple
from dataclasses import dataclass, field
from enum import Enum, auto
from collections import defaultdict, deque
import json
import time
import uuid
import random
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
import heapq
from pathlib import Path

# Integration availability checks
try:
    from universal_execution_pipeline import (
        UniversalExecutionPipeline, AgentCapability, AgentCombination,
        PipelineStage, AgentAssignment, PipelineExecution
    )
    PIPELINE_AVAILABLE = True
except ImportError:
    PIPELINE_AVAILABLE = False

try:
    from flexible_agent_registry import FlexibleAgentRegistry
    REGISTRY_AVAILABLE = True
except ImportError:
    REGISTRY_AVAILABLE = False

try:
    from adaptive_quota_management import AdaptiveQuotaManager
    QUOTA_AVAILABLE = True
except ImportError:
    QUOTA_AVAILABLE = False

try:
    from emergent_agent_consensus import EmergentAgentConsensusSystem
    CONSENSUS_AVAILABLE = True
except ImportError:
    CONSENSUS_AVAILABLE = False

try:
    from autonomous_escalation_system import AutonomousEscalationSystem
    ESCALATION_AVAILABLE = True
except ImportError:
    ESCALATION_AVAILABLE = False

logger = logging.getLogger(__name__)

class FallbackStrategyType(Enum):
    """Types of fallback strategies."""
    AGENT_SUBSTITUTION = auto()
    CAPABILITY_DECOMPOSITION = auto()
    WORKLOAD_REDISTRIBUTION = auto()
    GRACEFUL_DEGRADATION = auto()
    EMERGENCY_SCALING = auto()
    HYBRID_APPROACH = auto()
    LEARNING_ADAPTATION = auto()

class AgentAvailabilityStatus(Enum):
    """Agent availability status."""
    AVAILABLE = auto()
    BUSY = auto()
    OVERLOADED = auto()
    TEMPORARILY_UNAVAILABLE = auto()
    PERMANENTLY_UNAVAILABLE = auto()
    UNKNOWN = auto()

class FallbackTrigger(Enum):
    """Triggers that activate fallback strategies."""
    AGENT_TIMEOUT = auto()
    AGENT_ERROR = auto()
    RESOURCE_EXHAUSTION = auto()
    QUOTA_EXCEEDED = auto()
    CONSENSUS_FAILURE = auto()
    PIPELINE_STALL = auto()
    PERFORMANCE_DEGRADATION = auto()

@dataclass
class AgentStatus:
    """Current status of an agent."""
    agent_id: str
    status: AgentAvailabilityStatus
    last_response_time: float
    error_count: int
    success_rate: float
    resource_usage: Dict[str, float]
    capabilities: List[str]
    last_check_time: float
    unavailable_reason: Optional[str] = None
    estimated_recovery_time: Optional[float] = None

@dataclass
class FallbackStrategy:
    """Definition of a fallback strategy."""
    strategy_id: str
    strategy_type: FallbackStrategyType
    trigger_conditions: List[FallbackTrigger]
    applicable_scenarios: List[str]
    effectiveness_score: float
    resource_cost: float
    implementation_function: Callable
    learning_enabled: bool = True
    usage_count: int = 0
    success_count: int = 0

@dataclass
class FallbackExecution:
    """Record of a fallback strategy execution."""
    execution_id: str
    strategy_id: str
    trigger_reason: FallbackTrigger
    affected_agents: List[str]
    start_time: float
    end_time: Optional[float] = None
    success: bool = False
    performance_impact: Dict[str, float] = field(default_factory=dict)
    lessons_learned: List[str] = field(default_factory=list)
    alternative_strategies_tried: List[str] = field(default_factory=list)

@dataclass
class AgentSubstitution:
    """Agent substitution mapping."""
    original_agent: str
    substitute_agent: str
    capability_match_score: float
    performance_ratio: float
    compatibility_issues: List[str] = field(default_factory=list)

class AgentAvailabilityMonitor:
    """Monitors agent availability and status."""

    def __init__(self):
        self.agent_statuses = {}
        self.monitoring_active = False
        self.check_interval = 5.0
        self.timeout_threshold = 10.0
        self.error_threshold = 5
        self.monitoring_tasks = {}

    async def start_monitoring(self, agents: List[str]):
        """Start monitoring agent availability."""
        self.monitoring_active = True

        for agent_id in agents:
            if agent_id not in self.agent_statuses:
                self.agent_statuses[agent_id] = AgentStatus(
                    agent_id=agent_id,
                    status=AgentAvailabilityStatus.UNKNOWN,
                    last_response_time=0.0,
                    error_count=0,
                    success_rate=1.0,
                    resource_usage={},
                    capabilities=[],
                    last_check_time=time.time()
                )

            # Start monitoring task for each agent
            self.monitoring_tasks[agent_id] = asyncio.create_task(
                self._monitor_agent(agent_id)
            )

        logger.info(f"Started monitoring {len(agents)} agents")

    async def stop_monitoring(self):
        """Stop monitoring all agents."""
        self.monitoring_active = False

        for task in self.monitoring_tasks.values():
            task.cancel()

        await asyncio.gather(*self.monitoring_tasks.values(), return_exceptions=True)
        self.monitoring_tasks.clear()

    async def _monitor_agent(self, agent_id: str):
        """Monitor a specific agent."""
        while self.monitoring_active:
            try:
                await self._check_agent_availability(agent_id)
                await asyncio.sleep(self.check_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error monitoring agent {agent_id}: {e}")
                await asyncio.sleep(self.check_interval)

    async def _check_agent_availability(self, agent_id: str):
        """Check if an agent is available."""
        status = self.agent_statuses[agent_id]
        current_time = time.time()

        try:
            # Simulate agent availability check
            # In real implementation, this would ping the agent
            response_time = await self._ping_agent(agent_id)

            status.last_response_time = response_time
            status.last_check_time = current_time

            # Determine status based on response
            if response_time < self.timeout_threshold:
                if status.error_count > self.error_threshold:
                    status.status = AgentAvailabilityStatus.OVERLOADED
                else:
                    status.status = AgentAvailabilityStatus.AVAILABLE

                # Reset error count on successful response
                if response_time < 1.0:
                    status.error_count = max(0, status.error_count - 1)
            else:
                status.error_count += 1
                if status.error_count > self.error_threshold:
                    status.status = AgentAvailabilityStatus.TEMPORARILY_UNAVAILABLE
                    status.unavailable_reason = "High error rate"
                else:
                    status.status = AgentAvailabilityStatus.BUSY

            # Update success rate
            self._update_success_rate(status)

        except Exception as e:
            status.error_count += 1
            status.last_check_time = current_time

            if status.error_count > self.error_threshold * 2:
                status.status = AgentAvailabilityStatus.PERMANENTLY_UNAVAILABLE
                status.unavailable_reason = str(e)
            else:
                status.status = AgentAvailabilityStatus.TEMPORARILY_UNAVAILABLE
                status.unavailable_reason = str(e)

    async def _ping_agent(self, agent_id: str) -> float:
        """Ping agent to check availability (simulated)."""
        # Simulate variable response times and occasional failures
        await asyncio.sleep(random.uniform(0.1, 2.0))

        # Simulate occasional failures
        if random.random() < 0.1:
            raise Exception(f"Agent {agent_id} not responding")

        return random.uniform(0.1, 1.5)

    def _update_success_rate(self, status: AgentStatus):
        """Update agent success rate based on recent performance."""
        # Simple exponential moving average
        alpha = 0.1
        success = 1.0 if status.status == AgentAvailabilityStatus.AVAILABLE else 0.0
        status.success_rate = alpha * success + (1 - alpha) * status.success_rate

    def get_unavailable_agents(self) -> List[str]:
        """Get list of currently unavailable agents."""
        unavailable = []
        for agent_id, status in self.agent_statuses.items():
            if status.status in [
                AgentAvailabilityStatus.TEMPORARILY_UNAVAILABLE,
                AgentAvailabilityStatus.PERMANENTLY_UNAVAILABLE,
                AgentAvailabilityStatus.OVERLOADED
            ]:
                unavailable.append(agent_id)
        return unavailable

    def get_agent_status(self, agent_id: str) -> Optional[AgentStatus]:
        """Get status of specific agent."""
        return self.agent_statuses.get(agent_id)

    def get_all_statuses(self) -> Dict[str, AgentStatus]:
        """Get all agent statuses."""
        return self.agent_statuses.copy()

class CapabilityMapper:
    """Maps agent capabilities for substitution strategies."""

    def __init__(self):
        self.capability_graph = defaultdict(set)
        self.agent_capabilities = {}
        self.substitution_cache = {}

    def register_agent_capabilities(self, agent_id: str, capabilities: List[str]):
        """Register capabilities for an agent."""
        self.agent_capabilities[agent_id] = set(capabilities)

        # Build capability graph
        for capability in capabilities:
            self.capability_graph[capability].add(agent_id)

    def find_substitutes(self, unavailable_agent: str,
                        required_capabilities: List[str]) -> List[AgentSubstitution]:
        """Find substitute agents for an unavailable agent."""
        cache_key = f"{unavailable_agent}_{sorted(required_capabilities)}"
        if cache_key in self.substitution_cache:
            return self.substitution_cache[cache_key]

        substitutes = []
        unavailable_caps = self.agent_capabilities.get(unavailable_agent, set())

        # Find agents that can handle required capabilities
        candidate_agents = set()
        for capability in required_capabilities:
            candidate_agents.update(self.capability_graph.get(capability, set()))

        # Remove the unavailable agent itself
        candidate_agents.discard(unavailable_agent)

        for candidate in candidate_agents:
            candidate_caps = self.agent_capabilities[candidate]

            # Calculate capability match score
            match_score = len(set(required_capabilities) & candidate_caps) / len(required_capabilities)

            if match_score > 0.5:  # Minimum threshold
                # Calculate performance ratio (simplified)
                performance_ratio = match_score * 0.9  # Assume some performance loss

                # Check for compatibility issues
                compatibility_issues = []
                missing_caps = set(required_capabilities) - candidate_caps
                if missing_caps:
                    compatibility_issues.append(f"Missing capabilities: {list(missing_caps)}")

                substitution = AgentSubstitution(
                    original_agent=unavailable_agent,
                    substitute_agent=candidate,
                    capability_match_score=match_score,
                    performance_ratio=performance_ratio,
                    compatibility_issues=compatibility_issues
                )
                substitutes.append(substitution)

        # Sort by match score
        substitutes.sort(key=lambda x: x.capability_match_score, reverse=True)

        self.substitution_cache[cache_key] = substitutes
        return substitutes

    def decompose_capabilities(self, complex_capability: str) -> List[str]:
        """Decompose complex capabilities into simpler ones."""
        # Simple decomposition rules (in real implementation, this would be more sophisticated)
        decomposition_rules = {
            'data_analysis': ['data_processing', 'statistical_analysis', 'visualization'],
            'machine_learning': ['data_preprocessing', 'model_training', 'model_evaluation'],
            'natural_language_processing': ['tokenization', 'parsing', 'sentiment_analysis'],
            'image_processing': ['image_loading', 'filtering', 'feature_extraction']
        }

        return decomposition_rules.get(complex_capability, [complex_capability])

class WorkloadDistributor:
    """Distributes workload when agents become unavailable."""

    def __init__(self):
        self.current_workloads = defaultdict(float)
        self.agent_capacities = {}
        self.redistribution_history = []

    def set_agent_capacity(self, agent_id: str, capacity: float):
        """Set capacity for an agent."""
        self.agent_capacities[agent_id] = capacity

    def get_current_load(self, agent_id: str) -> float:
        """Get current workload for an agent."""
        return self.current_workloads[agent_id]

    def redistribute_workload(self, failed_agent: str,
                            available_agents: List[str],
                            workload_amount: float) -> Dict[str, float]:
        """Redistribute workload from failed agent to available agents."""
        if not available_agents:
            return {}

        redistribution = {}

        # Calculate available capacity for each agent
        agent_capacities = []
        for agent_id in available_agents:
            capacity = self.agent_capacities.get(agent_id, 1.0)
            current_load = self.current_workloads[agent_id]
            available_capacity = max(0.0, capacity - current_load)
            agent_capacities.append((agent_id, available_capacity))

        # Sort by available capacity
        agent_capacities.sort(key=lambda x: x[1], reverse=True)

        total_available_capacity = sum(capacity for _, capacity in agent_capacities)

        if total_available_capacity > 0:
            # Distribute proportionally to available capacity
            remaining_workload = workload_amount

            for agent_id, available_capacity in agent_capacities:
                if remaining_workload <= 0:
                    break

                # Calculate proportion of workload for this agent
                proportion = available_capacity / total_available_capacity
                assigned_workload = min(remaining_workload, workload_amount * proportion)

                redistribution[agent_id] = assigned_workload
                self.current_workloads[agent_id] += assigned_workload
                remaining_workload -= assigned_workload

        # Record redistribution
        self.redistribution_history.append({
            'timestamp': time.time(),
            'failed_agent': failed_agent,
            'workload_amount': workload_amount,
            'redistribution': redistribution,
            'remaining_workload': remaining_workload
        })

        # Remove workload from failed agent
        self.current_workloads[failed_agent] = 0.0

        return redistribution

    def rebalance_workload(self, agent_statuses: Dict[str, AgentStatus]) -> Dict[str, float]:
        """Rebalance workload based on current agent statuses."""
        rebalancing = {}

        # Find overloaded and underloaded agents
        overloaded_agents = []
        underloaded_agents = []

        for agent_id, status in agent_statuses.items():
            if status.status == AgentAvailabilityStatus.AVAILABLE:
                current_load = self.current_workloads[agent_id]
                capacity = self.agent_capacities.get(agent_id, 1.0)

                if current_load > capacity * 0.8:  # 80% threshold
                    overloaded_agents.append((agent_id, current_load - capacity * 0.7))
                elif current_load < capacity * 0.5:  # 50% threshold
                    underloaded_agents.append((agent_id, capacity * 0.7 - current_load))

        # Transfer load from overloaded to underloaded agents
        for overloaded_agent, excess_load in overloaded_agents:
            remaining_load = excess_load

            for underloaded_agent, available_capacity in underloaded_agents:
                if remaining_load <= 0:
                    break

                transfer_amount = min(remaining_load, available_capacity)

                # Update workloads
                self.current_workloads[overloaded_agent] -= transfer_amount
                self.current_workloads[underloaded_agent] += transfer_amount

                # Record rebalancing
                rebalancing[f"{overloaded_agent}_to_{underloaded_agent}"] = transfer_amount

                remaining_load -= transfer_amount

        return rebalancing

class DynamicFallbackStrategies:
    """Main system for implementing dynamic fallback strategies."""

    def __init__(self):
        self.availability_monitor = AgentAvailabilityMonitor()
        self.capability_mapper = CapabilityMapper()
        self.workload_distributor = WorkloadDistributor()

        self.strategies = {}
        self.fallback_executions = []
        self.learning_data = defaultdict(list)

        # Integration components
        self.pipeline = None
        self.registry = None
        self.quota_manager = None
        self.consensus_system = None
        self.escalation_system = None

        self._initialize_integrations()
        self._initialize_strategies()

    def _initialize_integrations(self):
        """Initialize integration with other systems."""
        if PIPELINE_AVAILABLE:
            try:
                self.pipeline = UniversalExecutionPipeline()
                logger.info("Pipeline integration initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize pipeline: {e}")

        if REGISTRY_AVAILABLE:
            try:
                self.registry = FlexibleAgentRegistry()
                logger.info("Registry integration initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize registry: {e}")

        if QUOTA_AVAILABLE:
            try:
                self.quota_manager = AdaptiveQuotaManager()
                logger.info("Quota management integration initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize quota manager: {e}")

        if CONSENSUS_AVAILABLE:
            try:
                self.consensus_system = EmergentAgentConsensusSystem()
                logger.info("Consensus system integration initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize consensus system: {e}")

        if ESCALATION_AVAILABLE:
            try:
                self.escalation_system = AutonomousEscalationSystem()
                logger.info("Escalation system integration initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize escalation system: {e}")

    def _initialize_strategies(self):
        """Initialize available fallback strategies."""
        self.strategies = {
            'agent_substitution': FallbackStrategy(
                strategy_id='agent_substitution',
                strategy_type=FallbackStrategyType.AGENT_SUBSTITUTION,
                trigger_conditions=[FallbackTrigger.AGENT_TIMEOUT, FallbackTrigger.AGENT_ERROR],
                applicable_scenarios=['single_agent_failure', 'multiple_agent_failure'],
                effectiveness_score=0.8,
                resource_cost=0.2,
                implementation_function=self._execute_agent_substitution
            ),
            'capability_decomposition': FallbackStrategy(
                strategy_id='capability_decomposition',
                strategy_type=FallbackStrategyType.CAPABILITY_DECOMPOSITION,
                trigger_conditions=[FallbackTrigger.AGENT_TIMEOUT, FallbackTrigger.CONSENSUS_FAILURE],
                applicable_scenarios=['complex_capability_failure', 'specialized_agent_unavailable'],
                effectiveness_score=0.7,
                resource_cost=0.4,
                implementation_function=self._execute_capability_decomposition
            ),
            'workload_redistribution': FallbackStrategy(
                strategy_id='workload_redistribution',
                strategy_type=FallbackStrategyType.WORKLOAD_REDISTRIBUTION,
                trigger_conditions=[FallbackTrigger.RESOURCE_EXHAUSTION, FallbackTrigger.PERFORMANCE_DEGRADATION],
                applicable_scenarios=['overload_situation', 'capacity_imbalance'],
                effectiveness_score=0.9,
                resource_cost=0.1,
                implementation_function=self._execute_workload_redistribution
            ),
            'graceful_degradation': FallbackStrategy(
                strategy_id='graceful_degradation',
                strategy_type=FallbackStrategyType.GRACEFUL_DEGRADATION,
                trigger_conditions=[FallbackTrigger.QUOTA_EXCEEDED, FallbackTrigger.PIPELINE_STALL],
                applicable_scenarios=['resource_constraints', 'system_limitations'],
                effectiveness_score=0.6,
                resource_cost=0.05,
                implementation_function=self._execute_graceful_degradation
            ),
            'emergency_scaling': FallbackStrategy(
                strategy_id='emergency_scaling',
                strategy_type=FallbackStrategyType.EMERGENCY_SCALING,
                trigger_conditions=[FallbackTrigger.PERFORMANCE_DEGRADATION, FallbackTrigger.RESOURCE_EXHAUSTION],
                applicable_scenarios=['critical_workload', 'system_emergency'],
                effectiveness_score=0.85,
                resource_cost=0.8,
                implementation_function=self._execute_emergency_scaling
            ),
            'hybrid_approach': FallbackStrategy(
                strategy_id='hybrid_approach',
                strategy_type=FallbackStrategyType.HYBRID_APPROACH,
                trigger_conditions=[FallbackTrigger.CONSENSUS_FAILURE, FallbackTrigger.PIPELINE_STALL],
                applicable_scenarios=['complex_failure_scenarios', 'multi_system_failure'],
                effectiveness_score=0.75,
                resource_cost=0.5,
                implementation_function=self._execute_hybrid_approach
            ),
            'learning_adaptation': FallbackStrategy(
                strategy_id='learning_adaptation',
                strategy_type=FallbackStrategyType.LEARNING_ADAPTATION,
                trigger_conditions=[FallbackTrigger.PERFORMANCE_DEGRADATION],
                applicable_scenarios=['recurring_failures', 'pattern_optimization'],
                effectiveness_score=0.9,
                resource_cost=0.3,
                implementation_function=self._execute_learning_adaptation
            )
        }

    async def register_agents(self, agents_with_capabilities: Dict[str, List[str]]):
        """Register agents and their capabilities."""
        agent_ids = list(agents_with_capabilities.keys())

        # Start availability monitoring
        await self.availability_monitor.start_monitoring(agent_ids)

        # Register capabilities
        for agent_id, capabilities in agents_with_capabilities.items():
            self.capability_mapper.register_agent_capabilities(agent_id, capabilities)
            # Set default capacity
            self.workload_distributor.set_agent_capacity(agent_id, 1.0)

        logger.info(f"Registered {len(agent_ids)} agents with fallback system")

    async def detect_and_handle_failures(self) -> List[FallbackExecution]:
        """Detect failures and execute appropriate fallback strategies."""
        executions = []

        # Get current agent statuses
        agent_statuses = self.availability_monitor.get_all_statuses()
        unavailable_agents = self.availability_monitor.get_unavailable_agents()

        if not unavailable_agents:
            return executions

        logger.warning(f"Detected {len(unavailable_agents)} unavailable agents: {unavailable_agents}")

        # Group by failure type
        failure_groups = self._group_failures_by_type(agent_statuses, unavailable_agents)

        for failure_type, affected_agents in failure_groups.items():
            # Select appropriate strategy
            strategy = self._select_strategy(failure_type, affected_agents, agent_statuses)

            if strategy:
                # Execute fallback strategy
                execution = await self._execute_fallback_strategy(
                    strategy, failure_type, affected_agents, agent_statuses
                )
                executions.append(execution)

        return executions

    def _group_failures_by_type(self, agent_statuses: Dict[str, AgentStatus],
                               unavailable_agents: List[str]) -> Dict[FallbackTrigger, List[str]]:
        """Group failures by their type."""
        failure_groups = defaultdict(list)

        for agent_id in unavailable_agents:
            status = agent_statuses[agent_id]

            # Determine failure type based on status
            if status.status == AgentAvailabilityStatus.TEMPORARILY_UNAVAILABLE:
                if 'timeout' in status.unavailable_reason.lower():
                    failure_groups[FallbackTrigger.AGENT_TIMEOUT].append(agent_id)
                else:
                    failure_groups[FallbackTrigger.AGENT_ERROR].append(agent_id)
            elif status.status == AgentAvailabilityStatus.OVERLOADED:
                failure_groups[FallbackTrigger.RESOURCE_EXHAUSTION].append(agent_id)
            elif status.status == AgentAvailabilityStatus.PERMANENTLY_UNAVAILABLE:
                failure_groups[FallbackTrigger.AGENT_ERROR].append(agent_id)

        return failure_groups

    def _select_strategy(self, trigger: FallbackTrigger,
                        affected_agents: List[str],
                        agent_statuses: Dict[str, AgentStatus]) -> Optional[FallbackStrategy]:
        """Select the best fallback strategy for the given situation."""
        applicable_strategies = []

        for strategy in self.strategies.values():
            if trigger in strategy.trigger_conditions:
                applicable_strategies.append(strategy)

        if not applicable_strategies:
            return None

        # Score strategies based on effectiveness, cost, and learning data
        best_strategy = None
        best_score = -1.0

        for strategy in applicable_strategies:
            # Base score from effectiveness and cost
            score = strategy.effectiveness_score - (strategy.resource_cost * 0.5)

            # Adjust based on learning data
            if strategy.learning_enabled and strategy.usage_count > 0:
                success_rate = strategy.success_count / strategy.usage_count
                score *= success_rate

            # Prefer less used strategies for exploration
            if strategy.usage_count == 0:
                score += 0.1

            if score > best_score:
                best_score = score
                best_strategy = strategy

        return best_strategy

    async def _execute_fallback_strategy(self, strategy: FallbackStrategy,
                                       trigger: FallbackTrigger,
                                       affected_agents: List[str],
                                       agent_statuses: Dict[str, AgentStatus]) -> FallbackExecution:
        """Execute a specific fallback strategy."""
        execution_id = str(uuid.uuid4())
        execution = FallbackExecution(
            execution_id=execution_id,
            strategy_id=strategy.strategy_id,
            trigger_reason=trigger,
            affected_agents=affected_agents,
            start_time=time.time()
        )

        try:
            logger.info(f"Executing fallback strategy: {strategy.strategy_id} for agents: {affected_agents}")

            # Execute strategy implementation
            result = await strategy.implementation_function(
                affected_agents, agent_statuses, execution
            )

            execution.success = result.get('success', False)
            execution.performance_impact = result.get('performance_impact', {})
            execution.lessons_learned = result.get('lessons_learned', [])

            # Update strategy statistics
            strategy.usage_count += 1
            if execution.success:
                strategy.success_count += 1

            logger.info(f"Fallback strategy {strategy.strategy_id} {'succeeded' if execution.success else 'failed'}")

        except Exception as e:
            execution.success = False
            execution.lessons_learned.append(f"Strategy execution failed: {str(e)}")
            logger.error(f"Fallback strategy execution failed: {str(e)}")

        execution.end_time = time.time()
        self.fallback_executions.append(execution)

        # Learn from execution
        await self._learn_from_execution(execution)

        return execution

    async def _execute_agent_substitution(self, affected_agents: List[str],
                                        agent_statuses: Dict[str, AgentStatus],
                                        execution: FallbackExecution) -> Dict[str, Any]:
        """Execute agent substitution strategy."""
        substitutions_made = {}
        performance_impact = {'substitution_count': 0, 'match_scores': []}

        for agent_id in affected_agents:
            # Get agent's capabilities (mock for demonstration)
            agent_capabilities = self.capability_mapper.agent_capabilities.get(agent_id, set())
            required_capabilities = list(agent_capabilities)  # Simplified

            # Find substitutes
            substitutes = self.capability_mapper.find_substitutes(agent_id, required_capabilities)

            if substitutes:
                best_substitute = substitutes[0]  # Highest match score

                # Check if substitute is available
                substitute_status = agent_statuses.get(best_substitute.substitute_agent)
                if (substitute_status and
                    substitute_status.status == AgentAvailabilityStatus.AVAILABLE):

                    substitutions_made[agent_id] = best_substitute.substitute_agent
                    performance_impact['substitution_count'] += 1
                    performance_impact['match_scores'].append(best_substitute.capability_match_score)

                    execution.lessons_learned.append(
                        f"Substituted {agent_id} with {best_substitute.substitute_agent} "
                        f"(match: {best_substitute.capability_match_score:.2f})"
                    )

        success = len(substitutions_made) > 0
        performance_impact['success_rate'] = len(substitutions_made) / len(affected_agents)

        return {
            'success': success,
            'performance_impact': performance_impact,
            'lessons_learned': execution.lessons_learned,
            'substitutions': substitutions_made
        }

    async def _execute_capability_decomposition(self, affected_agents: List[str],
                                              agent_statuses: Dict[str, AgentStatus],
                                              execution: FallbackExecution) -> Dict[str, Any]:
        """Execute capability decomposition strategy."""
        decompositions_made = {}
        performance_impact = {'decomposed_capabilities': 0, 'complexity_reduction': []}

        for agent_id in affected_agents:
            agent_capabilities = self.capability_mapper.agent_capabilities.get(agent_id, set())

            for capability in agent_capabilities:
                # Decompose complex capabilities
                sub_capabilities = self.capability_mapper.decompose_capabilities(capability)

                if len(sub_capabilities) > 1:
                    decompositions_made[f"{agent_id}_{capability}"] = sub_capabilities
                    performance_impact['decomposed_capabilities'] += 1
                    performance_impact['complexity_reduction'].append(len(sub_capabilities))

                    execution.lessons_learned.append(
                        f"Decomposed {capability} into {sub_capabilities} for {agent_id}"
                    )

        success = len(decompositions_made) > 0
        performance_impact['decomposition_rate'] = performance_impact['decomposed_capabilities'] / len(affected_agents)

        return {
            'success': success,
            'performance_impact': performance_impact,
            'lessons_learned': execution.lessons_learned,
            'decompositions': decompositions_made
        }

    async def _execute_workload_redistribution(self, affected_agents: List[str],
                                             agent_statuses: Dict[str, AgentStatus],
                                             execution: FallbackExecution) -> Dict[str, Any]:
        """Execute workload redistribution strategy."""
        redistribution_results = {}
        performance_impact = {'redistributed_agents': 0, 'total_workload': 0.0}

        # Get available agents
        available_agents = [
            agent_id for agent_id, status in agent_statuses.items()
            if status.status == AgentAvailabilityStatus.AVAILABLE and agent_id not in affected_agents
        ]

        for agent_id in affected_agents:
            # Get current workload for this agent
            current_workload = self.workload_distributor.get_current_load(agent_id)

            if current_workload > 0:
                # Redistribute workload
                redistribution = self.workload_distributor.redistribute_workload(
                    agent_id, available_agents, current_workload
                )

                if redistribution:
                    redistribution_results[agent_id] = redistribution
                    performance_impact['redistributed_agents'] += 1
                    performance_impact['total_workload'] += current_workload

                    execution.lessons_learned.append(
                        f"Redistributed {current_workload:.2f} workload from {agent_id} "
                        f"to {len(redistribution)} agents"
                    )

        success = len(redistribution_results) > 0
        performance_impact['redistribution_efficiency'] = performance_impact['redistributed_agents'] / len(affected_agents)

        return {
            'success': success,
            'performance_impact': performance_impact,
            'lessons_learned': execution.lessons_learned,
            'redistributions': redistribution_results
        }

    async def _execute_graceful_degradation(self, affected_agents: List[str],
                                          agent_statuses: Dict[str, AgentStatus],
                                          execution: FallbackExecution) -> Dict[str, Any]:
        """Execute graceful degradation strategy."""
        degradation_actions = {}
        performance_impact = {'degraded_agents': 0, 'performance_reduction': 0.0}

        for agent_id in affected_agents:
            # Implement graceful degradation
            # Reduce functionality instead of complete failure
            degradation_actions[agent_id] = {
                'reduced_accuracy': True,
                'simplified_processing': True,
                'cached_results_enabled': True
            }

            performance_impact['degraded_agents'] += 1
            performance_impact['performance_reduction'] += 0.3  # 30% reduction

            execution.lessons_learned.append(
                f"Applied graceful degradation to {agent_id}: reduced accuracy mode"
            )

        success = len(degradation_actions) > 0
        performance_impact['average_degradation'] = performance_impact['performance_reduction'] / len(affected_agents)

        return {
            'success': success,
            'performance_impact': performance_impact,
            'lessons_learned': execution.lessons_learned,
            'degradation_actions': degradation_actions
        }

    async def _execute_emergency_scaling(self, affected_agents: List[str],
                                       agent_statuses: Dict[str, AgentStatus],
                                       execution: FallbackExecution) -> Dict[str, Any]:
        """Execute emergency scaling strategy."""
        scaling_actions = {}
        performance_impact = {'new_agents': 0, 'resource_cost': 0.0}

        for agent_id in affected_agents:
            # Simulate emergency scaling by creating new agent instances
            new_agent_id = f"{agent_id}_emergency_{int(time.time())}"

            scaling_actions[agent_id] = {
                'new_agent_id': new_agent_id,
                'scaling_factor': 1.5,
                'emergency_mode': True
            }

            performance_impact['new_agents'] += 1
            performance_impact['resource_cost'] += 2.0  # High resource cost

            execution.lessons_learned.append(
                f"Created emergency agent {new_agent_id} to replace {agent_id}"
            )

        success = len(scaling_actions) > 0
        performance_impact['scaling_efficiency'] = performance_impact['new_agents'] / len(affected_agents)

        return {
            'success': success,
            'performance_impact': performance_impact,
            'lessons_learned': execution.lessons_learned,
            'scaling_actions': scaling_actions
        }

    async def _execute_hybrid_approach(self, affected_agents: List[str],
                                     agent_statuses: Dict[str, AgentStatus],
                                     execution: FallbackExecution) -> Dict[str, Any]:
        """Execute hybrid approach combining multiple strategies."""
        hybrid_results = {}
        performance_impact = {'strategies_used': 0, 'combined_effectiveness': 0.0}

        # Apply multiple strategies based on agent types and failure reasons
        for agent_id in affected_agents:
            agent_strategies = []

            # Try substitution first
            substitution_result = await self._execute_agent_substitution(
                [agent_id], agent_statuses, execution
            )
            if substitution_result['success']:
                agent_strategies.append('substitution')

            # Try workload redistribution
            redistribution_result = await self._execute_workload_redistribution(
                [agent_id], agent_statuses, execution
            )
            if redistribution_result['success']:
                agent_strategies.append('redistribution')

            # Apply graceful degradation as fallback
            if not agent_strategies:
                degradation_result = await self._execute_graceful_degradation(
                    [agent_id], agent_statuses, execution
                )
                if degradation_result['success']:
                    agent_strategies.append('degradation')

            hybrid_results[agent_id] = agent_strategies
            performance_impact['strategies_used'] += len(agent_strategies)
            performance_impact['combined_effectiveness'] += min(1.0, len(agent_strategies) * 0.4)

            execution.lessons_learned.append(
                f"Applied hybrid strategies to {agent_id}: {agent_strategies}"
            )

        success = sum(len(strategies) for strategies in hybrid_results.values()) > 0
        performance_impact['average_strategies'] = performance_impact['strategies_used'] / len(affected_agents)

        return {
            'success': success,
            'performance_impact': performance_impact,
            'lessons_learned': execution.lessons_learned,
            'hybrid_results': hybrid_results
        }

    async def _execute_learning_adaptation(self, affected_agents: List[str],
                                         agent_statuses: Dict[str, AgentStatus],
                                         execution: FallbackExecution) -> Dict[str, Any]:
        """Execute learning adaptation strategy."""
        learning_adaptations = {}
        performance_impact = {'adaptations_made': 0, 'learning_score': 0.0}

        # Analyze historical failures for patterns
        for agent_id in affected_agents:
            # Get historical data for this agent
            agent_history = [
                exec for exec in self.fallback_executions
                if agent_id in exec.affected_agents
            ]

            if len(agent_history) >= 3:  # Need enough data for learning
                # Identify patterns in failures
                failure_patterns = self._analyze_failure_patterns(agent_history)

                # Adapt strategy based on patterns
                adaptation = self._create_adaptive_strategy(agent_id, failure_patterns)

                learning_adaptations[agent_id] = adaptation
                performance_impact['adaptations_made'] += 1
                performance_impact['learning_score'] += len(failure_patterns) * 0.1

                execution.lessons_learned.append(
                    f"Created adaptive strategy for {agent_id} based on {len(failure_patterns)} patterns"
                )

        success = len(learning_adaptations) > 0
        performance_impact['adaptation_rate'] = performance_impact['adaptations_made'] / len(affected_agents)

        return {
            'success': success,
            'performance_impact': performance_impact,
            'lessons_learned': execution.lessons_learned,
            'learning_adaptations': learning_adaptations
        }

    def _analyze_failure_patterns(self, agent_history: List[FallbackExecution]) -> List[str]:
        """Analyze failure patterns from agent history."""
        patterns = []

        # Pattern 1: Recurring triggers
        trigger_counts = defaultdict(int)
        for execution in agent_history:
            trigger_counts[execution.trigger_reason] += 1

        most_common_trigger = max(trigger_counts, key=trigger_counts.get)
        if trigger_counts[most_common_trigger] >= len(agent_history) * 0.5:
            patterns.append(f"recurring_{most_common_trigger.name.lower()}")

        # Pattern 2: Time-based patterns
        execution_times = [exec.start_time for exec in agent_history]
        time_diffs = [execution_times[i+1] - execution_times[i] for i in range(len(execution_times)-1)]
        avg_time_diff = sum(time_diffs) / len(time_diffs) if time_diffs else 0

        if avg_time_diff < 300:  # Less than 5 minutes between failures
            patterns.append("frequent_failures")

        # Pattern 3: Strategy effectiveness patterns
        strategy_success = defaultdict(list)
        for execution in agent_history:
            strategy_success[execution.strategy_id].append(execution.success)

        for strategy_id, successes in strategy_success.items():
            success_rate = sum(successes) / len(successes)
            if success_rate < 0.5:
                patterns.append(f"ineffective_{strategy_id}")

        return patterns

    def _create_adaptive_strategy(self, agent_id: str, patterns: List[str]) -> Dict[str, Any]:
        """Create adaptive strategy based on identified patterns."""
        adaptation = {
            'agent_id': agent_id,
            'patterns': patterns,
            'adaptations': []
        }

        for pattern in patterns:
            if pattern.startswith('recurring_'):
                trigger = pattern.replace('recurring_', '')
                adaptation['adaptations'].append({
                    'type': 'preventive_monitoring',
                    'trigger': trigger,
                    'action': 'increase_monitoring_frequency'
                })
            elif pattern == 'frequent_failures':
                adaptation['adaptations'].append({
                    'type': 'circuit_breaker',
                    'threshold': 3,
                    'cooldown_period': 600  # 10 minutes
                })
            elif pattern.startswith('ineffective_'):
                strategy = pattern.replace('ineffective_', '')
                adaptation['adaptations'].append({
                    'type': 'strategy_avoidance',
                    'avoid_strategy': strategy,
                    'prefer_alternatives': True
                })

        return adaptation

    async def _learn_from_execution(self, execution: FallbackExecution):
        """Learn from fallback execution to improve future strategies."""
        # Store learning data
        learning_entry = {
            'timestamp': execution.start_time,
            'strategy_id': execution.strategy_id,
            'trigger': execution.trigger_reason.name,
            'affected_agents': execution.affected_agents,
            'success': execution.success,
            'execution_time': (execution.end_time or time.time()) - execution.start_time,
            'performance_impact': execution.performance_impact,
            'lessons_learned': execution.lessons_learned
        }

        self.learning_data[execution.strategy_id].append(learning_entry)

        # Update strategy effectiveness scores
        strategy = self.strategies.get(execution.strategy_id)
        if strategy and strategy.learning_enabled:
            # Simple learning: adjust effectiveness based on recent performance
            recent_executions = self.learning_data[execution.strategy_id][-10:]  # Last 10 executions
            recent_success_rate = sum(1 for e in recent_executions if e['success']) / len(recent_executions)

            # Adjust effectiveness score
            alpha = 0.1  # Learning rate
            strategy.effectiveness_score = (
                alpha * recent_success_rate +
                (1 - alpha) * strategy.effectiveness_score
            )

    async def optimize_strategies(self):
        """Optimize strategies based on accumulated learning data."""
        for strategy_id, data_points in self.learning_data.items():
            if len(data_points) < 5:  # Need enough data
                continue

            strategy = self.strategies[strategy_id]

            # Calculate performance metrics
            success_rate = sum(1 for dp in data_points if dp['success']) / len(data_points)
            avg_execution_time = sum(dp['execution_time'] for dp in data_points) / len(data_points)

            # Update strategy parameters
            strategy.effectiveness_score = success_rate

            # Adjust resource cost based on execution time
            if avg_execution_time > 5.0:  # High execution time
                strategy.resource_cost = min(1.0, strategy.resource_cost * 1.1)
            else:
                strategy.resource_cost = max(0.05, strategy.resource_cost * 0.95)

            logger.info(f"Optimized strategy {strategy_id}: effectiveness={success_rate:.2f}, cost={strategy.resource_cost:.2f}")

    def get_fallback_statistics(self) -> Dict[str, Any]:
        """Get comprehensive fallback statistics."""
        total_executions = len(self.fallback_executions)
        if total_executions == 0:
            return {'message': 'No fallback executions recorded'}

        successful_executions = sum(1 for exec in self.fallback_executions if exec.success)

        # Strategy usage statistics
        strategy_usage = defaultdict(int)
        strategy_success = defaultdict(list)
        for execution in self.fallback_executions:
            strategy_usage[execution.strategy_id] += 1
            strategy_success[execution.strategy_id].append(execution.success)

        strategy_stats = {}
        for strategy_id, usage_count in strategy_usage.items():
            success_count = sum(strategy_success[strategy_id])
            strategy_stats[strategy_id] = {
                'usage_count': usage_count,
                'success_count': success_count,
                'success_rate': success_count / usage_count,
                'effectiveness_score': self.strategies[strategy_id].effectiveness_score
            }

        # Trigger statistics
        trigger_counts = defaultdict(int)
        for execution in self.fallback_executions:
            trigger_counts[execution.trigger_reason.name] += 1

        return {
            'total_executions': total_executions,
            'successful_executions': successful_executions,
            'overall_success_rate': successful_executions / total_executions,
            'strategy_statistics': strategy_stats,
            'trigger_statistics': dict(trigger_counts),
            'total_strategies': len(self.strategies),
            'agents_monitored': len(self.availability_monitor.agent_statuses),
            'integration_status': {
                'pipeline': PIPELINE_AVAILABLE,
                'registry': REGISTRY_AVAILABLE,
                'quota_manager': QUOTA_AVAILABLE,
                'consensus_system': CONSENSUS_AVAILABLE,
                'escalation_system': ESCALATION_AVAILABLE
            }
        }

async def main():
    """Main function to demonstrate dynamic fallback strategies."""
    logging.basicConfig(level=logging.INFO)

    fallback_system = DynamicFallbackStrategies()

    print("=== Dynamic Fallback Strategies Demo ===")

    # Register agents with capabilities
    agents_with_capabilities = {
        'analysis_agent': ['data_analysis', 'statistical_analysis', 'visualization'],
        'ml_agent': ['machine_learning', 'model_training', 'prediction'],
        'nlp_agent': ['natural_language_processing', 'text_analysis', 'sentiment_analysis'],
        'processing_agent': ['data_processing', 'transformation', 'validation'],
        'monitoring_agent': ['system_monitoring', 'performance_tracking', 'alerting']
    }

    print("\n1. Registering agents...")
    await fallback_system.register_agents(agents_with_capabilities)
    print(f"Registered {len(agents_with_capabilities)} agents")

    # Wait for monitoring to establish baseline
    print("\n2. Establishing monitoring baseline...")
    await asyncio.sleep(2.0)

    # Simulate some failures and trigger fallback strategies
    print("\n3. Simulating agent failures and executing fallbacks...")

    for i in range(3):
        print(f"\n   Failure simulation round {i+1}:")
        executions = await fallback_system.detect_and_handle_failures()

        for execution in executions:
            print(f"   - Executed {execution.strategy_id}: {'Success' if execution.success else 'Failed'}")

        await asyncio.sleep(1.0)

    # Optimize strategies based on learning
    print("\n4. Optimizing strategies based on learning...")
    await fallback_system.optimize_strategies()

    # Show comprehensive statistics
    print("\n5. Fallback system statistics:")
    stats = fallback_system.get_fallback_statistics()
    for key, value in stats.items():
        if isinstance(value, dict):
            print(f"   {key}:")
            for sub_key, sub_value in value.items():
                print(f"     {sub_key}: {sub_value}")
        else:
            print(f"   {key}: {value}")

    # Stop monitoring
    await fallback_system.availability_monitor.stop_monitoring()

    print("\n=== Dynamic Fallback Strategies Demo Complete ===")

if __name__ == "__main__":
    asyncio.run(main())