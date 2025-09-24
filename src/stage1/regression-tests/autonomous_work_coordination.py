#!/usr/bin/env python3
"""
Autonomous Work Coordination System

Enables agents to coordinate their own work distribution without central control:
- Agents discover and claim available work autonomously
- Peer-to-peer negotiation for task distribution
- Dynamic load balancing based on agent capabilities
- Emergent prioritization and conflict resolution
- Adaptive work distribution patterns
- Self-organizing agent networks
- Resource-aware task allocation
- Performance-based work redistribution

Integrates with all autonomous agent components for seamless
distributed coordination and optimization.
"""

import sys
import os
import json
import time
import asyncio
import logging
import threading
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple, Set, Callable, Union
from pathlib import Path
from dataclasses import dataclass, field, asdict
from enum import Enum
from collections import defaultdict, deque, Counter
import importlib.util
import hashlib
import random

# Integration availability checks
FLEXIBLE_REGISTRY_AVAILABLE = True
COMMUNICATION_PROTOCOL_AVAILABLE = True
SHARED_STATE_AVAILABLE = True
CONSENSUS_BUILDER_AVAILABLE = True

try:
    from flexible_agent_registry import FlexibleAgentRegistry
except ImportError:
    FLEXIBLE_REGISTRY_AVAILABLE = False

try:
    from agent_communication_protocol import (
        AgentCommunicationProtocol, AgentMessage, MessageType
    )
except ImportError:
    COMMUNICATION_PROTOCOL_AVAILABLE = False

try:
    from shared_state_manager import SchemaFreeStateManager
except ImportError:
    SHARED_STATE_AVAILABLE = False

try:
    from flexible_consensus_builder import FlexibleConsensusBuilder
except ImportError:
    CONSENSUS_BUILDER_AVAILABLE = False

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/tmp/autonomous_work_coordination.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class WorkStatus(Enum):
    """Status of work items"""
    AVAILABLE = "available"
    CLAIMED = "claimed"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    ABANDONED = "abandoned"

class WorkPriority(Enum):
    """Work priority levels"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    BACKGROUND = "background"

class NegotiationState(Enum):
    """States for work negotiation"""
    INITIATED = "initiated"
    BIDDING = "bidding"
    EVALUATING = "evaluating"
    AWARDED = "awarded"
    REJECTED = "rejected"
    COMPLETED = "completed"

@dataclass
class WorkItem:
    """Represents a unit of work to be distributed"""
    work_id: str
    work_type: str
    description: str
    priority: WorkPriority
    estimated_effort: float  # In arbitrary units
    required_capabilities: List[str]
    prerequisites: List[str] = field(default_factory=list)
    status: WorkStatus = WorkStatus.AVAILABLE
    created_at: datetime = field(default_factory=datetime.now)
    deadline: Optional[datetime] = None
    claimed_by: Optional[str] = None
    claimed_at: Optional[datetime] = None
    progress: float = 0.0
    context: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            "work_id": self.work_id,
            "work_type": self.work_type,
            "description": self.description,
            "priority": self.priority.value,
            "estimated_effort": self.estimated_effort,
            "required_capabilities": self.required_capabilities,
            "prerequisites": self.prerequisites,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "deadline": self.deadline.isoformat() if self.deadline else None,
            "claimed_by": self.claimed_by,
            "claimed_at": self.claimed_at.isoformat() if self.claimed_at else None,
            "progress": self.progress,
            "context": self.context
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'WorkItem':
        """Create from dictionary"""
        return cls(
            work_id=data["work_id"],
            work_type=data["work_type"],
            description=data["description"],
            priority=WorkPriority(data["priority"]),
            estimated_effort=data["estimated_effort"],
            required_capabilities=data["required_capabilities"],
            prerequisites=data.get("prerequisites", []),
            status=WorkStatus(data["status"]),
            created_at=datetime.fromisoformat(data["created_at"]),
            deadline=datetime.fromisoformat(data["deadline"]) if data.get("deadline") else None,
            claimed_by=data.get("claimed_by"),
            claimed_at=datetime.fromisoformat(data["claimed_at"]) if data.get("claimed_at") else None,
            progress=data.get("progress", 0.0),
            context=data.get("context", {})
        )

@dataclass
class WorkBid:
    """Represents a bid for work from an agent"""
    bid_id: str
    work_id: str
    agent_id: str
    bid_score: float
    estimated_completion_time: float
    confidence: float
    resource_requirements: Dict[str, float]
    justification: str
    submitted_at: datetime = field(default_factory=datetime.now)

@dataclass
class AgentCapacity:
    """Represents an agent's current capacity and load"""
    agent_id: str
    total_capacity: float
    current_load: float
    active_work_items: List[str]
    capabilities: List[str]
    performance_metrics: Dict[str, float]
    last_updated: datetime = field(default_factory=datetime.now)

    @property
    def available_capacity(self) -> float:
        """Calculate available capacity"""
        return max(0.0, self.total_capacity - self.current_load)

    @property
    def utilization_rate(self) -> float:
        """Calculate utilization rate"""
        if self.total_capacity == 0:
            return 0.0
        return self.current_load / self.total_capacity

class WorkDiscoveryEngine:
    """Discovers available work from various sources"""

    def __init__(self, workspace_directory: str):
        self.workspace_directory = workspace_directory
        self.work_sources = []
        self.discovered_work = deque(maxlen=1000)

    def add_work_source(self, source_func: Callable[[], List[WorkItem]]):
        """Add a work discovery source"""
        self.work_sources.append(source_func)

    def discover_work(self) -> List[WorkItem]:
        """Discover available work from all sources"""
        all_work = []

        for source_func in self.work_sources:
            try:
                source_work = source_func()
                all_work.extend(source_work)
            except Exception as e:
                logger.error(f"Error discovering work from source: {e}")

        # Add to discovery history
        for work in all_work:
            self.discovered_work.append(work)

        logger.info(f"Discovered {len(all_work)} work items from {len(self.work_sources)} sources")
        return all_work

    def create_test_work_items(self) -> List[WorkItem]:
        """Create test work items for demonstration"""
        work_items = []

        # Failure analysis work
        work_items.append(WorkItem(
            work_id=f"analyze_failure_{uuid.uuid4().hex[:8]}",
            work_type="failure_analysis",
            description="Analyze captured test failures for patterns",
            priority=WorkPriority.HIGH,
            estimated_effort=2.5,
            required_capabilities=["analyze", "pattern_recognition"],
            deadline=datetime.now() + timedelta(hours=2)
        ))

        # Code generation work
        work_items.append(WorkItem(
            work_id=f"generate_code_{uuid.uuid4().hex[:8]}",
            work_type="code_generation",
            description="Generate test cases for discovered patterns",
            priority=WorkPriority.MEDIUM,
            estimated_effort=3.0,
            required_capabilities=["generate", "template"],
            prerequisites=["analyze_failure"]
        ))

        # Remediation work
        work_items.append(WorkItem(
            work_id=f"remediate_issue_{uuid.uuid4().hex[:8]}",
            work_type="remediation",
            description="Apply automated fixes to failed components",
            priority=WorkPriority.CRITICAL,
            estimated_effort=1.5,
            required_capabilities=["remediate", "trace"],
            deadline=datetime.now() + timedelta(minutes=30)
        ))

        # Pattern learning work
        work_items.append(WorkItem(
            work_id=f"learn_patterns_{uuid.uuid4().hex[:8]}",
            work_type="pattern_learning",
            description="Update pattern database with new observations",
            priority=WorkPriority.BACKGROUND,
            estimated_effort=1.0,
            required_capabilities=["parse", "emit"]
        ))

        return work_items

class WorkNegotiationEngine:
    """Handles peer-to-peer work negotiation between agents"""

    def __init__(self, agent_id: str):
        self.agent_id = agent_id
        self.active_negotiations = {}
        self.bid_history = []
        self.negotiation_strategies = {}

    def initiate_work_negotiation(
        self,
        work_item: WorkItem,
        candidate_agents: List[str]
    ) -> str:
        """Initiate negotiation for a work item"""
        negotiation_id = f"nego_{work_item.work_id}_{uuid.uuid4().hex[:8]}"

        negotiation = {
            "negotiation_id": negotiation_id,
            "work_item": work_item,
            "state": NegotiationState.INITIATED,
            "candidate_agents": candidate_agents,
            "bids": [],
            "initiated_at": datetime.now(),
            "deadline": datetime.now() + timedelta(minutes=5)  # 5 min negotiation window
        }

        self.active_negotiations[negotiation_id] = negotiation
        logger.info(f"Initiated negotiation {negotiation_id} for work {work_item.work_id}")

        return negotiation_id

    def submit_bid(
        self,
        negotiation_id: str,
        agent_capacity: AgentCapacity,
        performance_history: Dict[str, float]
    ) -> Optional[WorkBid]:
        """Submit a bid for work"""
        if negotiation_id not in self.active_negotiations:
            return None

        negotiation = self.active_negotiations[negotiation_id]
        work_item = negotiation["work_item"]

        # Calculate bid score based on multiple factors
        bid_score = self._calculate_bid_score(work_item, agent_capacity, performance_history)

        if bid_score <= 0:
            return None  # Don't bid if score is too low

        bid = WorkBid(
            bid_id=f"bid_{negotiation_id}_{self.agent_id}",
            work_id=work_item.work_id,
            agent_id=self.agent_id,
            bid_score=bid_score,
            estimated_completion_time=self._estimate_completion_time(work_item, agent_capacity),
            confidence=self._calculate_confidence(work_item, agent_capacity, performance_history),
            resource_requirements=self._calculate_resource_requirements(work_item),
            justification=self._generate_bid_justification(work_item, agent_capacity, bid_score)
        )

        negotiation["bids"].append(bid)
        self.bid_history.append(bid)

        logger.info(f"Submitted bid {bid.bid_id} with score {bid_score:.2f}")
        return bid

    def _calculate_bid_score(
        self,
        work_item: WorkItem,
        agent_capacity: AgentCapacity,
        performance_history: Dict[str, float]
    ) -> float:
        """Calculate bid score based on agent fit for work"""
        score = 0.0

        # Capability matching
        required_caps = set(work_item.required_capabilities)
        agent_caps = set(agent_capacity.capabilities)
        capability_overlap = len(required_caps.intersection(agent_caps))
        capability_score = capability_overlap / len(required_caps) if required_caps else 1.0

        score += capability_score * 40.0  # 40% weight on capabilities

        # Capacity availability
        capacity_score = min(1.0, agent_capacity.available_capacity / work_item.estimated_effort)
        score += capacity_score * 20.0  # 20% weight on capacity

        # Performance history for similar work
        performance_score = performance_history.get(work_item.work_type, 0.5)
        score += performance_score * 25.0  # 25% weight on performance

        # Priority alignment (higher priority work gets preference)
        priority_weights = {
            WorkPriority.CRITICAL: 1.0,
            WorkPriority.HIGH: 0.8,
            WorkPriority.MEDIUM: 0.6,
            WorkPriority.LOW: 0.4,
            WorkPriority.BACKGROUND: 0.2
        }
        priority_score = priority_weights.get(work_item.priority, 0.5)
        score += priority_score * 10.0  # 10% weight on priority

        # Deadline urgency (bonus for availability near deadline)
        if work_item.deadline:
            time_to_deadline = (work_item.deadline - datetime.now()).total_seconds() / 3600  # hours
            urgency_score = max(0.0, 1.0 - (time_to_deadline / 24))  # Urgency increases as deadline approaches
            score += urgency_score * 5.0  # 5% weight on urgency

        return score

    def _estimate_completion_time(
        self,
        work_item: WorkItem,
        agent_capacity: AgentCapacity
    ) -> float:
        """Estimate time to complete work"""
        base_time = work_item.estimated_effort

        # Adjust for agent load
        utilization = agent_capacity.utilization_rate
        load_factor = 1.0 + utilization  # Higher load = longer time

        # Adjust for capability match
        required_caps = set(work_item.required_capabilities)
        agent_caps = set(agent_capacity.capabilities)
        capability_match = len(required_caps.intersection(agent_caps)) / len(required_caps) if required_caps else 1.0
        capability_factor = 2.0 - capability_match  # Better match = faster completion

        estimated_time = base_time * load_factor * capability_factor

        return estimated_time

    def _calculate_confidence(
        self,
        work_item: WorkItem,
        agent_capacity: AgentCapacity,
        performance_history: Dict[str, float]
    ) -> float:
        """Calculate confidence in completing the work"""
        confidence = 0.5  # Base confidence

        # Capability confidence
        required_caps = set(work_item.required_capabilities)
        agent_caps = set(agent_capacity.capabilities)
        capability_match = len(required_caps.intersection(agent_caps)) / len(required_caps) if required_caps else 1.0
        confidence += capability_match * 0.3

        # Performance confidence
        performance_score = performance_history.get(work_item.work_type, 0.5)
        confidence += performance_score * 0.2

        return min(1.0, confidence)

    def _calculate_resource_requirements(self, work_item: WorkItem) -> Dict[str, float]:
        """Calculate resource requirements for work"""
        return {
            "cpu": work_item.estimated_effort * 0.5,
            "memory": work_item.estimated_effort * 0.3,
            "time": work_item.estimated_effort
        }

    def _generate_bid_justification(
        self,
        work_item: WorkItem,
        agent_capacity: AgentCapacity,
        bid_score: float
    ) -> str:
        """Generate human-readable bid justification"""
        justifications = []

        # Capability justification
        matched_caps = set(work_item.required_capabilities).intersection(set(agent_capacity.capabilities))
        if matched_caps:
            justifications.append(f"Matching capabilities: {', '.join(matched_caps)}")

        # Capacity justification
        if agent_capacity.available_capacity >= work_item.estimated_effort:
            justifications.append("Sufficient available capacity")

        # Performance justification
        avg_performance = sum(agent_capacity.performance_metrics.values()) / len(agent_capacity.performance_metrics) if agent_capacity.performance_metrics else 0.5
        if avg_performance > 0.7:
            justifications.append("Strong performance history")

        return "; ".join(justifications) if justifications else "General agent availability"

    def evaluate_bids(self, negotiation_id: str) -> Optional[WorkBid]:
        """Evaluate bids and select winner"""
        if negotiation_id not in self.active_negotiations:
            return None

        negotiation = self.active_negotiations[negotiation_id]
        bids = negotiation["bids"]

        if not bids:
            return None

        # Select bid with highest score
        winning_bid = max(bids, key=lambda b: b.bid_score)

        negotiation["state"] = NegotiationState.AWARDED
        negotiation["winning_bid"] = winning_bid

        logger.info(f"Awarded work {negotiation['work_item'].work_id} to agent {winning_bid.agent_id}")
        return winning_bid

class AutonomousWorkCoordinator:
    """Main coordinator for autonomous work distribution"""

    def __init__(self, agent_id: str, workspace_directory: Optional[str] = None):
        self.agent_id = agent_id
        self.workspace_directory = workspace_directory or os.getcwd()

        # Core components
        self.work_discovery = WorkDiscoveryEngine(self.workspace_directory)
        self.negotiation_engine = WorkNegotiationEngine(agent_id)
        self.agent_capacity = AgentCapacity(
            agent_id=agent_id,
            total_capacity=10.0,  # Default capacity
            current_load=0.0,
            active_work_items=[],
            capabilities=["analyze", "generate", "trace"],  # Default capabilities
            performance_metrics={}
        )

        # Integration components
        self.communication_protocol = None
        self.state_manager = None
        self.consensus_builder = None
        self.agent_registry = None

        # Work tracking
        self.work_queue = deque()
        self.completed_work = []
        self.failed_work = []
        self.performance_history = defaultdict(list)

        # Coordination state
        self.peer_agents = {}
        self.coordination_active = True
        self.coordination_thread = None

        # Initialize integrations
        self._initialize_integrations()

        # Start coordination
        self._start_coordination()

    def _initialize_integrations(self):
        """Initialize integration with other autonomous systems"""
        try:
            if COMMUNICATION_PROTOCOL_AVAILABLE:
                self.communication_protocol = AgentCommunicationProtocol()
                logger.info("Initialized communication protocol integration")

            if SHARED_STATE_AVAILABLE:
                self.state_manager = SchemaFreeStateManager(
                    f"work_coordination_{self.agent_id}"
                )
                logger.info("Initialized shared state manager integration")

            if CONSENSUS_BUILDER_AVAILABLE:
                self.consensus_builder = FlexibleConsensusBuilder()
                logger.info("Initialized consensus builder integration")

            if FLEXIBLE_REGISTRY_AVAILABLE:
                self.agent_registry = FlexibleAgentRegistry(self.workspace_directory)
                self._update_capabilities_from_registry()
                logger.info("Initialized agent registry integration")

        except Exception as e:
            logger.warning(f"Some integrations not available: {e}")

    def _update_capabilities_from_registry(self):
        """Update agent capabilities from registry"""
        if self.agent_registry:
            try:
                # Try to find this agent in the registry
                registry_data = self.agent_registry.get_agent_registry()

                for agent_info in registry_data.get("agents", []):
                    if agent_info.get("agent_id") == self.agent_id:
                        capabilities = agent_info.get("capabilities", [])
                        self.agent_capacity.capabilities = capabilities
                        break
                else:
                    # Agent not in registry, use discovered capabilities
                    discovered_capabilities = self.agent_registry.get_discovered_capabilities()
                    if discovered_capabilities:
                        # Use a subset of discovered capabilities
                        self.agent_capacity.capabilities = list(discovered_capabilities.keys())[:5]

            except Exception as e:
                logger.warning(f"Could not update capabilities from registry: {e}")

    def _start_coordination(self):
        """Start coordination thread"""
        try:
            self.coordination_thread = threading.Thread(
                target=self._coordination_loop,
                daemon=True
            )
            self.coordination_thread.start()
            logger.info("Started autonomous work coordination")

        except Exception as e:
            logger.error(f"Error starting coordination: {e}")

    def _coordination_loop(self):
        """Main coordination loop"""
        while self.coordination_active:
            try:
                # Discover available work
                self._discover_and_queue_work()

                # Process work queue
                self._process_work_queue()

                # Update capacity and performance metrics
                self._update_agent_metrics()

                # Coordinate with peer agents
                self._coordinate_with_peers()

                # Clean up completed negotiations
                self._cleanup_negotiations()

                # Sleep between coordination cycles
                time.sleep(10)  # 10 second coordination cycles

            except Exception as e:
                logger.error(f"Error in coordination loop: {e}")
                time.sleep(5)  # Wait before retrying

    def _discover_and_queue_work(self):
        """Discover available work and add to queue"""
        try:
            # Add test work source if no sources configured
            if not self.work_discovery.work_sources:
                self.work_discovery.add_work_source(
                    self.work_discovery.create_test_work_items
                )

            # Discover work
            discovered_work = self.work_discovery.discover_work()

            # Add to queue if not already present
            existing_work_ids = {work.work_id for work in self.work_queue}

            for work in discovered_work:
                if work.work_id not in existing_work_ids:
                    self.work_queue.append(work)
                    logger.info(f"Queued work {work.work_id}: {work.description}")

        except Exception as e:
            logger.error(f"Error discovering work: {e}")

    def _process_work_queue(self):
        """Process items in the work queue"""
        try:
            # Process up to 3 work items per cycle to avoid overload
            for _ in range(min(3, len(self.work_queue))):
                if not self.work_queue:
                    break

                work_item = self.work_queue.popleft()

                # Check if we can handle this work
                if self._can_handle_work(work_item):
                    # Try to claim and execute work
                    self._claim_and_execute_work(work_item)
                else:
                    # Try to negotiate with peer agents
                    self._negotiate_work_with_peers(work_item)

        except Exception as e:
            logger.error(f"Error processing work queue: {e}")

    def _can_handle_work(self, work_item: WorkItem) -> bool:
        """Check if this agent can handle the work"""
        # Check capacity
        if self.agent_capacity.available_capacity < work_item.estimated_effort:
            return False

        # Check capabilities
        required_caps = set(work_item.required_capabilities)
        agent_caps = set(self.agent_capacity.capabilities)

        if not required_caps.issubset(agent_caps):
            return False

        # Check prerequisites (simplified)
        # In practice, would check if prerequisite work is completed
        return True

    def _claim_and_execute_work(self, work_item: WorkItem):
        """Claim and execute work item"""
        try:
            # Claim work
            work_item.status = WorkStatus.CLAIMED
            work_item.claimed_by = self.agent_id
            work_item.claimed_at = datetime.now()

            # Add to active work
            self.agent_capacity.active_work_items.append(work_item.work_id)
            self.agent_capacity.current_load += work_item.estimated_effort

            logger.info(f"Claimed work {work_item.work_id}")

            # Execute work (simplified simulation)
            execution_success = self._execute_work_item(work_item)

            # Update work status
            if execution_success:
                work_item.status = WorkStatus.COMPLETED
                work_item.progress = 1.0
                self.completed_work.append(work_item)
                logger.info(f"Completed work {work_item.work_id}")
            else:
                work_item.status = WorkStatus.FAILED
                self.failed_work.append(work_item)
                logger.warning(f"Failed work {work_item.work_id}")

            # Update capacity
            self.agent_capacity.active_work_items.remove(work_item.work_id)
            self.agent_capacity.current_load -= work_item.estimated_effort

            # Record performance
            self._record_performance(work_item, execution_success)

        except Exception as e:
            logger.error(f"Error claiming/executing work {work_item.work_id}: {e}")

    def _execute_work_item(self, work_item: WorkItem) -> bool:
        """Execute a work item (simplified simulation)"""
        try:
            # Simulate work execution time
            execution_time = work_item.estimated_effort * (0.5 + random.random())  # Vary execution time
            time.sleep(min(execution_time, 2.0))  # Cap sleep time for demonstration

            # Simulate success rate based on agent capabilities and work requirements
            required_caps = set(work_item.required_capabilities)
            agent_caps = set(self.agent_capacity.capabilities)
            capability_match = len(required_caps.intersection(agent_caps)) / len(required_caps) if required_caps else 1.0

            # Higher capability match = higher success rate
            success_probability = 0.7 + (capability_match * 0.2)  # 70-90% success rate

            return random.random() < success_probability

        except Exception as e:
            logger.error(f"Error executing work item: {e}")
            return False

    def _negotiate_work_with_peers(self, work_item: WorkItem):
        """Negotiate work distribution with peer agents"""
        try:
            # Discover peer agents (simplified)
            peer_agents = self._discover_peer_agents()

            if not peer_agents:
                # No peers available, put work back in queue
                self.work_queue.append(work_item)
                return

            # Initiate negotiation
            negotiation_id = self.negotiation_engine.initiate_work_negotiation(
                work_item, peer_agents
            )

            # In a real implementation, would send negotiation messages to peers
            # For demonstration, simulate peer bids
            self._simulate_peer_bids(negotiation_id)

            # Evaluate bids and award work
            winning_bid = self.negotiation_engine.evaluate_bids(negotiation_id)

            if winning_bid:
                logger.info(f"Awarded work {work_item.work_id} to peer agent {winning_bid.agent_id}")
            else:
                # No suitable bids, put work back in queue
                self.work_queue.append(work_item)
                logger.warning(f"No suitable bids for work {work_item.work_id}")

        except Exception as e:
            logger.error(f"Error negotiating work: {e}")

    def _discover_peer_agents(self) -> List[str]:
        """Discover peer agents for coordination"""
        peers = []

        try:
            if self.agent_registry:
                registry_data = self.agent_registry.get_agent_registry()
                for agent_info in registry_data.get("agents", []):
                    agent_id = agent_info.get("agent_id")
                    if agent_id and agent_id != self.agent_id:
                        peers.append(agent_id)

            # If no registry, simulate some peer agents
            if not peers:
                peers = [f"agent_{i}" for i in range(1, 4) if f"agent_{i}" != self.agent_id]

        except Exception as e:
            logger.error(f"Error discovering peer agents: {e}")

        return peers[:3]  # Limit to 3 peers for simplicity

    def _simulate_peer_bids(self, negotiation_id: str):
        """Simulate bids from peer agents (for demonstration)"""
        try:
            negotiation = self.negotiation_engine.active_negotiations.get(negotiation_id)
            if not negotiation:
                return

            work_item = negotiation["work_item"]
            candidate_agents = negotiation["candidate_agents"]

            # Simulate bids from some peer agents
            for agent_id in candidate_agents[:2]:  # Simulate 2 bids
                # Create simulated agent capacity
                simulated_capacity = AgentCapacity(
                    agent_id=agent_id,
                    total_capacity=8.0 + random.random() * 4.0,  # 8-12 capacity
                    current_load=random.random() * 4.0,  # 0-4 load
                    active_work_items=[],
                    capabilities=random.sample(
                        ["analyze", "generate", "trace", "template", "parse", "emit"],
                        random.randint(2, 4)
                    ),
                    performance_metrics={"avg_score": 0.6 + random.random() * 0.3}  # 0.6-0.9
                )

                simulated_performance = {work_item.work_type: 0.5 + random.random() * 0.4}  # 0.5-0.9

                # Create temporary negotiation engine for this peer
                temp_negotiator = WorkNegotiationEngine(agent_id)
                temp_negotiator.active_negotiations[negotiation_id] = negotiation

                # Submit bid
                bid = temp_negotiator.submit_bid(
                    negotiation_id, simulated_capacity, simulated_performance
                )

                if bid:
                    # Add bid to our negotiation
                    negotiation["bids"].append(bid)

        except Exception as e:
            logger.error(f"Error simulating peer bids: {e}")

    def _record_performance(self, work_item: WorkItem, success: bool):
        """Record performance for work type"""
        performance_score = 1.0 if success else 0.0
        self.performance_history[work_item.work_type].append({
            "score": performance_score,
            "timestamp": datetime.now().isoformat(),
            "work_id": work_item.work_id
        })

        # Update agent capacity performance metrics
        work_type_scores = [p["score"] for p in self.performance_history[work_item.work_type]]
        self.agent_capacity.performance_metrics[work_item.work_type] = sum(work_type_scores) / len(work_type_scores)

    def _update_agent_metrics(self):
        """Update agent capacity and performance metrics"""
        try:
            # Update timestamp
            self.agent_capacity.last_updated = datetime.now()

            # Calculate overall performance
            if self.agent_capacity.performance_metrics:
                overall_performance = sum(self.agent_capacity.performance_metrics.values()) / len(self.agent_capacity.performance_metrics)
                self.agent_capacity.performance_metrics["overall"] = overall_performance

            # Adjust total capacity based on performance
            # Good performance = higher capacity over time
            overall_perf = self.agent_capacity.performance_metrics.get("overall", 0.5)
            if overall_perf > 0.8:
                self.agent_capacity.total_capacity = min(15.0, self.agent_capacity.total_capacity * 1.01)
            elif overall_perf < 0.3:
                self.agent_capacity.total_capacity = max(5.0, self.agent_capacity.total_capacity * 0.99)

        except Exception as e:
            logger.error(f"Error updating agent metrics: {e}")

    def _coordinate_with_peers(self):
        """Coordinate with peer agents"""
        try:
            # Share capacity information with state manager
            if self.state_manager:
                capacity_info = {
                    "agent_id": self.agent_id,
                    "available_capacity": self.agent_capacity.available_capacity,
                    "capabilities": self.agent_capacity.capabilities,
                    "performance": self.agent_capacity.performance_metrics.get("overall", 0.5),
                    "timestamp": datetime.now().isoformat()
                }

                self.state_manager.store_data(
                    f"agent_capacity_{self.agent_id}",
                    capacity_info
                )

            # Get peer capacity information
            peer_capacities = self._get_peer_capacities()

            # Use this information for load balancing decisions
            self._analyze_load_distribution(peer_capacities)

        except Exception as e:
            logger.error(f"Error coordinating with peers: {e}")

    def _get_peer_capacities(self) -> Dict[str, Dict[str, Any]]:
        """Get capacity information from peer agents"""
        peer_capacities = {}

        try:
            if self.state_manager:
                # Query all agent capacity data
                capacity_pattern = "agent_capacity_*"
                capacity_data = self.state_manager.query_data(capacity_pattern)

                for key, data in capacity_data.items():
                    agent_id = data.get("agent_id")
                    if agent_id and agent_id != self.agent_id:
                        peer_capacities[agent_id] = data

        except Exception as e:
            logger.error(f"Error getting peer capacities: {e}")

        return peer_capacities

    def _analyze_load_distribution(self, peer_capacities: Dict[str, Dict[str, Any]]):
        """Analyze load distribution across agents"""
        try:
            if not peer_capacities:
                return

            # Calculate load distribution metrics
            my_utilization = self.agent_capacity.utilization_rate
            peer_utilizations = []

            for peer_id, peer_data in peer_capacities.items():
                peer_available = peer_data.get("available_capacity", 0)
                # Estimate utilization (simplified)
                peer_utilization = 1.0 - (peer_available / 10.0)  # Assume total capacity of 10
                peer_utilizations.append((peer_id, peer_utilization))

            # Log load distribution insights
            if peer_utilizations:
                avg_peer_utilization = sum(u[1] for u in peer_utilizations) / len(peer_utilizations)

                if my_utilization > avg_peer_utilization + 0.3:
                    logger.info("High load detected - should consider work redistribution")
                elif my_utilization < avg_peer_utilization - 0.3:
                    logger.info("Low load detected - can accept more work")

        except Exception as e:
            logger.error(f"Error analyzing load distribution: {e}")

    def _cleanup_negotiations(self):
        """Clean up completed or expired negotiations"""
        try:
            current_time = datetime.now()
            expired_negotiations = []

            for nego_id, negotiation in self.negotiation_engine.active_negotiations.items():
                deadline = negotiation.get("deadline")
                if deadline and current_time > deadline:
                    expired_negotiations.append(nego_id)

            for nego_id in expired_negotiations:
                del self.negotiation_engine.active_negotiations[nego_id]
                logger.debug(f"Cleaned up expired negotiation {nego_id}")

        except Exception as e:
            logger.error(f"Error cleaning up negotiations: {e}")

    def get_coordination_statistics(self) -> Dict[str, Any]:
        """Get comprehensive coordination statistics"""
        stats = {
            "agent_id": self.agent_id,
            "capacity_info": {
                "total_capacity": self.agent_capacity.total_capacity,
                "current_load": self.agent_capacity.current_load,
                "available_capacity": self.agent_capacity.available_capacity,
                "utilization_rate": self.agent_capacity.utilization_rate,
                "capabilities": self.agent_capacity.capabilities
            },
            "work_statistics": {
                "queued_work": len(self.work_queue),
                "active_work": len(self.agent_capacity.active_work_items),
                "completed_work": len(self.completed_work),
                "failed_work": len(self.failed_work)
            },
            "negotiation_statistics": {
                "active_negotiations": len(self.negotiation_engine.active_negotiations),
                "bid_history": len(self.negotiation_engine.bid_history)
            },
            "performance_metrics": dict(self.agent_capacity.performance_metrics),
            "coordination_active": self.coordination_active,
            "integrations": {
                "communication_protocol": COMMUNICATION_PROTOCOL_AVAILABLE,
                "shared_state": SHARED_STATE_AVAILABLE,
                "consensus_builder": CONSENSUS_BUILDER_AVAILABLE,
                "agent_registry": FLEXIBLE_REGISTRY_AVAILABLE
            }
        }

        return stats

    def shutdown(self):
        """Shutdown coordination system"""
        try:
            self.coordination_active = False

            if self.coordination_thread and self.coordination_thread.is_alive():
                self.coordination_thread.join(timeout=5.0)

            logger.info(f"Shutdown autonomous work coordinator for agent {self.agent_id}")

        except Exception as e:
            logger.error(f"Error during shutdown: {e}")

def main():
    """Main execution function for testing"""
    workspace = os.getcwd()

    # Create multiple coordinators to simulate distributed coordination
    coordinators = []

    try:
        # Create 3 agents for demonstration
        for i in range(3):
            agent_id = f"agent_{i+1}"
            coordinator = AutonomousWorkCoordinator(agent_id, workspace)
            coordinators.append(coordinator)

        print("\n" + "="*60)
        print("AUTONOMOUS WORK COORDINATION SYSTEM")
        print("="*60)

        print(f"Created {len(coordinators)} autonomous agents")
        for coordinator in coordinators:
            print(f"  - {coordinator.agent_id}: {coordinator.agent_capacity.capabilities}")

        # Let the system run for demonstration
        print("\nWork coordination is active. Monitoring for 30 seconds...")

        for i in range(6):  # 6 intervals of 5 seconds each
            time.sleep(5)

            # Print statistics every 10 seconds
            if i % 2 == 1:
                print(f"\n--- Statistics at {(i+1)*5}s ---")
                for coordinator in coordinators:
                    stats = coordinator.get_coordination_statistics()
                    work_stats = stats["work_statistics"]
                    capacity = stats["capacity_info"]

                    print(f"{coordinator.agent_id}: "
                          f"Queue:{work_stats['queued_work']} "
                          f"Active:{work_stats['active_work']} "
                          f"Done:{work_stats['completed_work']} "
                          f"Load:{capacity['utilization_rate']:.1%}")

    except KeyboardInterrupt:
        print("\nShutting down coordination system...")

    finally:
        # Shutdown all coordinators
        for coordinator in coordinators:
            coordinator.shutdown()

        # Final statistics
        print("\n" + "="*60)
        print("FINAL COORDINATION SUMMARY")
        print("="*60)

        for coordinator in coordinators:
            stats = coordinator.get_coordination_statistics()
            work_stats = stats["work_statistics"]
            performance = stats["performance_metrics"]

            print(f"\n{coordinator.agent_id}:")
            print(f"  Completed Work: {work_stats['completed_work']}")
            print(f"  Failed Work: {work_stats['failed_work']}")
            print(f"  Success Rate: {performance.get('overall', 0.0):.1%}")
            print(f"  Final Utilization: {stats['capacity_info']['utilization_rate']:.1%}")

if __name__ == "__main__":
    main()