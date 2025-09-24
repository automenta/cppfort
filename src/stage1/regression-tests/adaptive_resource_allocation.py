#!/usr/bin/env python3

import asyncio
import logging
import psutil
import time
import json
import uuid
import threading
from typing import Dict, List, Any, Optional, Callable, Union, Set, Tuple
from dataclasses import dataclass, field
from enum import Enum, auto
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
import heapq
import statistics
from pathlib import Path

# Integration availability checks
try:
    from dynamic_fallback_strategies import DynamicFallbackStrategies
    FALLBACK_AVAILABLE = True
except ImportError:
    FALLBACK_AVAILABLE = False

try:
    from adaptive_quota_management import AdaptiveQuotaManager
    QUOTA_AVAILABLE = True
except ImportError:
    QUOTA_AVAILABLE = False

try:
    from universal_execution_pipeline import UniversalExecutionPipeline
    PIPELINE_AVAILABLE = True
except ImportError:
    PIPELINE_AVAILABLE = False

try:
    from flexible_agent_registry import FlexibleAgentRegistry
    REGISTRY_AVAILABLE = True
except ImportError:
    REGISTRY_AVAILABLE = False

logger = logging.getLogger(__name__)

class ResourceType(Enum):
    """Types of system resources."""
    CPU = auto()
    MEMORY = auto()
    DISK = auto()
    NETWORK = auto()
    GPU = auto()
    QUOTA = auto()
    CONCURRENT_CONNECTIONS = auto()
    API_CALLS = auto()
    CUSTOM = auto()

class AllocationStrategy(Enum):
    """Resource allocation strategies."""
    FAIR_SHARE = auto()
    PRIORITY_BASED = auto()
    DEMAND_DRIVEN = auto()
    PREDICTIVE = auto()
    ADAPTIVE = auto()
    ELASTIC = auto()
    CONSERVATIVE = auto()

class ResourceConstraintType(Enum):
    """Types of resource constraints."""
    HARD_LIMIT = auto()
    SOFT_LIMIT = auto()
    THROTTLING = auto()
    QUOTA_LIMIT = auto()
    QUALITY_DEGRADATION = auto()

class ResourceStatus(Enum):
    """Status of resource availability."""
    ABUNDANT = auto()
    AVAILABLE = auto()
    LIMITED = auto()
    CONSTRAINED = auto()
    CRITICAL = auto()
    EXHAUSTED = auto()

@dataclass
class ResourceMetrics:
    """Current metrics for a resource."""
    resource_type: ResourceType
    total_capacity: float
    used_amount: float
    available_amount: float
    utilization_rate: float
    trend: str  # 'increasing', 'decreasing', 'stable'
    last_updated: float
    constraints: List[str] = field(default_factory=list)

@dataclass
class ResourceConstraint:
    """Definition of a resource constraint."""
    constraint_id: str
    resource_type: ResourceType
    constraint_type: ResourceConstraintType
    limit_value: float
    current_value: float
    severity: float  # 0.0 to 1.0
    active: bool = True
    adaptive_threshold: bool = True

@dataclass
class AllocationRequest:
    """Resource allocation request from an agent."""
    request_id: str
    agent_id: str
    resource_requirements: Dict[ResourceType, float]
    priority: int
    deadline: Optional[float] = None
    can_be_throttled: bool = True
    min_acceptable_allocation: Dict[ResourceType, float] = field(default_factory=dict)

@dataclass
class ResourceAllocation:
    """Allocation of resources to an agent."""
    allocation_id: str
    agent_id: str
    allocated_resources: Dict[ResourceType, float]
    allocation_strategy: AllocationStrategy
    allocation_time: float
    estimated_duration: float
    actual_usage: Dict[ResourceType, float] = field(default_factory=dict)
    efficiency_score: float = 1.0

@dataclass
class SystemConstraint:
    """System-wide constraint affecting allocation."""
    constraint_id: str
    description: str
    affected_resources: List[ResourceType]
    impact_factor: float  # 0.0 to 1.0
    temporal: bool = False
    start_time: Optional[float] = None
    end_time: Optional[float] = None

class SystemResourceMonitor:
    """Monitors system resources and constraints."""

    def __init__(self):
        self.resource_metrics = {}
        self.monitoring_active = False
        self.monitoring_interval = 1.0
        self.history_size = 100
        self.resource_history = defaultdict(deque)
        self.monitoring_task = None

    async def start_monitoring(self):
        """Start system resource monitoring."""
        self.monitoring_active = True
        self.monitoring_task = asyncio.create_task(self._monitor_resources())
        logger.info("System resource monitoring started")

    async def stop_monitoring(self):
        """Stop system resource monitoring."""
        self.monitoring_active = False
        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
        logger.info("System resource monitoring stopped")

    async def _monitor_resources(self):
        """Monitor system resources continuously."""
        while self.monitoring_active:
            try:
                await self._collect_resource_metrics()
                await asyncio.sleep(self.monitoring_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Resource monitoring error: {e}")
                await asyncio.sleep(self.monitoring_interval)

    async def _collect_resource_metrics(self):
        """Collect current resource metrics."""
        current_time = time.time()

        # CPU metrics
        cpu_percent = psutil.cpu_percent(interval=0.1)
        cpu_metrics = ResourceMetrics(
            resource_type=ResourceType.CPU,
            total_capacity=100.0,
            used_amount=cpu_percent,
            available_amount=100.0 - cpu_percent,
            utilization_rate=cpu_percent / 100.0,
            trend=self._calculate_trend(ResourceType.CPU, cpu_percent),
            last_updated=current_time
        )
        self.resource_metrics[ResourceType.CPU] = cpu_metrics
        self._update_history(ResourceType.CPU, cpu_percent)

        # Memory metrics
        memory = psutil.virtual_memory()
        memory_percent = memory.percent
        memory_metrics = ResourceMetrics(
            resource_type=ResourceType.MEMORY,
            total_capacity=memory.total / (1024**3),  # GB
            used_amount=memory.used / (1024**3),  # GB
            available_amount=memory.available / (1024**3),  # GB
            utilization_rate=memory_percent / 100.0,
            trend=self._calculate_trend(ResourceType.MEMORY, memory_percent),
            last_updated=current_time
        )
        self.resource_metrics[ResourceType.MEMORY] = memory_metrics
        self._update_history(ResourceType.MEMORY, memory_percent)

        # Disk metrics
        disk = psutil.disk_usage('/')
        disk_percent = (disk.used / disk.total) * 100
        disk_metrics = ResourceMetrics(
            resource_type=ResourceType.DISK,
            total_capacity=disk.total / (1024**3),  # GB
            used_amount=disk.used / (1024**3),  # GB
            available_amount=disk.free / (1024**3),  # GB
            utilization_rate=disk_percent / 100.0,
            trend=self._calculate_trend(ResourceType.DISK, disk_percent),
            last_updated=current_time
        )
        self.resource_metrics[ResourceType.DISK] = disk_metrics
        self._update_history(ResourceType.DISK, disk_percent)

        # Network metrics (simplified)
        network = psutil.net_io_counters()
        network_usage = (network.bytes_sent + network.bytes_recv) / (1024**2)  # MB
        network_metrics = ResourceMetrics(
            resource_type=ResourceType.NETWORK,
            total_capacity=1000.0,  # Assume 1GB/s capacity
            used_amount=network_usage,
            available_amount=1000.0 - network_usage,
            utilization_rate=min(1.0, network_usage / 1000.0),
            trend=self._calculate_trend(ResourceType.NETWORK, network_usage),
            last_updated=current_time
        )
        self.resource_metrics[ResourceType.NETWORK] = network_metrics
        self._update_history(ResourceType.NETWORK, network_usage)

    def _update_history(self, resource_type: ResourceType, value: float):
        """Update resource history for trend calculation."""
        history = self.resource_history[resource_type]
        history.append(value)
        if len(history) > self.history_size:
            history.popleft()

    def _calculate_trend(self, resource_type: ResourceType, current_value: float) -> str:
        """Calculate trend for resource usage."""
        history = self.resource_history[resource_type]
        if len(history) < 5:
            return 'stable'

        recent_values = list(history)[-5:]
        older_values = list(history)[-10:-5] if len(history) >= 10 else recent_values

        recent_avg = sum(recent_values) / len(recent_values)
        older_avg = sum(older_values) / len(older_values)

        diff = recent_avg - older_avg
        threshold = 2.0  # 2% change threshold

        if abs(diff) < threshold:
            return 'stable'
        elif diff > 0:
            return 'increasing'
        else:
            return 'decreasing'

    def get_resource_status(self, resource_type: ResourceType) -> ResourceStatus:
        """Get current status of a resource."""
        metrics = self.resource_metrics.get(resource_type)
        if not metrics:
            return ResourceStatus.AVAILABLE

        utilization = metrics.utilization_rate

        if utilization < 0.3:
            return ResourceStatus.ABUNDANT
        elif utilization < 0.6:
            return ResourceStatus.AVAILABLE
        elif utilization < 0.8:
            return ResourceStatus.LIMITED
        elif utilization < 0.95:
            return ResourceStatus.CONSTRAINED
        elif utilization < 1.0:
            return ResourceStatus.CRITICAL
        else:
            return ResourceStatus.EXHAUSTED

    def get_all_metrics(self) -> Dict[ResourceType, ResourceMetrics]:
        """Get all current resource metrics."""
        return self.resource_metrics.copy()

class ConstraintDetector:
    """Detects and manages system constraints."""

    def __init__(self, resource_monitor: SystemResourceMonitor):
        self.resource_monitor = resource_monitor
        self.active_constraints = {}
        self.constraint_history = []
        self.detection_rules = self._initialize_detection_rules()

    def _initialize_detection_rules(self) -> Dict[str, Callable]:
        """Initialize constraint detection rules."""
        return {
            'cpu_exhaustion': self._detect_cpu_exhaustion,
            'memory_pressure': self._detect_memory_pressure,
            'disk_space_low': self._detect_disk_space_low,
            'network_congestion': self._detect_network_congestion,
            'resource_trend_critical': self._detect_critical_trends,
            'system_overload': self._detect_system_overload
        }

    async def detect_constraints(self) -> List[ResourceConstraint]:
        """Detect active resource constraints."""
        detected_constraints = []

        for rule_name, rule_function in self.detection_rules.items():
            try:
                constraint = await rule_function()
                if constraint:
                    detected_constraints.append(constraint)
                    self.active_constraints[constraint.constraint_id] = constraint
            except Exception as e:
                logger.error(f"Constraint detection rule {rule_name} failed: {e}")

        # Clean up resolved constraints
        self._cleanup_resolved_constraints()

        return detected_constraints

    async def _detect_cpu_exhaustion(self) -> Optional[ResourceConstraint]:
        """Detect CPU exhaustion constraint."""
        cpu_metrics = self.resource_monitor.resource_metrics.get(ResourceType.CPU)
        if not cpu_metrics:
            return None

        if cpu_metrics.utilization_rate > 0.9 and cpu_metrics.trend == 'increasing':
            return ResourceConstraint(
                constraint_id='cpu_exhaustion',
                resource_type=ResourceType.CPU,
                constraint_type=ResourceConstraintType.HARD_LIMIT,
                limit_value=100.0,
                current_value=cpu_metrics.used_amount,
                severity=min(1.0, cpu_metrics.utilization_rate)
            )
        return None

    async def _detect_memory_pressure(self) -> Optional[ResourceConstraint]:
        """Detect memory pressure constraint."""
        memory_metrics = self.resource_monitor.resource_metrics.get(ResourceType.MEMORY)
        if not memory_metrics:
            return None

        if memory_metrics.utilization_rate > 0.85:
            return ResourceConstraint(
                constraint_id='memory_pressure',
                resource_type=ResourceType.MEMORY,
                constraint_type=ResourceConstraintType.SOFT_LIMIT,
                limit_value=memory_metrics.total_capacity * 0.9,
                current_value=memory_metrics.used_amount,
                severity=memory_metrics.utilization_rate
            )
        return None

    async def _detect_disk_space_low(self) -> Optional[ResourceConstraint]:
        """Detect low disk space constraint."""
        disk_metrics = self.resource_monitor.resource_metrics.get(ResourceType.DISK)
        if not disk_metrics:
            return None

        if disk_metrics.utilization_rate > 0.9:
            return ResourceConstraint(
                constraint_id='disk_space_low',
                resource_type=ResourceType.DISK,
                constraint_type=ResourceConstraintType.HARD_LIMIT,
                limit_value=disk_metrics.total_capacity,
                current_value=disk_metrics.used_amount,
                severity=disk_metrics.utilization_rate
            )
        return None

    async def _detect_network_congestion(self) -> Optional[ResourceConstraint]:
        """Detect network congestion constraint."""
        network_metrics = self.resource_monitor.resource_metrics.get(ResourceType.NETWORK)
        if not network_metrics:
            return None

        if (network_metrics.utilization_rate > 0.8 and
            network_metrics.trend == 'increasing'):
            return ResourceConstraint(
                constraint_id='network_congestion',
                resource_type=ResourceType.NETWORK,
                constraint_type=ResourceConstraintType.THROTTLING,
                limit_value=network_metrics.total_capacity,
                current_value=network_metrics.used_amount,
                severity=network_metrics.utilization_rate
            )
        return None

    async def _detect_critical_trends(self) -> Optional[ResourceConstraint]:
        """Detect critical resource usage trends."""
        for resource_type, metrics in self.resource_monitor.resource_metrics.items():
            if (metrics.utilization_rate > 0.7 and
                metrics.trend == 'increasing'):

                # Calculate trend severity
                history = self.resource_monitor.resource_history[resource_type]
                if len(history) >= 5:
                    recent_values = list(history)[-5:]
                    trend_rate = (recent_values[-1] - recent_values[0]) / 5

                    if trend_rate > 5.0:  # 5% increase over 5 measurements
                        return ResourceConstraint(
                            constraint_id=f'critical_trend_{resource_type.name.lower()}',
                            resource_type=resource_type,
                            constraint_type=ResourceConstraintType.QUALITY_DEGRADATION,
                            limit_value=90.0,
                            current_value=metrics.used_amount,
                            severity=min(1.0, trend_rate / 10.0)
                        )
        return None

    async def _detect_system_overload(self) -> Optional[ResourceConstraint]:
        """Detect overall system overload."""
        total_utilization = 0.0
        resource_count = 0

        for resource_type in [ResourceType.CPU, ResourceType.MEMORY]:
            metrics = self.resource_monitor.resource_metrics.get(resource_type)
            if metrics:
                total_utilization += metrics.utilization_rate
                resource_count += 1

        if resource_count > 0:
            avg_utilization = total_utilization / resource_count
            if avg_utilization > 0.85:
                return ResourceConstraint(
                    constraint_id='system_overload',
                    resource_type=ResourceType.CPU,  # Representative
                    constraint_type=ResourceConstraintType.THROTTLING,
                    limit_value=100.0,
                    current_value=avg_utilization * 100,
                    severity=avg_utilization
                )
        return None

    def _cleanup_resolved_constraints(self):
        """Remove resolved constraints."""
        resolved_constraints = []

        for constraint_id, constraint in self.active_constraints.items():
            # Check if constraint is still valid
            metrics = self.resource_monitor.resource_metrics.get(constraint.resource_type)
            if metrics:
                if constraint.constraint_type == ResourceConstraintType.HARD_LIMIT:
                    if metrics.current_value < constraint.limit_value * 0.8:
                        resolved_constraints.append(constraint_id)
                elif constraint.constraint_type == ResourceConstraintType.SOFT_LIMIT:
                    if metrics.utilization_rate < 0.7:
                        resolved_constraints.append(constraint_id)

        for constraint_id in resolved_constraints:
            del self.active_constraints[constraint_id]
            logger.info(f"Constraint resolved: {constraint_id}")

    def get_active_constraints(self) -> List[ResourceConstraint]:
        """Get all currently active constraints."""
        return list(self.active_constraints.values())

class AllocationEngine:
    """Core engine for resource allocation decisions."""

    def __init__(self, resource_monitor: SystemResourceMonitor):
        self.resource_monitor = resource_monitor
        self.allocation_strategies = {
            AllocationStrategy.FAIR_SHARE: self._allocate_fair_share,
            AllocationStrategy.PRIORITY_BASED: self._allocate_priority_based,
            AllocationStrategy.DEMAND_DRIVEN: self._allocate_demand_driven,
            AllocationStrategy.PREDICTIVE: self._allocate_predictive,
            AllocationStrategy.ADAPTIVE: self._allocate_adaptive,
            AllocationStrategy.ELASTIC: self._allocate_elastic,
            AllocationStrategy.CONSERVATIVE: self._allocate_conservative
        }

        self.current_allocations = {}
        self.allocation_history = []
        self.performance_metrics = defaultdict(list)

    async def allocate_resources(self, requests: List[AllocationRequest],
                               constraints: List[ResourceConstraint],
                               strategy: AllocationStrategy = AllocationStrategy.ADAPTIVE) -> List[ResourceAllocation]:
        """Allocate resources based on requests and constraints."""
        if not requests:
            return []

        # Sort requests by priority
        sorted_requests = sorted(requests, key=lambda r: r.priority, reverse=True)

        # Get allocation strategy function
        allocation_function = self.allocation_strategies.get(
            strategy, self._allocate_adaptive
        )

        # Execute allocation
        allocations = await allocation_function(sorted_requests, constraints)

        # Record allocations
        for allocation in allocations:
            self.current_allocations[allocation.allocation_id] = allocation
            self.allocation_history.append(allocation)

        return allocations

    async def _allocate_fair_share(self, requests: List[AllocationRequest],
                                 constraints: List[ResourceConstraint]) -> List[ResourceAllocation]:
        """Allocate resources fairly among all requests."""
        allocations = []

        if not requests:
            return allocations

        # Calculate available resources per type
        available_resources = self._calculate_available_resources(constraints)

        # Calculate fair share for each resource type
        resource_shares = {}
        for resource_type in available_resources:
            total_requested = sum(
                req.resource_requirements.get(resource_type, 0.0)
                for req in requests
            )
            if total_requested > 0:
                share_ratio = min(1.0, available_resources[resource_type] / total_requested)
                resource_shares[resource_type] = share_ratio

        # Allocate resources
        for request in requests:
            allocated_resources = {}
            for resource_type, requested_amount in request.resource_requirements.items():
                share_ratio = resource_shares.get(resource_type, 1.0)
                allocated_amount = requested_amount * share_ratio
                allocated_resources[resource_type] = allocated_amount

            allocation = ResourceAllocation(
                allocation_id=str(uuid.uuid4()),
                agent_id=request.agent_id,
                allocated_resources=allocated_resources,
                allocation_strategy=AllocationStrategy.FAIR_SHARE,
                allocation_time=time.time(),
                estimated_duration=3600.0  # 1 hour default
            )
            allocations.append(allocation)

        return allocations

    async def _allocate_priority_based(self, requests: List[AllocationRequest],
                                     constraints: List[ResourceConstraint]) -> List[ResourceAllocation]:
        """Allocate resources based on priority."""
        allocations = []
        available_resources = self._calculate_available_resources(constraints)

        for request in requests:
            allocated_resources = {}
            allocation_possible = True

            for resource_type, requested_amount in request.resource_requirements.items():
                available_amount = available_resources.get(resource_type, 0.0)

                if available_amount >= requested_amount:
                    allocated_resources[resource_type] = requested_amount
                    available_resources[resource_type] -= requested_amount
                elif available_amount > 0:
                    # Partial allocation if possible
                    min_acceptable = request.min_acceptable_allocation.get(resource_type, 0.0)
                    if available_amount >= min_acceptable:
                        allocated_resources[resource_type] = available_amount
                        available_resources[resource_type] = 0.0
                    else:
                        allocation_possible = False
                        break
                else:
                    allocation_possible = False
                    break

            if allocation_possible and allocated_resources:
                allocation = ResourceAllocation(
                    allocation_id=str(uuid.uuid4()),
                    agent_id=request.agent_id,
                    allocated_resources=allocated_resources,
                    allocation_strategy=AllocationStrategy.PRIORITY_BASED,
                    allocation_time=time.time(),
                    estimated_duration=3600.0
                )
                allocations.append(allocation)

        return allocations

    async def _allocate_demand_driven(self, requests: List[AllocationRequest],
                                    constraints: List[ResourceConstraint]) -> List[ResourceAllocation]:
        """Allocate resources based on actual demand patterns."""
        allocations = []
        available_resources = self._calculate_available_resources(constraints)

        # Analyze historical demand patterns
        demand_patterns = self._analyze_demand_patterns(requests)

        for request in requests:
            allocated_resources = {}

            for resource_type, requested_amount in request.resource_requirements.items():
                # Adjust based on demand patterns
                pattern = demand_patterns.get(request.agent_id, {}).get(resource_type, 1.0)
                adjusted_amount = requested_amount * pattern

                available_amount = available_resources.get(resource_type, 0.0)
                allocated_amount = min(adjusted_amount, available_amount)

                if allocated_amount > 0:
                    allocated_resources[resource_type] = allocated_amount
                    available_resources[resource_type] -= allocated_amount

            if allocated_resources:
                allocation = ResourceAllocation(
                    allocation_id=str(uuid.uuid4()),
                    agent_id=request.agent_id,
                    allocated_resources=allocated_resources,
                    allocation_strategy=AllocationStrategy.DEMAND_DRIVEN,
                    allocation_time=time.time(),
                    estimated_duration=3600.0
                )
                allocations.append(allocation)

        return allocations

    async def _allocate_predictive(self, requests: List[AllocationRequest],
                                 constraints: List[ResourceConstraint]) -> List[ResourceAllocation]:
        """Allocate resources based on predictive models."""
        allocations = []
        available_resources = self._calculate_available_resources(constraints)

        # Predict future resource needs
        predictions = self._predict_resource_needs(requests)

        for request in requests:
            allocated_resources = {}

            for resource_type, requested_amount in request.resource_requirements.items():
                # Use prediction to adjust allocation
                predicted_need = predictions.get(request.agent_id, {}).get(resource_type, requested_amount)
                allocation_amount = min(predicted_need, available_resources.get(resource_type, 0.0))

                if allocation_amount > 0:
                    allocated_resources[resource_type] = allocation_amount
                    available_resources[resource_type] -= allocation_amount

            if allocated_resources:
                allocation = ResourceAllocation(
                    allocation_id=str(uuid.uuid4()),
                    agent_id=request.agent_id,
                    allocated_resources=allocated_resources,
                    allocation_strategy=AllocationStrategy.PREDICTIVE,
                    allocation_time=time.time(),
                    estimated_duration=3600.0
                )
                allocations.append(allocation)

        return allocations

    async def _allocate_adaptive(self, requests: List[AllocationRequest],
                               constraints: List[ResourceConstraint]) -> List[ResourceAllocation]:
        """Adaptively allocate resources based on current system state."""
        allocations = []
        available_resources = self._calculate_available_resources(constraints)

        # Determine system state
        system_state = self._assess_system_state(constraints)

        for request in requests:
            allocated_resources = {}

            # Adapt allocation based on system state
            adaptation_factor = self._calculate_adaptation_factor(system_state, constraints)

            for resource_type, requested_amount in request.resource_requirements.items():
                adapted_amount = requested_amount * adaptation_factor.get(resource_type, 1.0)
                available_amount = available_resources.get(resource_type, 0.0)
                allocated_amount = min(adapted_amount, available_amount)

                if allocated_amount > 0:
                    allocated_resources[resource_type] = allocated_amount
                    available_resources[resource_type] -= allocated_amount

            if allocated_resources:
                allocation = ResourceAllocation(
                    allocation_id=str(uuid.uuid4()),
                    agent_id=request.agent_id,
                    allocated_resources=allocated_resources,
                    allocation_strategy=AllocationStrategy.ADAPTIVE,
                    allocation_time=time.time(),
                    estimated_duration=3600.0
                )
                allocations.append(allocation)

        return allocations

    async def _allocate_elastic(self, requests: List[AllocationRequest],
                              constraints: List[ResourceConstraint]) -> List[ResourceAllocation]:
        """Elastically allocate resources with scaling capabilities."""
        allocations = []
        available_resources = self._calculate_available_resources(constraints)

        # Calculate elastic scaling factors
        scaling_factors = self._calculate_elastic_scaling(available_resources, constraints)

        for request in requests:
            allocated_resources = {}

            for resource_type, requested_amount in request.resource_requirements.items():
                scaling_factor = scaling_factors.get(resource_type, 1.0)
                scaled_amount = requested_amount * scaling_factor

                available_amount = available_resources.get(resource_type, 0.0)
                allocated_amount = min(scaled_amount, available_amount)

                if allocated_amount > 0:
                    allocated_resources[resource_type] = allocated_amount
                    available_resources[resource_type] -= allocated_amount

            if allocated_resources:
                allocation = ResourceAllocation(
                    allocation_id=str(uuid.uuid4()),
                    agent_id=request.agent_id,
                    allocated_resources=allocated_resources,
                    allocation_strategy=AllocationStrategy.ELASTIC,
                    allocation_time=time.time(),
                    estimated_duration=3600.0
                )
                allocations.append(allocation)

        return allocations

    async def _allocate_conservative(self, requests: List[AllocationRequest],
                                   constraints: List[ResourceConstraint]) -> List[ResourceAllocation]:
        """Conservatively allocate resources with safety margins."""
        allocations = []
        available_resources = self._calculate_available_resources(constraints)

        # Apply conservative safety margins
        safety_margin = 0.2  # Reserve 20% of resources
        for resource_type in available_resources:
            available_resources[resource_type] *= (1.0 - safety_margin)

        # Use priority-based allocation with reduced resources
        return await self._allocate_priority_based(requests, constraints)

    def _calculate_available_resources(self, constraints: List[ResourceConstraint]) -> Dict[ResourceType, float]:
        """Calculate available resources considering constraints."""
        available_resources = {}

        for resource_type, metrics in self.resource_monitor.resource_metrics.items():
            available_amount = metrics.available_amount

            # Apply constraints
            for constraint in constraints:
                if constraint.resource_type == resource_type and constraint.active:
                    if constraint.constraint_type == ResourceConstraintType.HARD_LIMIT:
                        max_available = constraint.limit_value - constraint.current_value
                        available_amount = min(available_amount, max_available)
                    elif constraint.constraint_type == ResourceConstraintType.SOFT_LIMIT:
                        reduction_factor = 1.0 - (constraint.severity * 0.5)
                        available_amount *= reduction_factor
                    elif constraint.constraint_type == ResourceConstraintType.THROTTLING:
                        throttle_factor = 1.0 - constraint.severity
                        available_amount *= throttle_factor

            available_resources[resource_type] = max(0.0, available_amount)

        return available_resources

    def _analyze_demand_patterns(self, current_requests: List[AllocationRequest]) -> Dict[str, Dict[ResourceType, float]]:
        """Analyze historical demand patterns for agents."""
        patterns = {}

        for request in current_requests:
            if request.agent_id not in patterns:
                patterns[request.agent_id] = {}

            # Analyze historical allocations for this agent
            agent_history = [
                alloc for alloc in self.allocation_history[-50:]
                if alloc.agent_id == request.agent_id
            ]

            if len(agent_history) >= 3:
                for resource_type in request.resource_requirements:
                    historical_usage = [
                        alloc.actual_usage.get(resource_type, 0.0)
                        for alloc in agent_history
                        if resource_type in alloc.actual_usage
                    ]

                    if historical_usage:
                        avg_usage = sum(historical_usage) / len(historical_usage)
                        requested_amount = request.resource_requirements[resource_type]
                        if requested_amount > 0:
                            usage_ratio = avg_usage / requested_amount
                            patterns[request.agent_id][resource_type] = max(0.1, min(2.0, usage_ratio))
                        else:
                            patterns[request.agent_id][resource_type] = 1.0
                    else:
                        patterns[request.agent_id][resource_type] = 1.0
            else:
                # No history, use default
                for resource_type in request.resource_requirements:
                    patterns[request.agent_id][resource_type] = 1.0

        return patterns

    def _predict_resource_needs(self, requests: List[AllocationRequest]) -> Dict[str, Dict[ResourceType, float]]:
        """Predict future resource needs based on trends."""
        predictions = {}

        for request in requests:
            predictions[request.agent_id] = {}

            for resource_type, requested_amount in request.resource_requirements.items():
                # Simple trend-based prediction
                metrics = self.resource_monitor.resource_metrics.get(resource_type)
                if metrics:
                    if metrics.trend == 'increasing':
                        prediction_factor = 1.2  # 20% increase
                    elif metrics.trend == 'decreasing':
                        prediction_factor = 0.8  # 20% decrease
                    else:
                        prediction_factor = 1.0

                    predicted_amount = requested_amount * prediction_factor
                    predictions[request.agent_id][resource_type] = predicted_amount
                else:
                    predictions[request.agent_id][resource_type] = requested_amount

        return predictions

    def _assess_system_state(self, constraints: List[ResourceConstraint]) -> str:
        """Assess overall system state."""
        if not constraints:
            return 'normal'

        critical_constraints = [c for c in constraints if c.severity > 0.8]
        moderate_constraints = [c for c in constraints if 0.5 < c.severity <= 0.8]

        if critical_constraints:
            return 'critical'
        elif len(moderate_constraints) > 2:
            return 'stressed'
        elif moderate_constraints:
            return 'constrained'
        else:
            return 'normal'

    def _calculate_adaptation_factor(self, system_state: str,
                                   constraints: List[ResourceConstraint]) -> Dict[ResourceType, float]:
        """Calculate adaptation factors based on system state."""
        base_factors = {
            'normal': 1.0,
            'constrained': 0.8,
            'stressed': 0.6,
            'critical': 0.4
        }

        base_factor = base_factors.get(system_state, 1.0)
        adaptation_factors = defaultdict(lambda: base_factor)

        # Apply resource-specific adaptations
        for constraint in constraints:
            resource_type = constraint.resource_type
            severity_factor = 1.0 - (constraint.severity * 0.5)
            current_factor = adaptation_factors[resource_type]
            adaptation_factors[resource_type] = min(current_factor, severity_factor)

        return dict(adaptation_factors)

    def _calculate_elastic_scaling(self, available_resources: Dict[ResourceType, float],
                                 constraints: List[ResourceConstraint]) -> Dict[ResourceType, float]:
        """Calculate elastic scaling factors."""
        scaling_factors = {}

        for resource_type, available_amount in available_resources.items():
            metrics = self.resource_monitor.resource_metrics.get(resource_type)
            if metrics:
                utilization = metrics.utilization_rate

                if utilization < 0.3:  # Low utilization - can scale up
                    scaling_factors[resource_type] = 1.5
                elif utilization < 0.6:  # Moderate utilization
                    scaling_factors[resource_type] = 1.2
                elif utilization < 0.8:  # High utilization
                    scaling_factors[resource_type] = 1.0
                else:  # Very high utilization - scale down
                    scaling_factors[resource_type] = 0.7
            else:
                scaling_factors[resource_type] = 1.0

        return scaling_factors

class AdaptiveResourceAllocation:
    """Main system for adaptive resource allocation."""

    def __init__(self):
        self.resource_monitor = SystemResourceMonitor()
        self.constraint_detector = ConstraintDetector(self.resource_monitor)
        self.allocation_engine = AllocationEngine(self.resource_monitor)

        self.allocation_requests_queue = asyncio.Queue()
        self.active_allocations = {}
        self.system_constraints = []

        # Integration components
        self.fallback_system = None
        self.quota_manager = None
        self.pipeline = None
        self.registry = None

        self.monitoring_task = None
        self.allocation_task = None

        self._initialize_integrations()

    def _initialize_integrations(self):
        """Initialize integrations with other systems."""
        if FALLBACK_AVAILABLE:
            try:
                self.fallback_system = DynamicFallbackStrategies()
                logger.info("Fallback system integration initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize fallback system: {e}")

        if QUOTA_AVAILABLE:
            try:
                self.quota_manager = AdaptiveQuotaManager()
                logger.info("Quota manager integration initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize quota manager: {e}")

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

    async def start_system(self):
        """Start the adaptive resource allocation system."""
        # Start resource monitoring
        await self.resource_monitor.start_monitoring()

        # Start allocation processing
        self.allocation_task = asyncio.create_task(self._process_allocations())

        # Start constraint monitoring
        self.monitoring_task = asyncio.create_task(self._monitor_constraints())

        logger.info("Adaptive resource allocation system started")

    async def stop_system(self):
        """Stop the adaptive resource allocation system."""
        # Stop monitoring
        if self.monitoring_task:
            self.monitoring_task.cancel()
        if self.allocation_task:
            self.allocation_task.cancel()

        # Stop resource monitor
        await self.resource_monitor.stop_monitoring()

        logger.info("Adaptive resource allocation system stopped")

    async def request_resources(self, agent_id: str,
                              resource_requirements: Dict[ResourceType, float],
                              priority: int = 5,
                              deadline: Optional[float] = None) -> str:
        """Request resource allocation for an agent."""
        request = AllocationRequest(
            request_id=str(uuid.uuid4()),
            agent_id=agent_id,
            resource_requirements=resource_requirements,
            priority=priority,
            deadline=deadline
        )

        await self.allocation_requests_queue.put(request)
        return request.request_id

    async def _process_allocations(self):
        """Process resource allocation requests."""
        pending_requests = []

        while True:
            try:
                # Collect requests for batch processing
                try:
                    request = await asyncio.wait_for(
                        self.allocation_requests_queue.get(), timeout=1.0
                    )
                    pending_requests.append(request)
                except asyncio.TimeoutError:
                    pass

                # Process batch if we have requests
                if pending_requests:
                    await self._process_request_batch(pending_requests)
                    pending_requests.clear()

                await asyncio.sleep(0.1)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Allocation processing error: {e}")
                await asyncio.sleep(1.0)

    async def _process_request_batch(self, requests: List[AllocationRequest]):
        """Process a batch of allocation requests."""
        # Detect current constraints
        constraints = await self.constraint_detector.detect_constraints()

        # Determine allocation strategy based on system state
        strategy = self._select_allocation_strategy(constraints)

        # Allocate resources
        allocations = await self.allocation_engine.allocate_resources(
            requests, constraints, strategy
        )

        # Store allocations
        for allocation in allocations:
            self.active_allocations[allocation.allocation_id] = allocation

        logger.info(f"Processed {len(requests)} requests, created {len(allocations)} allocations using {strategy.name}")

    def _select_allocation_strategy(self, constraints: List[ResourceConstraint]) -> AllocationStrategy:
        """Select appropriate allocation strategy based on constraints."""
        if not constraints:
            return AllocationStrategy.FAIR_SHARE

        critical_constraints = [c for c in constraints if c.severity > 0.8]

        if critical_constraints:
            return AllocationStrategy.CONSERVATIVE

        moderate_constraints = [c for c in constraints if c.severity > 0.5]

        if len(moderate_constraints) > 2:
            return AllocationStrategy.ADAPTIVE
        elif moderate_constraints:
            return AllocationStrategy.PRIORITY_BASED
        else:
            return AllocationStrategy.ELASTIC

    async def _monitor_constraints(self):
        """Monitor and respond to system constraints."""
        while True:
            try:
                # Detect constraints
                constraints = await self.constraint_detector.detect_constraints()
                self.system_constraints = constraints

                # Respond to critical constraints
                critical_constraints = [c for c in constraints if c.severity > 0.9]

                if critical_constraints:
                    await self._handle_critical_constraints(critical_constraints)

                await asyncio.sleep(5.0)  # Check every 5 seconds

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Constraint monitoring error: {e}")
                await asyncio.sleep(5.0)

    async def _handle_critical_constraints(self, constraints: List[ResourceConstraint]):
        """Handle critical system constraints."""
        logger.warning(f"Handling {len(constraints)} critical constraints")

        for constraint in constraints:
            if constraint.resource_type == ResourceType.CPU:
                await self._handle_cpu_crisis(constraint)
            elif constraint.resource_type == ResourceType.MEMORY:
                await self._handle_memory_crisis(constraint)
            elif constraint.resource_type == ResourceType.DISK:
                await self._handle_disk_crisis(constraint)

    async def _handle_cpu_crisis(self, constraint: ResourceConstraint):
        """Handle CPU resource crisis."""
        # Reduce allocations for non-critical agents
        reduced_allocations = []

        for allocation_id, allocation in self.active_allocations.items():
            if ResourceType.CPU in allocation.allocated_resources:
                current_cpu = allocation.allocated_resources[ResourceType.CPU]
                reduced_cpu = current_cpu * 0.7  # 30% reduction
                allocation.allocated_resources[ResourceType.CPU] = reduced_cpu
                reduced_allocations.append(allocation_id)

        logger.info(f"Reduced CPU allocation for {len(reduced_allocations)} agents")

    async def _handle_memory_crisis(self, constraint: ResourceConstraint):
        """Handle memory resource crisis."""
        # Force garbage collection and reduce memory allocations
        import gc
        gc.collect()

        # Reduce memory allocations
        for allocation in self.active_allocations.values():
            if ResourceType.MEMORY in allocation.allocated_resources:
                current_memory = allocation.allocated_resources[ResourceType.MEMORY]
                allocation.allocated_resources[ResourceType.MEMORY] = current_memory * 0.8

        logger.info("Applied memory crisis mitigation measures")

    async def _handle_disk_crisis(self, constraint: ResourceConstraint):
        """Handle disk space crisis."""
        # Implement disk cleanup strategies
        logger.warning(f"Disk space crisis detected: {constraint.current_value:.2f}GB used")

        # In a real implementation, this would trigger cleanup routines
        # For now, just log the crisis
        logger.info("Disk cleanup routines would be triggered here")

    def update_allocation_usage(self, allocation_id: str,
                              actual_usage: Dict[ResourceType, float]):
        """Update actual resource usage for an allocation."""
        allocation = self.active_allocations.get(allocation_id)
        if allocation:
            allocation.actual_usage = actual_usage

            # Calculate efficiency score
            total_allocated = sum(allocation.allocated_resources.values())
            total_used = sum(actual_usage.values())

            if total_allocated > 0:
                allocation.efficiency_score = min(1.0, total_used / total_allocated)

    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status."""
        resource_metrics = self.resource_monitor.get_all_metrics()
        active_constraints = self.constraint_detector.get_active_constraints()

        status = {
            'resource_metrics': {
                resource_type.name: {
                    'utilization_rate': metrics.utilization_rate,
                    'available_amount': metrics.available_amount,
                    'trend': metrics.trend,
                    'status': self.resource_monitor.get_resource_status(resource_type).name
                }
                for resource_type, metrics in resource_metrics.items()
            },
            'active_constraints': len(active_constraints),
            'critical_constraints': len([c for c in active_constraints if c.severity > 0.8]),
            'active_allocations': len(self.active_allocations),
            'total_allocations': len(self.allocation_engine.allocation_history),
            'integration_status': {
                'fallback_system': FALLBACK_AVAILABLE,
                'quota_manager': QUOTA_AVAILABLE,
                'pipeline': PIPELINE_AVAILABLE,
                'registry': REGISTRY_AVAILABLE
            }
        }

        # Add allocation efficiency metrics
        if self.active_allocations:
            efficiency_scores = [
                alloc.efficiency_score for alloc in self.active_allocations.values()
                if alloc.efficiency_score is not None
            ]
            if efficiency_scores:
                status['average_allocation_efficiency'] = sum(efficiency_scores) / len(efficiency_scores)

        return status

async def main():
    """Main function to demonstrate adaptive resource allocation."""
    logging.basicConfig(level=logging.INFO)

    allocation_system = AdaptiveResourceAllocation()

    print("=== Adaptive Resource Allocation Demo ===")

    try:
        # Start the system
        print("\n1. Starting adaptive resource allocation system...")
        await allocation_system.start_system()
        await asyncio.sleep(2.0)  # Let monitoring establish baseline

        # Submit resource requests
        print("\n2. Submitting resource allocation requests...")

        request_ids = []
        agents = ['agent_1', 'agent_2', 'agent_3', 'agent_4', 'agent_5']

        for i, agent_id in enumerate(agents):
            requirements = {
                ResourceType.CPU: 20.0 + (i * 10),
                ResourceType.MEMORY: 2.0 + (i * 0.5),
                ResourceType.NETWORK: 100.0 + (i * 50)
            }

            request_id = await allocation_system.request_resources(
                agent_id=agent_id,
                resource_requirements=requirements,
                priority=10 - i  # Higher priority for earlier agents
            )
            request_ids.append(request_id)

            print(f"   Submitted request for {agent_id}: {requirements}")

        # Wait for allocation processing
        await asyncio.sleep(3.0)

        # Show system status
        print("\n3. System status after initial allocations:")
        status = allocation_system.get_system_status()
        for key, value in status.items():
            if isinstance(value, dict):
                print(f"   {key}:")
                for sub_key, sub_value in value.items():
                    print(f"     {sub_key}: {sub_value}")
            else:
                print(f"   {key}: {value}")

        # Simulate resource usage updates
        print("\n4. Updating actual resource usage...")
        for allocation_id, allocation in list(allocation_system.active_allocations.items())[:3]:
            actual_usage = {}
            for resource_type, allocated_amount in allocation.allocated_resources.items():
                # Simulate actual usage (80-120% of allocated)
                usage_factor = 0.8 + (0.4 * hash(allocation_id) % 100 / 100)
                actual_usage[resource_type] = allocated_amount * usage_factor

            allocation_system.update_allocation_usage(allocation_id, actual_usage)
            print(f"   Updated usage for {allocation.agent_id}")

        # Monitor for a while to see constraint detection
        print("\n5. Monitoring system for constraint detection...")
        for i in range(6):
            await asyncio.sleep(2.0)
            constraints = allocation_system.constraint_detector.get_active_constraints()
            if constraints:
                print(f"   Detected {len(constraints)} constraints")
                for constraint in constraints[:3]:  # Show first 3
                    print(f"     {constraint.constraint_id}: {constraint.resource_type.name} "
                          f"(severity: {constraint.severity:.2f})")

        # Final system status
        print("\n6. Final system status:")
        final_status = allocation_system.get_system_status()
        for key, value in final_status.items():
            if not isinstance(value, dict):
                print(f"   {key}: {value}")

    finally:
        # Clean shutdown
        print("\n7. Shutting down system...")
        await allocation_system.stop_system()

    print("\n=== Adaptive Resource Allocation Demo Complete ===")

if __name__ == "__main__":
    asyncio.run(main())