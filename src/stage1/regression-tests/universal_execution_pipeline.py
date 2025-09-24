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
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
import inspect
from pathlib import Path

# Integration availability checks
try:
    from agent_discovery import AgentDiscovery
    AGENT_DISCOVERY_AVAILABLE = True
except ImportError:
    AGENT_DISCOVERY_AVAILABLE = False

try:
    from flexible_agent_registry import FlexibleAgentRegistry
    FLEXIBLE_REGISTRY_AVAILABLE = True
except ImportError:
    FLEXIBLE_REGISTRY_AVAILABLE = False

try:
    from dynamic_routing_engine import DynamicRoutingEngine
    DYNAMIC_ROUTING_AVAILABLE = True
except ImportError:
    DYNAMIC_ROUTING_AVAILABLE = False

try:
    from trap_discovery_integration import TrapDiscoveryIntegrationSystem
    TRAP_INTEGRATION_AVAILABLE = True
except ImportError:
    TRAP_INTEGRATION_AVAILABLE = False

try:
    from adaptive_quota_management import AdaptiveQuotaManager
    QUOTA_MANAGEMENT_AVAILABLE = True
except ImportError:
    QUOTA_MANAGEMENT_AVAILABLE = False

try:
    from emergent_agent_consensus import EmergentAgentConsensusSystem
    CONSENSUS_AVAILABLE = True
except ImportError:
    CONSENSUS_AVAILABLE = False

logger = logging.getLogger(__name__)

class PipelineStageType(Enum):
    """Types of pipeline stages."""
    PREPROCESSING = auto()
    ANALYSIS = auto()
    TRANSFORMATION = auto()
    VALIDATION = auto()
    SYNTHESIS = auto()
    POSTPROCESSING = auto()
    CUSTOM = auto()

class AgentCommunicationProtocol(Enum):
    """Communication protocols between agents."""
    SYNCHRONOUS = auto()
    ASYNCHRONOUS = auto()
    EVENT_DRIVEN = auto()
    STREAM = auto()
    BATCH = auto()

class PipelineExecutionMode(Enum):
    """Execution modes for pipelines."""
    SEQUENTIAL = auto()
    PARALLEL = auto()
    HYBRID = auto()
    ADAPTIVE = auto()

@dataclass
class AgentCapability:
    """Represents a capability that an agent possesses."""
    name: str
    description: str
    input_types: List[str]
    output_types: List[str]
    complexity_score: float
    resource_requirements: Dict[str, Any]
    reliability_score: float = 1.0

@dataclass
class PipelineStage:
    """Represents a stage in the execution pipeline."""
    stage_id: str
    stage_type: PipelineStageType
    agent_requirements: List[str]
    input_schema: Dict[str, Any]
    output_schema: Dict[str, Any]
    dependencies: List[str] = field(default_factory=list)
    optional: bool = False
    timeout_seconds: Optional[int] = None
    retry_count: int = 3
    custom_logic: Optional[Callable] = None

@dataclass
class AgentAssignment:
    """Represents assignment of agent to pipeline stage."""
    agent_id: str
    stage_id: str
    capability_match_score: float
    communication_protocol: AgentCommunicationProtocol
    resource_allocation: Dict[str, Any]
    fallback_agents: List[str] = field(default_factory=list)

@dataclass
class PipelineExecution:
    """Represents a pipeline execution instance."""
    execution_id: str
    pipeline_id: str
    agent_assignments: List[AgentAssignment]
    start_time: float
    end_time: Optional[float] = None
    status: str = "running"
    results: Dict[str, Any] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)
    performance_metrics: Dict[str, Any] = field(default_factory=dict)

@dataclass
class AgentCombination:
    """Represents a combination of agents for pipeline execution."""
    combination_id: str
    agents: List[str]
    capabilities: List[AgentCapability]
    compatibility_score: float
    resource_requirements: Dict[str, Any]
    estimated_performance: Dict[str, float]

class AgentCompatibilityAnalyzer:
    """Analyzes compatibility between different agent combinations."""

    def __init__(self):
        self.compatibility_cache = {}
        self.performance_history = defaultdict(list)

    def analyze_compatibility(self, agents: List[str], capabilities: List[AgentCapability]) -> float:
        """Analyze compatibility score for agent combination."""
        cache_key = tuple(sorted(agents))
        if cache_key in self.compatibility_cache:
            return self.compatibility_cache[cache_key]

        compatibility_score = 0.0

        # Check input/output type compatibility
        for i, cap1 in enumerate(capabilities):
            for j, cap2 in enumerate(capabilities[i+1:], i+1):
                type_overlap = set(cap1.output_types) & set(cap2.input_types)
                if type_overlap:
                    compatibility_score += 0.2 * len(type_overlap)

        # Check resource compatibility
        total_resources = defaultdict(float)
        for cap in capabilities:
            for resource, amount in cap.resource_requirements.items():
                total_resources[resource] += amount

        # Penalize resource conflicts
        for resource, total in total_resources.items():
            if total > 1.0:  # Assuming normalized resource requirements
                compatibility_score -= 0.1 * (total - 1.0)

        # Normalize score
        compatibility_score = max(0.0, min(1.0, compatibility_score))

        self.compatibility_cache[cache_key] = compatibility_score
        return compatibility_score

    def estimate_performance(self, agents: List[str], capabilities: List[AgentCapability]) -> Dict[str, float]:
        """Estimate performance metrics for agent combination."""
        performance = {
            'speed': sum(cap.reliability_score for cap in capabilities) / len(capabilities),
            'accuracy': sum(1.0 / max(cap.complexity_score, 0.1) for cap in capabilities) / len(capabilities),
            'reliability': sum(cap.reliability_score for cap in capabilities) / len(capabilities),
            'resource_efficiency': 1.0 - sum(sum(cap.resource_requirements.values()) for cap in capabilities) / len(capabilities)
        }
        return performance

class PipelineComposer:
    """Composes execution pipelines from agent combinations."""

    def __init__(self):
        self.composition_strategies = {
            'linear': self._compose_linear_pipeline,
            'parallel': self._compose_parallel_pipeline,
            'dag': self._compose_dag_pipeline,
            'adaptive': self._compose_adaptive_pipeline
        }

    def compose_pipeline(self, agent_combination: AgentCombination,
                        strategy: str = 'adaptive') -> List[PipelineStage]:
        """Compose a pipeline for the given agent combination."""
        if strategy not in self.composition_strategies:
            strategy = 'adaptive'

        return self.composition_strategies[strategy](agent_combination)

    def _compose_linear_pipeline(self, agent_combination: AgentCombination) -> List[PipelineStage]:
        """Compose a linear pipeline."""
        stages = []
        for i, agent_id in enumerate(agent_combination.agents):
            capability = agent_combination.capabilities[i]
            stage = PipelineStage(
                stage_id=f"stage_{i}_{agent_id}",
                stage_type=PipelineStageType.CUSTOM,
                agent_requirements=[agent_id],
                input_schema={'types': capability.input_types},
                output_schema={'types': capability.output_types},
                dependencies=[f"stage_{i-1}_{agent_combination.agents[i-1]}"] if i > 0 else []
            )
            stages.append(stage)
        return stages

    def _compose_parallel_pipeline(self, agent_combination: AgentCombination) -> List[PipelineStage]:
        """Compose a parallel pipeline."""
        stages = []

        # Preprocessing stage
        preprocessing_stage = PipelineStage(
            stage_id="preprocessing",
            stage_type=PipelineStageType.PREPROCESSING,
            agent_requirements=[],
            input_schema={'types': ['any']},
            output_schema={'types': ['preprocessed']}
        )
        stages.append(preprocessing_stage)

        # Parallel processing stages
        for i, agent_id in enumerate(agent_combination.agents):
            capability = agent_combination.capabilities[i]
            stage = PipelineStage(
                stage_id=f"parallel_{i}_{agent_id}",
                stage_type=PipelineStageType.ANALYSIS,
                agent_requirements=[agent_id],
                input_schema={'types': capability.input_types},
                output_schema={'types': capability.output_types},
                dependencies=["preprocessing"]
            )
            stages.append(stage)

        # Synthesis stage
        synthesis_stage = PipelineStage(
            stage_id="synthesis",
            stage_type=PipelineStageType.SYNTHESIS,
            agent_requirements=[],
            input_schema={'types': ['multiple']},
            output_schema={'types': ['synthesized']},
            dependencies=[f"parallel_{i}_{agent_id}" for i, agent_id in enumerate(agent_combination.agents)]
        )
        stages.append(synthesis_stage)

        return stages

    def _compose_dag_pipeline(self, agent_combination: AgentCombination) -> List[PipelineStage]:
        """Compose a directed acyclic graph pipeline."""
        stages = []
        capabilities = agent_combination.capabilities

        # Build dependency graph based on input/output types
        type_to_stage = {}
        stage_dependencies = {}

        for i, (agent_id, capability) in enumerate(zip(agent_combination.agents, capabilities)):
            stage_id = f"dag_{i}_{agent_id}"
            stage_dependencies[stage_id] = []

            # Find dependencies based on input types
            for input_type in capability.input_types:
                if input_type in type_to_stage:
                    stage_dependencies[stage_id].extend(type_to_stage[input_type])

            # Register output types
            for output_type in capability.output_types:
                if output_type not in type_to_stage:
                    type_to_stage[output_type] = []
                type_to_stage[output_type].append(stage_id)

            stage = PipelineStage(
                stage_id=stage_id,
                stage_type=PipelineStageType.CUSTOM,
                agent_requirements=[agent_id],
                input_schema={'types': capability.input_types},
                output_schema={'types': capability.output_types},
                dependencies=list(set(stage_dependencies[stage_id]))
            )
            stages.append(stage)

        return stages

    def _compose_adaptive_pipeline(self, agent_combination: AgentCombination) -> List[PipelineStage]:
        """Compose an adaptive pipeline based on agent capabilities."""
        # Start with DAG composition
        dag_stages = self._compose_dag_pipeline(agent_combination)

        # Add adaptive elements
        for stage in dag_stages:
            # Add timeout based on complexity
            complexity_scores = [cap.complexity_score for cap in agent_combination.capabilities]
            avg_complexity = sum(complexity_scores) / len(complexity_scores)
            stage.timeout_seconds = int(30 * avg_complexity)

            # Add retry count based on reliability
            reliability_scores = [cap.reliability_score for cap in agent_combination.capabilities]
            avg_reliability = sum(reliability_scores) / len(reliability_scores)
            stage.retry_count = max(1, int(5 * (1.0 - avg_reliability)))

        return dag_stages

class AgentCommunicationManager:
    """Manages communication between agents in the pipeline."""

    def __init__(self):
        self.message_queues = defaultdict(deque)
        self.event_handlers = defaultdict(list)
        self.stream_connections = {}
        self.batch_buffers = defaultdict(list)

    async def send_message(self, from_agent: str, to_agent: str,
                          message: Any, protocol: AgentCommunicationProtocol):
        """Send message between agents using specified protocol."""
        if protocol == AgentCommunicationProtocol.SYNCHRONOUS:
            return await self._send_synchronous(from_agent, to_agent, message)
        elif protocol == AgentCommunicationProtocol.ASYNCHRONOUS:
            return await self._send_asynchronous(from_agent, to_agent, message)
        elif protocol == AgentCommunicationProtocol.EVENT_DRIVEN:
            return await self._send_event_driven(from_agent, to_agent, message)
        elif protocol == AgentCommunicationProtocol.STREAM:
            return await self._send_stream(from_agent, to_agent, message)
        elif protocol == AgentCommunicationProtocol.BATCH:
            return await self._send_batch(from_agent, to_agent, message)

    async def _send_synchronous(self, from_agent: str, to_agent: str, message: Any):
        """Send synchronous message."""
        # Direct function call simulation
        return message

    async def _send_asynchronous(self, from_agent: str, to_agent: str, message: Any):
        """Send asynchronous message."""
        self.message_queues[to_agent].append({
            'from': from_agent,
            'message': message,
            'timestamp': time.time()
        })

    async def _send_event_driven(self, from_agent: str, to_agent: str, message: Any):
        """Send event-driven message."""
        event_type = f"{from_agent}_to_{to_agent}"
        for handler in self.event_handlers[event_type]:
            await handler(message)

    async def _send_stream(self, from_agent: str, to_agent: str, message: Any):
        """Send stream message."""
        stream_key = f"{from_agent}_{to_agent}"
        if stream_key not in self.stream_connections:
            self.stream_connections[stream_key] = asyncio.Queue()
        await self.stream_connections[stream_key].put(message)

    async def _send_batch(self, from_agent: str, to_agent: str, message: Any):
        """Send batch message."""
        batch_key = f"{from_agent}_{to_agent}"
        self.batch_buffers[batch_key].append(message)

        # Send batch when buffer is full (simplified)
        if len(self.batch_buffers[batch_key]) >= 10:
            batch = self.batch_buffers[batch_key].copy()
            self.batch_buffers[batch_key].clear()
            return batch

    async def receive_message(self, agent_id: str, protocol: AgentCommunicationProtocol):
        """Receive message for agent using specified protocol."""
        if protocol == AgentCommunicationProtocol.ASYNCHRONOUS:
            if self.message_queues[agent_id]:
                return self.message_queues[agent_id].popleft()
        elif protocol == AgentCommunicationProtocol.STREAM:
            # Find any stream for this agent
            for stream_key, queue in self.stream_connections.items():
                if agent_id in stream_key:
                    try:
                        return await asyncio.wait_for(queue.get(), timeout=1.0)
                    except asyncio.TimeoutError:
                        pass
        return None

class ExecutionCoordinator:
    """Coordinates execution of pipeline stages."""

    def __init__(self):
        self.active_executions = {}
        self.stage_results = defaultdict(dict)
        self.execution_locks = defaultdict(threading.Lock)

    async def execute_stage(self, stage: PipelineStage,
                           agent_assignment: AgentAssignment,
                           input_data: Any,
                           communication_manager: AgentCommunicationManager) -> Any:
        """Execute a single pipeline stage."""
        stage_key = f"{agent_assignment.agent_id}_{stage.stage_id}"

        with self.execution_locks[stage_key]:
            try:
                # Apply custom logic if available
                if stage.custom_logic:
                    result = await self._execute_custom_logic(stage, input_data)
                else:
                    result = await self._execute_default_logic(stage, input_data, agent_assignment)

                # Store result for dependent stages
                self.stage_results[stage.stage_id] = result
                return result

            except Exception as e:
                logger.error(f"Stage execution failed: {stage.stage_id}, Error: {str(e)}")
                raise

    async def _execute_custom_logic(self, stage: PipelineStage, input_data: Any) -> Any:
        """Execute custom stage logic."""
        if inspect.iscoroutinefunction(stage.custom_logic):
            return await stage.custom_logic(input_data)
        else:
            return stage.custom_logic(input_data)

    async def _execute_default_logic(self, stage: PipelineStage, input_data: Any,
                                   agent_assignment: AgentAssignment) -> Any:
        """Execute default stage logic."""
        # Simulate agent processing
        processing_time = 0.1 * agent_assignment.capability_match_score
        await asyncio.sleep(processing_time)

        # Transform input based on stage type
        if stage.stage_type == PipelineStageType.PREPROCESSING:
            return {'preprocessed': input_data, 'metadata': {'stage': 'preprocessing'}}
        elif stage.stage_type == PipelineStageType.ANALYSIS:
            return {'analysis': f"Analysis of {input_data}", 'confidence': 0.85}
        elif stage.stage_type == PipelineStageType.TRANSFORMATION:
            return {'transformed': f"Transformed {input_data}"}
        elif stage.stage_type == PipelineStageType.VALIDATION:
            return {'valid': True, 'score': 0.9}
        elif stage.stage_type == PipelineStageType.SYNTHESIS:
            return {'synthesis': f"Synthesized result from {input_data}"}
        elif stage.stage_type == PipelineStageType.POSTPROCESSING:
            return {'postprocessed': input_data, 'final': True}
        else:
            return {'processed': input_data, 'agent': agent_assignment.agent_id}

class UniversalExecutionPipeline:
    """Universal execution pipeline that works with any agent combination."""

    def __init__(self):
        self.compatibility_analyzer = AgentCompatibilityAnalyzer()
        self.pipeline_composer = PipelineComposer()
        self.communication_manager = AgentCommunicationManager()
        self.execution_coordinator = ExecutionCoordinator()

        self.available_agents = {}
        self.agent_capabilities = {}
        self.execution_history = []

        # Integration with other systems
        self.agent_discovery = None
        self.flexible_registry = None
        self.dynamic_routing = None
        self.trap_integration = None
        self.quota_manager = None
        self.consensus_system = None

        self._initialize_integrations()

    def _initialize_integrations(self):
        """Initialize integrations with other systems."""
        if AGENT_DISCOVERY_AVAILABLE:
            try:
                self.agent_discovery = AgentDiscovery()
                logger.info("Agent discovery integration initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize agent discovery: {e}")

        if FLEXIBLE_REGISTRY_AVAILABLE:
            try:
                self.flexible_registry = FlexibleAgentRegistry()
                logger.info("Flexible agent registry integration initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize flexible registry: {e}")

        if DYNAMIC_ROUTING_AVAILABLE:
            try:
                self.dynamic_routing = DynamicRoutingEngine()
                logger.info("Dynamic routing integration initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize dynamic routing: {e}")

        if TRAP_INTEGRATION_AVAILABLE:
            try:
                self.trap_integration = TrapDiscoveryIntegrationSystem()
                logger.info("Trap integration system initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize trap integration: {e}")

        if QUOTA_MANAGEMENT_AVAILABLE:
            try:
                self.quota_manager = AdaptiveQuotaManager()
                logger.info("Quota management integration initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize quota management: {e}")

        if CONSENSUS_AVAILABLE:
            try:
                self.consensus_system = EmergentAgentConsensusSystem()
                logger.info("Consensus system integration initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize consensus system: {e}")

    async def discover_available_agents(self) -> Dict[str, AgentCapability]:
        """Discover all available agents and their capabilities."""
        discovered_agents = {}

        # Use agent discovery if available
        if self.agent_discovery:
            try:
                agent_types = await self._run_in_executor(self.agent_discovery.discover_agent_types)
                for agent_type in agent_types:
                    capability = AgentCapability(
                        name=agent_type,
                        description=f"Agent of type {agent_type}",
                        input_types=['generic'],
                        output_types=['processed'],
                        complexity_score=0.5,
                        resource_requirements={'cpu': 0.1, 'memory': 0.05}
                    )
                    discovered_agents[agent_type] = capability
            except Exception as e:
                logger.warning(f"Agent discovery failed: {e}")

        # Use flexible registry if available
        if self.flexible_registry:
            try:
                registry_data = await self._run_in_executor(self.flexible_registry.get_all_agents)
                for agent_id, agent_data in registry_data.items():
                    capability = AgentCapability(
                        name=agent_id,
                        description=agent_data.get('description', f"Agent {agent_id}"),
                        input_types=agent_data.get('input_types', ['generic']),
                        output_types=agent_data.get('output_types', ['processed']),
                        complexity_score=agent_data.get('complexity_score', 0.5),
                        resource_requirements=agent_data.get('resource_requirements', {'cpu': 0.1})
                    )
                    discovered_agents[agent_id] = capability
            except Exception as e:
                logger.warning(f"Registry discovery failed: {e}")

        # Fallback to mock agents if no integrations available
        if not discovered_agents:
            mock_agents = {
                'analysis_agent': AgentCapability(
                    name='analysis_agent',
                    description='Performs data analysis',
                    input_types=['data', 'text'],
                    output_types=['analysis', 'insights'],
                    complexity_score=0.7,
                    resource_requirements={'cpu': 0.2, 'memory': 0.1}
                ),
                'transformation_agent': AgentCapability(
                    name='transformation_agent',
                    description='Transforms data formats',
                    input_types=['raw_data', 'analysis'],
                    output_types=['transformed_data'],
                    complexity_score=0.4,
                    resource_requirements={'cpu': 0.1, 'memory': 0.05}
                ),
                'validation_agent': AgentCapability(
                    name='validation_agent',
                    description='Validates results and data quality',
                    input_types=['transformed_data', 'analysis'],
                    output_types=['validation_report'],
                    complexity_score=0.3,
                    resource_requirements={'cpu': 0.05, 'memory': 0.03}
                )
            }
            discovered_agents.update(mock_agents)

        self.available_agents = discovered_agents
        self.agent_capabilities = discovered_agents

        logger.info(f"Discovered {len(discovered_agents)} agents")
        return discovered_agents

    def generate_agent_combinations(self, max_agents: int = 5) -> List[AgentCombination]:
        """Generate all valid combinations of available agents."""
        from itertools import combinations

        if not self.available_agents:
            return []

        agent_combinations = []
        agent_ids = list(self.available_agents.keys())

        # Generate combinations of different sizes
        for size in range(1, min(len(agent_ids) + 1, max_agents + 1)):
            for agent_combo in combinations(agent_ids, size):
                capabilities = [self.available_agents[agent_id] for agent_id in agent_combo]

                # Calculate compatibility and performance
                compatibility_score = self.compatibility_analyzer.analyze_compatibility(
                    list(agent_combo), capabilities
                )
                estimated_performance = self.compatibility_analyzer.estimate_performance(
                    list(agent_combo), capabilities
                )

                # Calculate resource requirements
                resource_requirements = defaultdict(float)
                for cap in capabilities:
                    for resource, amount in cap.resource_requirements.items():
                        resource_requirements[resource] += amount

                combination = AgentCombination(
                    combination_id=str(uuid.uuid4()),
                    agents=list(agent_combo),
                    capabilities=capabilities,
                    compatibility_score=compatibility_score,
                    resource_requirements=dict(resource_requirements),
                    estimated_performance=estimated_performance
                )
                agent_combinations.append(combination)

        # Sort by compatibility score
        agent_combinations.sort(key=lambda x: x.compatibility_score, reverse=True)
        return agent_combinations

    def create_execution_pipeline(self, agent_combination: AgentCombination,
                                execution_mode: PipelineExecutionMode = PipelineExecutionMode.ADAPTIVE) -> List[PipelineStage]:
        """Create an execution pipeline for the given agent combination."""
        # Determine composition strategy based on execution mode
        if execution_mode == PipelineExecutionMode.SEQUENTIAL:
            strategy = 'linear'
        elif execution_mode == PipelineExecutionMode.PARALLEL:
            strategy = 'parallel'
        elif execution_mode == PipelineExecutionMode.HYBRID:
            strategy = 'dag'
        else:  # ADAPTIVE
            strategy = 'adaptive'

        return self.pipeline_composer.compose_pipeline(agent_combination, strategy)

    def assign_agents_to_stages(self, stages: List[PipelineStage],
                               agent_combination: AgentCombination) -> List[AgentAssignment]:
        """Assign agents to pipeline stages."""
        assignments = []
        agent_usage = defaultdict(int)

        for stage in stages:
            best_agent = None
            best_score = -1.0

            # Find best agent for this stage
            for agent_id in agent_combination.agents:
                if stage.agent_requirements and agent_id not in stage.agent_requirements:
                    continue

                capability = self.available_agents[agent_id]

                # Calculate match score
                score = self._calculate_match_score(stage, capability)

                # Prefer less used agents
                usage_penalty = agent_usage[agent_id] * 0.1
                score -= usage_penalty

                if score > best_score:
                    best_score = score
                    best_agent = agent_id

            if best_agent:
                agent_usage[best_agent] += 1

                # Determine communication protocol
                protocol = self._determine_communication_protocol(stage, agent_combination)

                # Calculate resource allocation
                resource_allocation = self._calculate_resource_allocation(
                    self.available_agents[best_agent], agent_combination
                )

                # Find fallback agents
                fallback_agents = [
                    agent_id for agent_id in agent_combination.agents
                    if agent_id != best_agent and
                    self._calculate_match_score(stage, self.available_agents[agent_id]) > 0.3
                ]

                assignment = AgentAssignment(
                    agent_id=best_agent,
                    stage_id=stage.stage_id,
                    capability_match_score=best_score,
                    communication_protocol=protocol,
                    resource_allocation=resource_allocation,
                    fallback_agents=fallback_agents
                )
                assignments.append(assignment)

        return assignments

    def _calculate_match_score(self, stage: PipelineStage, capability: AgentCapability) -> float:
        """Calculate how well an agent capability matches a stage."""
        score = 0.0

        # Input type matching
        stage_inputs = set(stage.input_schema.get('types', []))
        capability_inputs = set(capability.input_types)
        if stage_inputs & capability_inputs:
            score += 0.4

        # Output type matching
        stage_outputs = set(stage.output_schema.get('types', []))
        capability_outputs = set(capability.output_types)
        if stage_outputs & capability_outputs:
            score += 0.4

        # Stage type compatibility
        if stage.stage_type == PipelineStageType.ANALYSIS and 'analysis' in capability.output_types:
            score += 0.1
        elif stage.stage_type == PipelineStageType.TRANSFORMATION and 'transformed' in capability.output_types:
            score += 0.1
        elif stage.stage_type == PipelineStageType.VALIDATION and 'validation' in capability.output_types:
            score += 0.1

        # Reliability bonus
        score += capability.reliability_score * 0.1

        return min(1.0, score)

    def _determine_communication_protocol(self, stage: PipelineStage,
                                        agent_combination: AgentCombination) -> AgentCommunicationProtocol:
        """Determine the best communication protocol for a stage."""
        if len(stage.dependencies) == 0:
            return AgentCommunicationProtocol.SYNCHRONOUS
        elif len(stage.dependencies) == 1:
            return AgentCommunicationProtocol.ASYNCHRONOUS
        elif stage.stage_type == PipelineStageType.SYNTHESIS:
            return AgentCommunicationProtocol.BATCH
        else:
            return AgentCommunicationProtocol.EVENT_DRIVEN

    def _calculate_resource_allocation(self, capability: AgentCapability,
                                     agent_combination: AgentCombination) -> Dict[str, Any]:
        """Calculate resource allocation for agent."""
        total_requirements = defaultdict(float)
        for cap in agent_combination.capabilities:
            for resource, amount in cap.resource_requirements.items():
                total_requirements[resource] += amount

        allocation = {}
        for resource, amount in capability.resource_requirements.items():
            if total_requirements[resource] > 0:
                allocation[resource] = amount / total_requirements[resource]
            else:
                allocation[resource] = 1.0

        return allocation

    async def execute_pipeline(self, agent_combination: AgentCombination,
                             input_data: Any,
                             execution_mode: PipelineExecutionMode = PipelineExecutionMode.ADAPTIVE) -> PipelineExecution:
        """Execute a complete pipeline with the given agent combination."""
        execution_id = str(uuid.uuid4())
        pipeline_id = agent_combination.combination_id

        try:
            # Create pipeline stages
            stages = self.create_execution_pipeline(agent_combination, execution_mode)

            # Assign agents to stages
            assignments = self.assign_agents_to_stages(stages, agent_combination)

            # Create execution record
            execution = PipelineExecution(
                execution_id=execution_id,
                pipeline_id=pipeline_id,
                agent_assignments=assignments,
                start_time=time.time()
            )

            self.execution_coordinator.active_executions[execution_id] = execution

            # Execute pipeline based on mode
            if execution_mode == PipelineExecutionMode.SEQUENTIAL:
                result = await self._execute_sequential(stages, assignments, input_data)
            elif execution_mode == PipelineExecutionMode.PARALLEL:
                result = await self._execute_parallel(stages, assignments, input_data)
            else:  # HYBRID or ADAPTIVE
                result = await self._execute_adaptive(stages, assignments, input_data)

            # Update execution record
            execution.end_time = time.time()
            execution.status = "completed"
            execution.results = result
            execution.performance_metrics = self._calculate_performance_metrics(execution)

            self.execution_history.append(execution)
            return execution

        except Exception as e:
            if execution_id in self.execution_coordinator.active_executions:
                execution = self.execution_coordinator.active_executions[execution_id]
                execution.end_time = time.time()
                execution.status = "failed"
                execution.errors.append(str(e))

            logger.error(f"Pipeline execution failed: {str(e)}")
            raise

    async def _execute_sequential(self, stages: List[PipelineStage],
                                assignments: List[AgentAssignment],
                                input_data: Any) -> Dict[str, Any]:
        """Execute pipeline sequentially."""
        assignment_map = {a.stage_id: a for a in assignments}
        current_data = input_data
        results = {}

        # Sort stages by dependencies
        sorted_stages = self._topological_sort(stages)

        for stage in sorted_stages:
            if stage.stage_id in assignment_map:
                assignment = assignment_map[stage.stage_id]
                result = await self.execution_coordinator.execute_stage(
                    stage, assignment, current_data, self.communication_manager
                )
                results[stage.stage_id] = result
                current_data = result

        return results

    async def _execute_parallel(self, stages: List[PipelineStage],
                              assignments: List[AgentAssignment],
                              input_data: Any) -> Dict[str, Any]:
        """Execute pipeline in parallel where possible."""
        assignment_map = {a.stage_id: a for a in assignments}
        results = {}

        # Group stages by dependency level
        dependency_levels = self._group_stages_by_dependency_level(stages)

        for level_stages in dependency_levels:
            # Execute all stages at this level in parallel
            tasks = []
            for stage in level_stages:
                if stage.stage_id in assignment_map:
                    assignment = assignment_map[stage.stage_id]

                    # Collect input data from dependencies
                    stage_input = input_data
                    if stage.dependencies:
                        stage_input = {
                            dep_id: results.get(dep_id, {})
                            for dep_id in stage.dependencies
                        }

                    task = self.execution_coordinator.execute_stage(
                        stage, assignment, stage_input, self.communication_manager
                    )
                    tasks.append((stage.stage_id, task))

            # Wait for all tasks to complete
            for stage_id, task in tasks:
                try:
                    result = await task
                    results[stage_id] = result
                except Exception as e:
                    logger.error(f"Stage {stage_id} failed: {str(e)}")
                    results[stage_id] = {'error': str(e)}

        return results

    async def _execute_adaptive(self, stages: List[PipelineStage],
                              assignments: List[AgentAssignment],
                              input_data: Any) -> Dict[str, Any]:
        """Execute pipeline adaptively based on stage characteristics."""
        # Analyze stages to determine optimal execution strategy
        parallel_stages = []
        sequential_stages = []

        for stage in stages:
            if (len(stage.dependencies) <= 1 and
                stage.stage_type in [PipelineStageType.ANALYSIS, PipelineStageType.TRANSFORMATION]):
                parallel_stages.append(stage)
            else:
                sequential_stages.append(stage)

        # Execute parallel stages first
        parallel_results = {}
        if parallel_stages:
            parallel_assignments = [a for a in assignments if a.stage_id in [s.stage_id for s in parallel_stages]]
            parallel_results = await self._execute_parallel(parallel_stages, parallel_assignments, input_data)

        # Execute sequential stages
        sequential_results = {}
        if sequential_stages:
            sequential_assignments = [a for a in assignments if a.stage_id in [s.stage_id for s in sequential_stages]]
            # Use parallel results as input for sequential stages
            sequential_input = {**parallel_results, 'original': input_data}
            sequential_results = await self._execute_sequential(sequential_stages, sequential_assignments, sequential_input)

        return {**parallel_results, **sequential_results}

    def _topological_sort(self, stages: List[PipelineStage]) -> List[PipelineStage]:
        """Sort stages topologically based on dependencies."""
        # Build dependency graph
        graph = {stage.stage_id: set(stage.dependencies) for stage in stages}
        stage_map = {stage.stage_id: stage for stage in stages}

        # Kahn's algorithm
        in_degree = {stage_id: len(deps) for stage_id, deps in graph.items()}
        queue = deque([stage_id for stage_id, degree in in_degree.items() if degree == 0])
        result = []

        while queue:
            current = queue.popleft()
            result.append(stage_map[current])

            for stage_id, deps in graph.items():
                if current in deps:
                    in_degree[stage_id] -= 1
                    if in_degree[stage_id] == 0:
                        queue.append(stage_id)

        return result

    def _group_stages_by_dependency_level(self, stages: List[PipelineStage]) -> List[List[PipelineStage]]:
        """Group stages by their dependency level."""
        levels = []
        remaining_stages = stages.copy()
        processed = set()

        while remaining_stages:
            current_level = []
            for stage in remaining_stages[:]:
                # Check if all dependencies are processed
                if all(dep in processed for dep in stage.dependencies):
                    current_level.append(stage)
                    remaining_stages.remove(stage)
                    processed.add(stage.stage_id)

            if current_level:
                levels.append(current_level)
            else:
                # Handle circular dependencies by taking stages with minimum dependencies
                min_deps = min(len(stage.dependencies) for stage in remaining_stages)
                current_level = [stage for stage in remaining_stages if len(stage.dependencies) == min_deps]
                for stage in current_level:
                    remaining_stages.remove(stage)
                    processed.add(stage.stage_id)
                levels.append(current_level)

        return levels

    def _calculate_performance_metrics(self, execution: PipelineExecution) -> Dict[str, Any]:
        """Calculate performance metrics for executed pipeline."""
        execution_time = execution.end_time - execution.start_time

        metrics = {
            'execution_time': execution_time,
            'stages_count': len(execution.agent_assignments),
            'agents_used': len(set(a.agent_id for a in execution.agent_assignments)),
            'success_rate': 1.0 if execution.status == "completed" else 0.0,
            'average_capability_match': sum(a.capability_match_score for a in execution.agent_assignments) / len(execution.agent_assignments),
            'error_count': len(execution.errors)
        }

        return metrics

    async def _run_in_executor(self, func, *args, **kwargs):
        """Run function in thread executor."""
        loop = asyncio.get_event_loop()
        with ThreadPoolExecutor() as executor:
            return await loop.run_in_executor(executor, func, *args, **kwargs)

    def get_execution_statistics(self) -> Dict[str, Any]:
        """Get execution statistics."""
        if not self.execution_history:
            return {'message': 'No executions recorded'}

        total_executions = len(self.execution_history)
        successful_executions = sum(1 for e in self.execution_history if e.status == "completed")

        avg_execution_time = sum(
            (e.end_time - e.start_time) for e in self.execution_history if e.end_time
        ) / len([e for e in self.execution_history if e.end_time])

        agent_usage = defaultdict(int)
        for execution in self.execution_history:
            for assignment in execution.agent_assignments:
                agent_usage[assignment.agent_id] += 1

        return {
            'total_executions': total_executions,
            'successful_executions': successful_executions,
            'success_rate': successful_executions / total_executions,
            'average_execution_time': avg_execution_time,
            'most_used_agents': dict(sorted(agent_usage.items(), key=lambda x: x[1], reverse=True)[:5]),
            'available_agents_count': len(self.available_agents),
            'integration_status': {
                'agent_discovery': AGENT_DISCOVERY_AVAILABLE,
                'flexible_registry': FLEXIBLE_REGISTRY_AVAILABLE,
                'dynamic_routing': DYNAMIC_ROUTING_AVAILABLE,
                'trap_integration': TRAP_INTEGRATION_AVAILABLE,
                'quota_management': QUOTA_MANAGEMENT_AVAILABLE,
                'consensus_system': CONSENSUS_AVAILABLE
            }
        }

async def main():
    """Main function to demonstrate the universal execution pipeline."""
    logging.basicConfig(level=logging.INFO)

    pipeline = UniversalExecutionPipeline()

    print("=== Universal Execution Pipeline Demo ===")

    # Discover available agents
    print("\n1. Discovering available agents...")
    agents = await pipeline.discover_available_agents()
    print(f"Discovered {len(agents)} agents:")
    for agent_id, capability in agents.items():
        print(f"  - {agent_id}: {capability.description}")

    # Generate agent combinations
    print("\n2. Generating agent combinations...")
    combinations = pipeline.generate_agent_combinations(max_agents=3)
    print(f"Generated {len(combinations)} combinations:")
    for i, combo in enumerate(combinations[:5]):  # Show top 5
        print(f"  - Combination {i+1}: {combo.agents} (compatibility: {combo.compatibility_score:.2f})")

    # Test different execution modes with best combination
    if combinations:
        best_combination = combinations[0]
        test_input = {"data": "sample input data", "type": "test"}

        print(f"\n3. Testing execution with combination: {best_combination.agents}")

        # Test sequential execution
        print("\n   Sequential execution:")
        execution = await pipeline.execute_pipeline(
            best_combination, test_input, PipelineExecutionMode.SEQUENTIAL
        )
        print(f"   Status: {execution.status}, Time: {execution.end_time - execution.start_time:.2f}s")

        # Test parallel execution
        print("\n   Parallel execution:")
        execution = await pipeline.execute_pipeline(
            best_combination, test_input, PipelineExecutionMode.PARALLEL
        )
        print(f"   Status: {execution.status}, Time: {execution.end_time - execution.start_time:.2f}s")

        # Test adaptive execution
        print("\n   Adaptive execution:")
        execution = await pipeline.execute_pipeline(
            best_combination, test_input, PipelineExecutionMode.ADAPTIVE
        )
        print(f"   Status: {execution.status}, Time: {execution.end_time - execution.start_time:.2f}s")

    # Show statistics
    print("\n4. Execution statistics:")
    stats = pipeline.get_execution_statistics()
    for key, value in stats.items():
        print(f"   {key}: {value}")

    print("\n=== Universal Execution Pipeline Demo Complete ===")

if __name__ == "__main__":
    asyncio.run(main())