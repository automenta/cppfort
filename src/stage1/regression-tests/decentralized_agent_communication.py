#!/usr/bin/env python3

import asyncio
import logging
import time
import json
import uuid
import hashlib
import random
from typing import Dict, List, Any, Optional, Callable, Union, Set, Tuple
from dataclasses import dataclass, field
from enum import Enum, auto
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
import heapq
import threading
import socket
import struct
from pathlib import Path

# Integration availability checks
try:
    from autonomous_success_criteria import AutonomousSuccessCriteria
    SUCCESS_CRITERIA_AVAILABLE = True
except ImportError:
    SUCCESS_CRITERIA_AVAILABLE = False

try:
    from autonomous_execution_monitoring import AutonomousExecutionMonitoring
    MONITORING_AVAILABLE = True
except ImportError:
    MONITORING_AVAILABLE = False

try:
    from emergent_agent_consensus import EmergentAgentConsensusSystem
    CONSENSUS_AVAILABLE = True
except ImportError:
    CONSENSUS_AVAILABLE = False

try:
    from dynamic_fallback_strategies import DynamicFallbackStrategies
    FALLBACK_AVAILABLE = True
except ImportError:
    FALLBACK_AVAILABLE = False

logger = logging.getLogger(__name__)

class MessageType(Enum):
    """Types of messages in the decentralized communication system."""
    DISCOVERY = auto()
    HEARTBEAT = auto()
    DIRECT = auto()
    BROADCAST = auto()
    MULTICAST = auto()
    GOSSIP = auto()
    CONSENSUS = auto()
    FAILURE_NOTIFICATION = auto()
    RESOURCE_REQUEST = auto()
    RESOURCE_OFFER = auto()
    TASK_DELEGATION = auto()
    STATUS_UPDATE = auto()

class CommunicationProtocol(Enum):
    """Communication protocols for agent interaction."""
    DIRECT_UDP = auto()
    GOSSIP_EPIDEMIC = auto()
    FLOODING = auto()
    RUMOR_SPREADING = auto()
    PROBABILISTIC_BROADCAST = auto()
    STRUCTURED_OVERLAY = auto()

class NodeRole(Enum):
    """Roles that nodes can take in the network."""
    PEER = auto()
    RELAY = auto()
    BOOTSTRAP = auto()
    SUPER_PEER = auto()

@dataclass
class AgentNode:
    """Represents an agent node in the communication network."""
    node_id: str
    agent_id: str
    address: str
    port: int
    role: NodeRole
    capabilities: Set[str]
    last_seen: float
    trust_score: float = 1.0
    communication_quality: float = 1.0
    message_count: int = 0
    bandwidth_usage: float = 0.0
    neighbors: Set[str] = field(default_factory=set)
    routing_table: Dict[str, str] = field(default_factory=dict)

@dataclass
class Message:
    """Represents a message in the communication system."""
    message_id: str
    sender_id: str
    recipient_ids: List[str]
    message_type: MessageType
    payload: Dict[str, Any]
    timestamp: float
    ttl: int
    hop_count: int = 0
    protocol: CommunicationProtocol = CommunicationProtocol.DIRECT_UDP
    priority: int = 5
    requires_ack: bool = False
    routing_path: List[str] = field(default_factory=list)

@dataclass
class MessageDelivery:
    """Tracks message delivery status."""
    message_id: str
    sender_id: str
    recipient_id: str
    sent_time: float
    delivered: bool = False
    delivery_time: Optional[float] = None
    attempts: int = 0
    last_attempt: float = 0.0

class NetworkTopology:
    """Manages network topology and routing information."""

    def __init__(self):
        self.nodes = {}
        self.connections = defaultdict(set)
        self.routing_tables = {}
        self.topology_version = 0
        self.update_lock = threading.Lock()

    def add_node(self, node: AgentNode):
        """Add a node to the network topology."""
        with self.update_lock:
            self.nodes[node.node_id] = node
            if node.node_id not in self.routing_tables:
                self.routing_tables[node.node_id] = {}
            self.topology_version += 1
            logger.info(f"Added node {node.node_id} to topology")

    def remove_node(self, node_id: str):
        """Remove a node from the network topology."""
        with self.update_lock:
            if node_id in self.nodes:
                del self.nodes[node_id]
                # Remove connections to this node
                for other_node in self.connections:
                    self.connections[other_node].discard(node_id)
                del self.connections[node_id]
                if node_id in self.routing_tables:
                    del self.routing_tables[node_id]
                self.topology_version += 1
                logger.info(f"Removed node {node_id} from topology")

    def add_connection(self, node1_id: str, node2_id: str):
        """Add a bidirectional connection between two nodes."""
        with self.update_lock:
            self.connections[node1_id].add(node2_id)
            self.connections[node2_id].add(node1_id)
            if node1_id in self.nodes:
                self.nodes[node1_id].neighbors.add(node2_id)
            if node2_id in self.nodes:
                self.nodes[node2_id].neighbors.add(node1_id)
            self.topology_version += 1

    def remove_connection(self, node1_id: str, node2_id: str):
        """Remove connection between two nodes."""
        with self.update_lock:
            self.connections[node1_id].discard(node2_id)
            self.connections[node2_id].discard(node1_id)
            if node1_id in self.nodes:
                self.nodes[node1_id].neighbors.discard(node2_id)
            if node2_id in self.nodes:
                self.nodes[node2_id].neighbors.discard(node1_id)
            self.topology_version += 1

    def find_route(self, from_node: str, to_node: str) -> List[str]:
        """Find route between two nodes using Dijkstra's algorithm."""
        if from_node not in self.nodes or to_node not in self.nodes:
            return []

        # Simple BFS for unweighted graph
        queue = deque([(from_node, [from_node])])
        visited = set([from_node])

        while queue:
            current_node, path = queue.popleft()

            if current_node == to_node:
                return path

            for neighbor in self.connections.get(current_node, []):
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append((neighbor, path + [neighbor]))

        return []  # No route found

    def get_neighbors(self, node_id: str) -> Set[str]:
        """Get neighbors of a node."""
        return self.connections.get(node_id, set()).copy()

    def get_network_stats(self) -> Dict[str, Any]:
        """Get network statistics."""
        total_connections = sum(len(neighbors) for neighbors in self.connections.values()) // 2
        avg_degree = total_connections * 2 / len(self.nodes) if self.nodes else 0

        return {
            'total_nodes': len(self.nodes),
            'total_connections': total_connections,
            'average_degree': avg_degree,
            'topology_version': self.topology_version
        }

class GossipProtocol:
    """Implements gossip-based communication protocol."""

    def __init__(self, node_id: str, topology: NetworkTopology):
        self.node_id = node_id
        self.topology = topology
        self.gossip_fanout = 3  # Number of nodes to gossip to
        self.gossip_probability = 0.8
        self.message_cache = {}
        self.cache_ttl = 300.0  # 5 minutes

    async def gossip_message(self, message: Message, exclude_nodes: Set[str] = None) -> List[str]:
        """Gossip a message to random subset of neighbors."""
        exclude_nodes = exclude_nodes or set()
        neighbors = self.topology.get_neighbors(self.node_id)
        available_neighbors = neighbors - exclude_nodes - {message.sender_id}

        if not available_neighbors:
            return []

        # Select random subset of neighbors for gossiping
        gossip_targets = random.sample(
            list(available_neighbors),
            min(self.gossip_fanout, len(available_neighbors))
        )

        # Only gossip with certain probability
        actual_targets = [
            target for target in gossip_targets
            if random.random() < self.gossip_probability
        ]

        # Add to message cache to prevent loops
        self.message_cache[message.message_id] = time.time()

        return actual_targets

    def should_forward_message(self, message: Message) -> bool:
        """Determine if message should be forwarded."""
        # Check if message is in cache (already seen)
        if message.message_id in self.message_cache:
            return False

        # Check TTL
        if message.ttl <= 0:
            return False

        # Check hop count
        if message.hop_count >= 10:  # Max hops
            return False

        return True

    def clean_cache(self):
        """Clean expired messages from cache."""
        current_time = time.time()
        expired_messages = [
            msg_id for msg_id, timestamp in self.message_cache.items()
            if current_time - timestamp > self.cache_ttl
        ]

        for msg_id in expired_messages:
            del self.message_cache[msg_id]

class RoutingEngine:
    """Handles message routing in the decentralized network."""

    def __init__(self, node_id: str, topology: NetworkTopology):
        self.node_id = node_id
        self.topology = topology
        self.routing_strategies = {
            CommunicationProtocol.DIRECT_UDP: self._route_direct,
            CommunicationProtocol.GOSSIP_EPIDEMIC: self._route_gossip,
            CommunicationProtocol.FLOODING: self._route_flooding,
            CommunicationProtocol.RUMOR_SPREADING: self._route_rumor,
            CommunicationProtocol.PROBABILISTIC_BROADCAST: self._route_probabilistic,
            CommunicationProtocol.STRUCTURED_OVERLAY: self._route_structured
        }

    async def route_message(self, message: Message) -> List[str]:
        """Route message based on its protocol."""
        routing_strategy = self.routing_strategies.get(
            message.protocol, self._route_direct
        )
        return await routing_strategy(message)

    async def _route_direct(self, message: Message) -> List[str]:
        """Direct routing to specific recipients."""
        next_hops = []

        for recipient_id in message.recipient_ids:
            if recipient_id == self.node_id:
                continue  # Don't route to self

            # Find direct connection or next hop
            if recipient_id in self.topology.get_neighbors(self.node_id):
                next_hops.append(recipient_id)
            else:
                # Find route through topology
                route = self.topology.find_route(self.node_id, recipient_id)
                if len(route) > 1:
                    next_hops.append(route[1])  # Next hop in route

        return list(set(next_hops))  # Remove duplicates

    async def _route_gossip(self, message: Message) -> List[str]:
        """Gossip-based routing."""
        gossip = GossipProtocol(self.node_id, self.topology)
        return await gossip.gossip_message(message)

    async def _route_flooding(self, message: Message) -> List[str]:
        """Flood message to all neighbors."""
        neighbors = self.topology.get_neighbors(self.node_id)
        return list(neighbors - {message.sender_id})  # Don't send back to sender

    async def _route_rumor(self, message: Message) -> List[str]:
        """Rumor spreading with probability."""
        neighbors = self.topology.get_neighbors(self.node_id)
        rumor_targets = []

        for neighbor in neighbors:
            if neighbor == message.sender_id:
                continue

            # Spread rumor with decreasing probability based on hop count
            probability = max(0.1, 1.0 - (message.hop_count * 0.2))
            if random.random() < probability:
                rumor_targets.append(neighbor)

        return rumor_targets

    async def _route_probabilistic(self, message: Message) -> List[str]:
        """Probabilistic broadcast routing."""
        neighbors = self.topology.get_neighbors(self.node_id)
        broadcast_probability = 0.7  # Base probability

        # Adjust probability based on network density
        network_stats = self.topology.get_network_stats()
        if network_stats['average_degree'] > 5:
            broadcast_probability *= 0.8  # Reduce in dense networks

        targets = []
        for neighbor in neighbors:
            if neighbor != message.sender_id and random.random() < broadcast_probability:
                targets.append(neighbor)

        return targets

    async def _route_structured(self, message: Message) -> List[str]:
        """Structured overlay routing (simplified DHT-like)."""
        # Simplified structured routing based on message hash
        message_hash = int(hashlib.sha256(message.message_id.encode()).hexdigest()[:8], 16)
        neighbors = list(self.topology.get_neighbors(self.node_id))

        if not neighbors:
            return []

        # Route to neighbor with closest node ID hash
        def node_distance(node_id):
            node_hash = int(hashlib.sha256(node_id.encode()).hexdigest()[:8], 16)
            return abs(message_hash - node_hash)

        closest_neighbor = min(neighbors, key=node_distance)
        return [closest_neighbor]

class MessageBuffer:
    """Buffers messages for reliable delivery."""

    def __init__(self, max_size: int = 1000):
        self.messages = {}
        self.delivery_tracking = {}
        self.max_size = max_size
        self.buffer_lock = threading.Lock()

    def add_message(self, message: Message, targets: List[str]):
        """Add message to buffer for tracking."""
        with self.buffer_lock:
            if len(self.messages) >= self.max_size:
                self._cleanup_old_messages()

            self.messages[message.message_id] = message

            for target in targets:
                delivery_key = f"{message.message_id}_{target}"
                self.delivery_tracking[delivery_key] = MessageDelivery(
                    message_id=message.message_id,
                    sender_id=message.sender_id,
                    recipient_id=target,
                    sent_time=time.time()
                )

    def mark_delivered(self, message_id: str, recipient_id: str):
        """Mark message as delivered to recipient."""
        with self.buffer_lock:
            delivery_key = f"{message_id}_{recipient_id}"
            if delivery_key in self.delivery_tracking:
                delivery = self.delivery_tracking[delivery_key]
                delivery.delivered = True
                delivery.delivery_time = time.time()

    def get_pending_deliveries(self) -> List[MessageDelivery]:
        """Get messages that need retry."""
        current_time = time.time()
        pending = []

        with self.buffer_lock:
            for delivery in self.delivery_tracking.values():
                if (not delivery.delivered and
                    current_time - delivery.last_attempt > 5.0 and  # 5 second retry interval
                    delivery.attempts < 3):  # Max 3 attempts
                    pending.append(delivery)

        return pending

    def _cleanup_old_messages(self):
        """Remove old messages from buffer."""
        current_time = time.time()
        old_threshold = 300.0  # 5 minutes

        old_messages = [
            msg_id for msg_id, msg in self.messages.items()
            if current_time - msg.timestamp > old_threshold
        ]

        for msg_id in old_messages:
            del self.messages[msg_id]
            # Remove associated delivery tracking
            to_remove = [
                key for key in self.delivery_tracking.keys()
                if key.startswith(msg_id + "_")
            ]
            for key in to_remove:
                del self.delivery_tracking[key]

class PeerDiscovery:
    """Discovers other agent nodes in the network."""

    def __init__(self, node_id: str, topology: NetworkTopology):
        self.node_id = node_id
        self.topology = topology
        self.discovery_interval = 30.0  # 30 seconds
        self.bootstrap_nodes = []
        self.discovery_active = False

    async def start_discovery(self):
        """Start peer discovery process."""
        self.discovery_active = True
        asyncio.create_task(self._discovery_loop())
        logger.info(f"Started peer discovery for node {self.node_id}")

    async def stop_discovery(self):
        """Stop peer discovery process."""
        self.discovery_active = False
        logger.info(f"Stopped peer discovery for node {self.node_id}")

    async def _discovery_loop(self):
        """Continuous peer discovery loop."""
        while self.discovery_active:
            try:
                await self._discover_peers()
                await asyncio.sleep(self.discovery_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Peer discovery error: {e}")
                await asyncio.sleep(self.discovery_interval)

    async def _discover_peers(self):
        """Discover new peers through various methods."""
        # Method 1: Ask known neighbors for their neighbors
        await self._discover_through_neighbors()

        # Method 2: Bootstrap discovery
        await self._discover_through_bootstrap()

        # Method 3: Random walk discovery
        await self._discover_through_random_walk()

    async def _discover_through_neighbors(self):
        """Discover peers through existing neighbors."""
        neighbors = self.topology.get_neighbors(self.node_id)

        for neighbor_id in list(neighbors)[:3]:  # Limit to 3 neighbors
            # In real implementation, would send discovery request
            # For simulation, randomly add some connections
            if random.random() < 0.3:  # 30% chance
                potential_peer = f"agent_{random.randint(1000, 9999)}"
                if potential_peer not in self.topology.nodes:
                    # Create simulated peer node
                    peer_node = AgentNode(
                        node_id=potential_peer,
                        agent_id=potential_peer,
                        address="127.0.0.1",
                        port=random.randint(8000, 9000),
                        role=NodeRole.PEER,
                        capabilities={'general'},
                        last_seen=time.time()
                    )
                    self.topology.add_node(peer_node)
                    self.topology.add_connection(self.node_id, potential_peer)

    async def _discover_through_bootstrap(self):
        """Discover peers through bootstrap nodes."""
        for bootstrap_node in self.bootstrap_nodes:
            # In real implementation, would contact bootstrap node
            # For simulation, create connection if not exists
            if bootstrap_node not in self.topology.get_neighbors(self.node_id):
                self.topology.add_connection(self.node_id, bootstrap_node)

    async def _discover_through_random_walk(self):
        """Discover peers through random walk."""
        if random.random() < 0.2:  # 20% chance of random walk
            neighbors = self.topology.get_neighbors(self.node_id)
            if neighbors:
                # Start random walk from a random neighbor
                start_node = random.choice(list(neighbors))
                walk_length = random.randint(2, 5)

                current_node = start_node
                for step in range(walk_length):
                    next_neighbors = self.topology.get_neighbors(current_node)
                    if next_neighbors:
                        current_node = random.choice(list(next_neighbors))
                    else:
                        break

                # Try to connect to final node in walk
                if current_node != self.node_id:
                    self.topology.add_connection(self.node_id, current_node)

class DecentralizedAgentCommunication:
    """Main system for decentralized agent-to-agent communication."""

    def __init__(self, agent_id: str, capabilities: Set[str] = None):
        self.agent_id = agent_id
        self.node_id = f"node_{agent_id}_{uuid.uuid4().hex[:8]}"

        # Core components
        self.topology = NetworkTopology()
        self.routing_engine = RoutingEngine(self.node_id, self.topology)
        self.gossip_protocol = GossipProtocol(self.node_id, self.topology)
        self.message_buffer = MessageBuffer()
        self.peer_discovery = PeerDiscovery(self.node_id, self.topology)

        # Node configuration
        self.capabilities = capabilities or {'general'}
        self.role = NodeRole.PEER
        self.trust_threshold = 0.5
        self.max_message_size = 1024 * 1024  # 1MB

        # Communication state
        self.message_handlers = {}
        self.communication_active = False
        self.message_queue = asyncio.Queue()

        # Statistics
        self.stats = {
            'messages_sent': 0,
            'messages_received': 0,
            'messages_forwarded': 0,
            'bytes_sent': 0,
            'bytes_received': 0,
            'failed_deliveries': 0
        }

        # Integration components
        self.success_criteria = None
        self.monitoring_system = None
        self.consensus_system = None
        self.fallback_system = None

        self._initialize_integrations()
        self._setup_default_handlers()

    def _initialize_integrations(self):
        """Initialize integrations with other systems."""
        if SUCCESS_CRITERIA_AVAILABLE:
            try:
                self.success_criteria = AutonomousSuccessCriteria()
                logger.info("Success criteria integration initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize success criteria: {e}")

        if MONITORING_AVAILABLE:
            try:
                self.monitoring_system = AutonomousExecutionMonitoring()
                logger.info("Monitoring system integration initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize monitoring system: {e}")

        if CONSENSUS_AVAILABLE:
            try:
                self.consensus_system = EmergentAgentConsensusSystem()
                logger.info("Consensus system integration initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize consensus system: {e}")

        if FALLBACK_AVAILABLE:
            try:
                self.fallback_system = DynamicFallbackStrategies()
                logger.info("Fallback system integration initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize fallback system: {e}")

    def _setup_default_handlers(self):
        """Setup default message handlers."""
        self.message_handlers = {
            MessageType.DISCOVERY: self._handle_discovery_message,
            MessageType.HEARTBEAT: self._handle_heartbeat_message,
            MessageType.DIRECT: self._handle_direct_message,
            MessageType.BROADCAST: self._handle_broadcast_message,
            MessageType.GOSSIP: self._handle_gossip_message,
            MessageType.FAILURE_NOTIFICATION: self._handle_failure_message,
            MessageType.RESOURCE_REQUEST: self._handle_resource_request,
            MessageType.RESOURCE_OFFER: self._handle_resource_offer,
            MessageType.TASK_DELEGATION: self._handle_task_delegation,
            MessageType.STATUS_UPDATE: self._handle_status_update
        }

    async def start_communication(self, bootstrap_nodes: List[str] = None):
        """Start the decentralized communication system."""
        if self.communication_active:
            return

        self.communication_active = True

        # Create and add own node to topology
        own_node = AgentNode(
            node_id=self.node_id,
            agent_id=self.agent_id,
            address="127.0.0.1",  # Simplified for demo
            port=8000 + hash(self.agent_id) % 1000,
            role=self.role,
            capabilities=self.capabilities,
            last_seen=time.time()
        )
        self.topology.add_node(own_node)

        # Setup bootstrap nodes
        if bootstrap_nodes:
            self.peer_discovery.bootstrap_nodes = bootstrap_nodes
            for bootstrap_node in bootstrap_nodes:
                if bootstrap_node in self.topology.nodes:
                    self.topology.add_connection(self.node_id, bootstrap_node)

        # Start components
        await self.peer_discovery.start_discovery()

        # Start message processing
        asyncio.create_task(self._message_processing_loop())
        asyncio.create_task(self._heartbeat_loop())
        asyncio.create_task(self._retry_failed_messages())

        logger.info(f"Started decentralized communication for {self.agent_id}")

    async def stop_communication(self):
        """Stop the decentralized communication system."""
        if not self.communication_active:
            return

        self.communication_active = False
        await self.peer_discovery.stop_discovery()

        logger.info(f"Stopped decentralized communication for {self.agent_id}")

    async def send_message(self, recipients: List[str], message_type: MessageType,
                          payload: Dict[str, Any], protocol: CommunicationProtocol = CommunicationProtocol.DIRECT_UDP,
                          priority: int = 5, requires_ack: bool = False) -> str:
        """Send a message to specified recipients."""
        message = Message(
            message_id=str(uuid.uuid4()),
            sender_id=self.node_id,
            recipient_ids=recipients,
            message_type=message_type,
            payload=payload,
            timestamp=time.time(),
            ttl=10,
            protocol=protocol,
            priority=priority,
            requires_ack=requires_ack
        )

        # Route message
        next_hops = await self.routing_engine.route_message(message)

        if next_hops:
            # Add to message buffer for tracking
            self.message_buffer.add_message(message, next_hops)

            # Queue message for sending
            await self.message_queue.put((message, next_hops))

            # Update statistics
            self.stats['messages_sent'] += 1
            self.stats['bytes_sent'] += len(json.dumps(message.payload))

        return message.message_id

    async def broadcast_message(self, message_type: MessageType, payload: Dict[str, Any],
                               protocol: CommunicationProtocol = CommunicationProtocol.GOSSIP_EPIDEMIC) -> str:
        """Broadcast message to all nodes in the network."""
        return await self.send_message(
            recipients=['*'],  # Broadcast to all
            message_type=message_type,
            payload=payload,
            protocol=protocol
        )

    async def send_to_capability_group(self, capability: str, message_type: MessageType,
                                     payload: Dict[str, Any]) -> str:
        """Send message to all nodes with a specific capability."""
        # Find nodes with the capability
        target_nodes = [
            node.node_id for node in self.topology.nodes.values()
            if capability in node.capabilities and node.node_id != self.node_id
        ]

        if target_nodes:
            return await self.send_message(target_nodes, message_type, payload)
        else:
            logger.warning(f"No nodes found with capability: {capability}")
            return ""

    def add_message_handler(self, message_type: MessageType, handler: Callable):
        """Add custom message handler."""
        self.message_handlers[message_type] = handler

    async def _message_processing_loop(self):
        """Process outgoing messages from the queue."""
        while self.communication_active:
            try:
                message, next_hops = await asyncio.wait_for(
                    self.message_queue.get(), timeout=1.0
                )

                # Simulate sending message to next hops
                await self._send_to_next_hops(message, next_hops)

            except asyncio.TimeoutError:
                continue
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Message processing error: {e}")

    async def _send_to_next_hops(self, message: Message, next_hops: List[str]):
        """Send message to next hop nodes."""
        for next_hop in next_hops:
            try:
                # In real implementation, would use actual network communication
                # For simulation, directly deliver to target nodes
                await self._simulate_message_delivery(message, next_hop)

            except Exception as e:
                logger.error(f"Failed to send message to {next_hop}: {e}")
                self.stats['failed_deliveries'] += 1

    async def _simulate_message_delivery(self, message: Message, target_node: str):
        """Simulate message delivery to target node."""
        # Simulate network delay
        await asyncio.sleep(random.uniform(0.01, 0.1))

        # Check if target node exists
        if target_node not in self.topology.nodes:
            logger.warning(f"Target node {target_node} not found")
            return

        # Simulate message reception at target
        received_message = Message(
            message_id=message.message_id,
            sender_id=message.sender_id,
            recipient_ids=message.recipient_ids,
            message_type=message.message_type,
            payload=message.payload,
            timestamp=message.timestamp,
            ttl=message.ttl - 1,
            hop_count=message.hop_count + 1,
            protocol=message.protocol,
            priority=message.priority,
            requires_ack=message.requires_ack,
            routing_path=message.routing_path + [self.node_id]
        )

        # Process received message
        await self._process_received_message(received_message, target_node)

        # Mark as delivered
        self.message_buffer.mark_delivered(message.message_id, target_node)

    async def _process_received_message(self, message: Message, receiving_node: str):
        """Process a received message."""
        # Update statistics
        self.stats['messages_received'] += 1
        self.stats['bytes_received'] += len(json.dumps(message.payload))

        # Check if message is for this node
        if (self.node_id in message.recipient_ids or
            '*' in message.recipient_ids):  # Broadcast

            # Handle the message
            handler = self.message_handlers.get(message.message_type)
            if handler:
                try:
                    await handler(message)
                except Exception as e:
                    logger.error(f"Message handler error: {e}")
            else:
                logger.warning(f"No handler for message type: {message.message_type}")

        # Check if message should be forwarded
        if self._should_forward_message(message):
            self.stats['messages_forwarded'] += 1

            # Route message further
            next_hops = await self.routing_engine.route_message(message)
            if next_hops:
                await self.message_queue.put((message, next_hops))

    def _should_forward_message(self, message: Message) -> bool:
        """Determine if message should be forwarded."""
        # Don't forward if TTL expired
        if message.ttl <= 0:
            return False

        # Don't forward if already processed by this node
        if self.node_id in message.routing_path:
            return False

        # Don't forward direct messages not intended for this node
        if (message.message_type == MessageType.DIRECT and
            self.node_id not in message.recipient_ids):
            return True

        # Forward broadcast and gossip messages
        if message.message_type in [MessageType.BROADCAST, MessageType.GOSSIP]:
            return True

        return False

    async def _heartbeat_loop(self):
        """Send periodic heartbeat messages."""
        while self.communication_active:
            try:
                # Send heartbeat to neighbors
                neighbors = self.topology.get_neighbors(self.node_id)
                if neighbors:
                    heartbeat_payload = {
                        'timestamp': time.time(),
                        'capabilities': list(self.capabilities),
                        'role': self.role.name,
                        'stats': self.stats.copy()
                    }

                    await self.send_message(
                        recipients=list(neighbors),
                        message_type=MessageType.HEARTBEAT,
                        payload=heartbeat_payload
                    )

                await asyncio.sleep(30.0)  # Heartbeat every 30 seconds

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Heartbeat error: {e}")
                await asyncio.sleep(30.0)

    async def _retry_failed_messages(self):
        """Retry failed message deliveries."""
        while self.communication_active:
            try:
                pending_deliveries = self.message_buffer.get_pending_deliveries()

                for delivery in pending_deliveries:
                    delivery.attempts += 1
                    delivery.last_attempt = time.time()

                    # Get original message
                    message = self.message_buffer.messages.get(delivery.message_id)
                    if message:
                        # Retry delivery
                        await self._simulate_message_delivery(message, delivery.recipient_id)

                await asyncio.sleep(10.0)  # Check every 10 seconds

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Message retry error: {e}")
                await asyncio.sleep(10.0)

    # Default message handlers
    async def _handle_discovery_message(self, message: Message):
        """Handle peer discovery message."""
        logger.info(f"Received discovery from {message.sender_id}")

        # Add sender to topology if not exists
        if message.sender_id not in self.topology.nodes:
            # Create node from discovery info
            discovery_info = message.payload
            peer_node = AgentNode(
                node_id=message.sender_id,
                agent_id=discovery_info.get('agent_id', message.sender_id),
                address=discovery_info.get('address', '127.0.0.1'),
                port=discovery_info.get('port', 8000),
                role=NodeRole[discovery_info.get('role', 'PEER')],
                capabilities=set(discovery_info.get('capabilities', [])),
                last_seen=time.time()
            )
            self.topology.add_node(peer_node)

        # Establish connection
        self.topology.add_connection(self.node_id, message.sender_id)

    async def _handle_heartbeat_message(self, message: Message):
        """Handle heartbeat message."""
        # Update node information
        if message.sender_id in self.topology.nodes:
            node = self.topology.nodes[message.sender_id]
            node.last_seen = time.time()
            node.capabilities = set(message.payload.get('capabilities', []))

    async def _handle_direct_message(self, message: Message):
        """Handle direct message."""
        logger.info(f"Received direct message from {message.sender_id}: {message.payload.get('content', '')}")

    async def _handle_broadcast_message(self, message: Message):
        """Handle broadcast message."""
        logger.info(f"Received broadcast from {message.sender_id}: {message.payload.get('content', '')}")

    async def _handle_gossip_message(self, message: Message):
        """Handle gossip message."""
        logger.info(f"Received gossip from {message.sender_id}: {message.payload.get('content', '')}")

    async def _handle_failure_message(self, message: Message):
        """Handle failure notification."""
        failed_node = message.payload.get('failed_node')
        if failed_node:
            logger.warning(f"Node failure reported: {failed_node}")
            # Remove failed node from topology
            self.topology.remove_node(failed_node)

    async def _handle_resource_request(self, message: Message):
        """Handle resource request message."""
        requested_resources = message.payload.get('resources', {})
        logger.info(f"Resource request from {message.sender_id}: {requested_resources}")

        # Check if we can provide resources
        available_resources = self._get_available_resources()
        can_provide = {}

        for resource, amount in requested_resources.items():
            if resource in available_resources and available_resources[resource] >= amount:
                can_provide[resource] = amount

        if can_provide:
            # Send resource offer
            await self.send_message(
                recipients=[message.sender_id],
                message_type=MessageType.RESOURCE_OFFER,
                payload={'resources': can_provide, 'offer_id': str(uuid.uuid4())}
            )

    async def _handle_resource_offer(self, message: Message):
        """Handle resource offer message."""
        offered_resources = message.payload.get('resources', {})
        offer_id = message.payload.get('offer_id')
        logger.info(f"Resource offer from {message.sender_id}: {offered_resources}")

    async def _handle_task_delegation(self, message: Message):
        """Handle task delegation message."""
        task_info = message.payload.get('task', {})
        logger.info(f"Task delegation from {message.sender_id}: {task_info}")

        # Process task based on capabilities
        task_type = task_info.get('type', 'general')
        if task_type in self.capabilities:
            # Accept and process task
            result = await self._process_delegated_task(task_info)

            # Send result back
            await self.send_message(
                recipients=[message.sender_id],
                message_type=MessageType.STATUS_UPDATE,
                payload={
                    'task_id': task_info.get('id'),
                    'status': 'completed',
                    'result': result
                }
            )

    async def _handle_status_update(self, message: Message):
        """Handle status update message."""
        status = message.payload.get('status')
        task_id = message.payload.get('task_id')
        logger.info(f"Status update from {message.sender_id}: Task {task_id} - {status}")

    def _get_available_resources(self) -> Dict[str, float]:
        """Get currently available resources."""
        # Simplified resource availability
        return {
            'cpu': 0.5,
            'memory': 1024.0,
            'network': 100.0
        }

    async def _process_delegated_task(self, task_info: Dict[str, Any]) -> Dict[str, Any]:
        """Process a delegated task."""
        # Simplified task processing
        task_type = task_info.get('type', 'general')
        processing_time = random.uniform(0.5, 2.0)

        await asyncio.sleep(processing_time)

        return {
            'processed_at': time.time(),
            'processing_time': processing_time,
            'success': True,
            'result_data': f"Processed {task_type} task"
        }

    def get_network_status(self) -> Dict[str, Any]:
        """Get comprehensive network status."""
        network_stats = self.topology.get_network_stats()
        neighbors = self.topology.get_neighbors(self.node_id)

        status = {
            'node_id': self.node_id,
            'agent_id': self.agent_id,
            'communication_active': self.communication_active,
            'capabilities': list(self.capabilities),
            'role': self.role.name,
            'neighbors_count': len(neighbors),
            'neighbors': list(neighbors),
            'network_stats': network_stats,
            'message_stats': self.stats.copy(),
            'integration_status': {
                'success_criteria': SUCCESS_CRITERIA_AVAILABLE,
                'monitoring_system': MONITORING_AVAILABLE,
                'consensus_system': CONSENSUS_AVAILABLE,
                'fallback_system': FALLBACK_AVAILABLE
            }
        }

        return status

    def get_topology_info(self) -> Dict[str, Any]:
        """Get network topology information."""
        return {
            'total_nodes': len(self.topology.nodes),
            'connections': {
                node_id: list(connections)
                for node_id, connections in self.topology.connections.items()
            },
            'node_roles': {
                node.node_id: node.role.name
                for node in self.topology.nodes.values()
            },
            'capabilities_distribution': self._analyze_capabilities_distribution()
        }

    def _analyze_capabilities_distribution(self) -> Dict[str, int]:
        """Analyze distribution of capabilities across nodes."""
        capability_counts = defaultdict(int)

        for node in self.topology.nodes.values():
            for capability in node.capabilities:
                capability_counts[capability] += 1

        return dict(capability_counts)

async def create_communication_network(num_agents: int = 5) -> List[DecentralizedAgentCommunication]:
    """Create a network of communicating agents for testing."""
    agents = []

    # Create agents with different capabilities
    capabilities_sets = [
        {'analysis', 'data_processing'},
        {'machine_learning', 'prediction'},
        {'communication', 'coordination'},
        {'monitoring', 'alerting'},
        {'resource_management', 'optimization'}
    ]

    for i in range(num_agents):
        agent_id = f"agent_{i+1}"
        capabilities = capabilities_sets[i % len(capabilities_sets)]

        agent_comm = DecentralizedAgentCommunication(agent_id, capabilities)
        agents.append(agent_comm)

    # Start all agents
    bootstrap_nodes = [agents[0].node_id] if agents else []

    for i, agent in enumerate(agents):
        bootstrap = bootstrap_nodes if i > 0 else []
        await agent.start_communication(bootstrap)

    # Let network stabilize
    await asyncio.sleep(2.0)

    # Create some additional connections for better connectivity
    for i in range(len(agents)):
        for j in range(i + 1, min(i + 3, len(agents))):  # Connect to next 2 agents
            agents[i].topology.add_connection(agents[i].node_id, agents[j].node_id)

    return agents

async def main():
    """Main function to demonstrate decentralized agent communication."""
    logging.basicConfig(level=logging.INFO)

    print("=== Decentralized Agent Communication Demo ===")

    # Create communication network
    print("\n1. Creating decentralized communication network...")
    agents = await create_communication_network(5)

    print(f"Created network with {len(agents)} agents")
    for agent in agents:
        status = agent.get_network_status()
        print(f"  {agent.agent_id}: {status['capabilities']} (neighbors: {status['neighbors_count']})")

    # Demonstrate different communication patterns
    print("\n2. Demonstrating communication patterns...")

    # Direct message
    await agents[0].send_message(
        recipients=[agents[1].node_id],
        message_type=MessageType.DIRECT,
        payload={'content': 'Hello from agent_1!', 'timestamp': time.time()}
    )

    # Broadcast message
    await agents[2].broadcast_message(
        message_type=MessageType.BROADCAST,
        payload={'content': 'Network-wide announcement!', 'sender': 'agent_3'}
    )

    # Capability-based messaging
    await agents[0].send_to_capability_group(
        capability='machine_learning',
        message_type=MessageType.TASK_DELEGATION,
        payload={
            'task': {
                'id': str(uuid.uuid4()),
                'type': 'machine_learning',
                'description': 'Run prediction model',
                'data': {'input': 'sample_data'}
            }
        }
    )

    # Resource request
    await agents[3].send_message(
        recipients=[agents[4].node_id],
        message_type=MessageType.RESOURCE_REQUEST,
        payload={
            'resources': {'cpu': 0.3, 'memory': 512.0},
            'duration': 300,
            'priority': 7
        }
    )

    # Wait for message propagation
    await asyncio.sleep(3.0)

    # Show network statistics
    print("\n3. Network statistics after communication:")
    for agent in agents:
        status = agent.get_network_status()
        stats = status['message_stats']
        print(f"  {agent.agent_id}:")
        print(f"    Messages sent: {stats['messages_sent']}")
        print(f"    Messages received: {stats['messages_received']}")
        print(f"    Messages forwarded: {stats['messages_forwarded']}")

    # Demonstrate gossip protocol
    print("\n4. Demonstrating gossip protocol...")
    await agents[1].send_message(
        recipients=['*'],
        message_type=MessageType.GOSSIP,
        payload={
            'content': 'Gossip: Network performing well!',
            'gossip_id': str(uuid.uuid4())
        },
        protocol=CommunicationProtocol.GOSSIP_EPIDEMIC
    )

    await asyncio.sleep(2.0)

    # Show topology information
    print("\n5. Network topology:")
    topology_info = agents[0].get_topology_info()
    print(f"  Total nodes: {topology_info['total_nodes']}")
    print(f"  Capabilities distribution: {topology_info['capabilities_distribution']}")

    # Simulate node failure and recovery
    print("\n6. Simulating node failure...")
    failed_agent = agents[2]
    failed_node_id = failed_agent.node_id

    # Notify network of failure
    await agents[0].send_message(
        recipients=['*'],
        message_type=MessageType.FAILURE_NOTIFICATION,
        payload={'failed_node': failed_node_id, 'timestamp': time.time()}
    )

    await asyncio.sleep(1.0)

    # Check network adaptation
    remaining_agents = [a for a in agents if a != failed_agent]
    print("Network status after failure:")
    for agent in remaining_agents:
        status = agent.get_network_status()
        print(f"  {agent.agent_id}: {status['neighbors_count']} neighbors")

    # Clean shutdown
    print("\n7. Shutting down communication network...")
    for agent in agents:
        await agent.stop_communication()

    print("\n=== Decentralized Agent Communication Demo Complete ===")

if __name__ == "__main__":
    asyncio.run(main())