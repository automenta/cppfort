#!/usr/bin/env python3
"""
Agent Communication Protocol - Direct agent-to-agent communication using LCEL patterns.
Enables decentralized coordination without central orchestration.
"""

import asyncio
import json
import time
import uuid
from pathlib import Path
from typing import Dict, Any, List, Optional, Union, Callable, TypedDict
from datetime import datetime
from dataclasses import dataclass, field
from enum import Enum
import weakref

# Import existing LCEL patterns
from langchain_core.messages import SystemMessage, HumanMessage, ToolMessage, BaseMessage
from langchain_core.tools import tool

class MessageType(Enum):
    """Types of inter-agent messages"""
    REQUEST = "request"
    RESPONSE = "response"
    BROADCAST = "broadcast"
    NOTIFICATION = "notification"
    COLLABORATION = "collaboration"
    HANDOFF = "handoff"
    STATUS_UPDATE = "status_update"

class AgentCapability(TypedDict):
    """Agent capability descriptor"""
    name: str
    confidence: float
    token_cost_estimate: int
    preferred_providers: List[str]
    async_capable: bool

@dataclass
class AgentMessage:
    """Inter-agent message following LCEL patterns"""
    message_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    sender_id: str = ""
    recipient_id: Optional[str] = None  # None for broadcast
    message_type: MessageType = MessageType.REQUEST
    content: Union[str, Dict[str, Any]] = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)
    correlation_id: Optional[str] = None

    # LCEL-specific fields
    langchain_message: Optional[BaseMessage] = None
    tool_calls: List[Dict[str, Any]] = field(default_factory=list)
    trace_context: Dict[str, Any] = field(default_factory=dict)

@dataclass
class CommunicationChannel:
    """Communication channel for agent message passing"""
    channel_id: str
    participants: set = field(default_factory=set)
    message_queue: asyncio.Queue = field(default_factory=asyncio.Queue)
    message_history: List[AgentMessage] = field(default_factory=list)
    channel_metadata: Dict[str, Any] = field(default_factory=dict)

class AgentCommunicationProtocol:
    """
    Decentralized agent communication protocol using existing LCEL patterns.
    Enables direct agent-to-agent communication without central coordination.
    """

    def __init__(self):
        self.agent_registry: Dict[str, Dict[str, Any]] = {}
        self.channels: Dict[str, CommunicationChannel] = {}
        self.message_handlers: Dict[str, Dict[MessageType, Callable]] = {}
        self.capabilities_cache: Dict[str, List[AgentCapability]] = {}
        self.active_collaborations: Dict[str, Dict[str, Any]] = {}

        # Discovery systems
        self._discover_agents()

    def _discover_agents(self):
        """Discover available agents from existing registry systems"""
        try:
            # Try to load from flexible agent registry
            registry_file = Path(__file__).parent / "flexible_agent_registry.json"
            if registry_file.exists():
                with open(registry_file, 'r') as f:
                    registry_data = json.load(f)

                for agent_name, agent_info in registry_data.get("agents", {}).items():
                    self.register_agent(
                        agent_id=agent_name,
                        capabilities=agent_info.get("capabilities", []),
                        metadata=agent_info
                    )

            # Try to load from routing data
            routing_file = Path(__file__).parent / "dynamic_routing_data.json"
            if routing_file.exists():
                with open(routing_file, 'r') as f:
                    routing_data = json.load(f)

                # Extract agents from routing table
                for capability, agents in routing_data.get("routing_table", {}).get("capability_routing", {}).items():
                    for agent_name in agents:
                        if agent_name not in self.agent_registry:
                            self.register_agent(
                                agent_id=agent_name,
                                capabilities=[capability],
                                metadata={"discovered_from": "routing_table"}
                            )

        except Exception as e:
            print(f"Agent discovery warning: {e}")

    def register_agent(self, agent_id: str, capabilities: List[str], metadata: Dict[str, Any] = None):
        """Register an agent with the communication protocol"""
        self.agent_registry[agent_id] = {
            "agent_id": agent_id,
            "capabilities": capabilities,
            "metadata": metadata or {},
            "registered_at": time.time(),
            "last_seen": time.time(),
            "message_count": 0
        }

        # Convert capabilities to structured format
        agent_capabilities = []
        for cap in capabilities:
            if isinstance(cap, str):
                agent_capabilities.append(AgentCapability(
                    name=cap,
                    confidence=0.8,  # Default confidence
                    token_cost_estimate=1000,  # Default estimate
                    preferred_providers=["openrouter", "openai"],
                    async_capable=True
                ))
            else:
                # Already a dict/AgentCapability
                agent_capabilities.append(cap)

        self.capabilities_cache[agent_id] = agent_capabilities

    def create_channel(self, channel_id: str, initial_participants: List[str] = None) -> CommunicationChannel:
        """Create a communication channel for agent coordination"""
        channel = CommunicationChannel(
            channel_id=channel_id,
            participants=set(initial_participants or []),
            channel_metadata={
                "created_at": time.time(),
                "created_by": "communication_protocol",
                "message_count": 0
            }
        )

        self.channels[channel_id] = channel
        return channel

    def join_channel(self, agent_id: str, channel_id: str):
        """Add an agent to a communication channel"""
        if channel_id not in self.channels:
            self.create_channel(channel_id)

        self.channels[channel_id].participants.add(agent_id)

    async def send_message(self, message: AgentMessage, channel_id: str = "default"):
        """Send a message through the communication protocol"""

        # Ensure channel exists
        if channel_id not in self.channels:
            self.create_channel(channel_id)

        channel = self.channels[channel_id]

        # Add sender to channel if not present
        if message.sender_id:
            channel.participants.add(message.sender_id)

        # Update agent last seen
        if message.sender_id in self.agent_registry:
            self.agent_registry[message.sender_id]["last_seen"] = time.time()
            self.agent_registry[message.sender_id]["message_count"] += 1

        # Add to message history
        channel.message_history.append(message)
        channel.channel_metadata["message_count"] += 1

        # Queue for processing
        await channel.message_queue.put(message)

        # Handle routing based on message type
        if message.message_type == MessageType.BROADCAST:
            await self._broadcast_message(message, channel)
        elif message.recipient_id:
            await self._route_direct_message(message, channel)
        else:
            await self._route_capability_based(message, channel)

    async def _broadcast_message(self, message: AgentMessage, channel: CommunicationChannel):
        """Broadcast message to all channel participants"""
        for participant_id in channel.participants:
            if participant_id != message.sender_id:
                # Trigger message handler if registered
                if participant_id in self.message_handlers:
                    handler = self.message_handlers[participant_id].get(message.message_type)
                    if handler:
                        asyncio.create_task(handler(message))

    async def _route_direct_message(self, message: AgentMessage, channel: CommunicationChannel):
        """Route message to specific recipient"""
        if message.recipient_id in channel.participants:
            if message.recipient_id in self.message_handlers:
                handler = self.message_handlers[message.recipient_id].get(message.message_type)
                if handler:
                    asyncio.create_task(handler(message))

    async def _route_capability_based(self, message: AgentMessage, channel: CommunicationChannel):
        """Route message based on required capabilities"""
        required_capabilities = message.metadata.get("required_capabilities", [])

        if not required_capabilities:
            return

        # Find agents with matching capabilities
        matching_agents = []
        for participant_id in channel.participants:
            if participant_id == message.sender_id:
                continue

            agent_capabilities = self.capabilities_cache.get(participant_id, [])
            capability_names = [cap.name for cap in agent_capabilities]

            # Check capability overlap
            overlap = set(required_capabilities) & set(capability_names)
            if overlap:
                confidence_score = sum(
                    cap.confidence for cap in agent_capabilities
                    if cap.name in overlap
                ) / len(overlap)

                matching_agents.append((participant_id, confidence_score, len(overlap)))

        # Sort by confidence and capability count
        matching_agents.sort(key=lambda x: (x[1], x[2]), reverse=True)

        # Route to top 3 matching agents
        for agent_id, confidence, _ in matching_agents[:3]:
            if agent_id in self.message_handlers:
                handler = self.message_handlers[agent_id].get(message.message_type)
                if handler:
                    asyncio.create_task(handler(message))

    def register_message_handler(self, agent_id: str, message_type: MessageType, handler: Callable):
        """Register a message handler for an agent"""
        if agent_id not in self.message_handlers:
            self.message_handlers[agent_id] = {}

        self.message_handlers[agent_id][message_type] = handler

    async def request_collaboration(self, requester_id: str, capability: str, context: Dict[str, Any], channel_id: str = "default") -> str:
        """Request collaboration from agents with specific capability"""

        collaboration_id = str(uuid.uuid4())

        # Create collaboration message
        message = AgentMessage(
            sender_id=requester_id,
            message_type=MessageType.COLLABORATION,
            content={
                "collaboration_id": collaboration_id,
                "capability_needed": capability,
                "context": context,
                "requester": requester_id
            },
            metadata={
                "required_capabilities": [capability],
                "collaboration_id": collaboration_id
            }
        )

        # Track collaboration
        self.active_collaborations[collaboration_id] = {
            "requester_id": requester_id,
            "capability": capability,
            "context": context,
            "created_at": time.time(),
            "participants": [],
            "responses": []
        }

        await self.send_message(message, channel_id)
        return collaboration_id

    async def respond_to_collaboration(self, responder_id: str, collaboration_id: str, response: Dict[str, Any], channel_id: str = "default"):
        """Respond to a collaboration request"""

        if collaboration_id not in self.active_collaborations:
            return

        collaboration = self.active_collaborations[collaboration_id]
        collaboration["participants"].append(responder_id)
        collaboration["responses"].append({
            "responder_id": responder_id,
            "response": response,
            "timestamp": time.time()
        })

        # Send response message
        message = AgentMessage(
            sender_id=responder_id,
            recipient_id=collaboration["requester_id"],
            message_type=MessageType.RESPONSE,
            content=response,
            metadata={
                "collaboration_id": collaboration_id
            },
            correlation_id=collaboration_id
        )

        await self.send_message(message, channel_id)

    async def handoff_task(self, current_agent: str, target_capability: str, task_context: Dict[str, Any], channel_id: str = "default"):
        """Hand off a task to another agent with specific capability"""

        message = AgentMessage(
            sender_id=current_agent,
            message_type=MessageType.HANDOFF,
            content={
                "task_context": task_context,
                "handoff_reason": f"Need {target_capability} expertise",
                "original_agent": current_agent
            },
            metadata={
                "required_capabilities": [target_capability],
                "handoff": True
            }
        )

        await self.send_message(message, channel_id)

    def create_lcel_message_chain(self, agent_messages: List[AgentMessage]) -> List[BaseMessage]:
        """Convert agent messages to LCEL message chain"""
        lcel_messages = []

        for msg in agent_messages:
            if isinstance(msg.content, str):
                content = msg.content
            else:
                content = json.dumps(msg.content, indent=2)

            if msg.message_type == MessageType.REQUEST:
                lcel_messages.append(HumanMessage(content=content))
            elif msg.message_type in [MessageType.RESPONSE, MessageType.NOTIFICATION]:
                lcel_messages.append(SystemMessage(content=content))
            elif msg.tool_calls:
                # Handle tool call messages
                for tool_call in msg.tool_calls:
                    lcel_messages.append(ToolMessage(
                        content=content,
                        tool_call_id=tool_call.get("id", str(uuid.uuid4()))
                    ))

        return lcel_messages

    def get_channel_status(self, channel_id: str) -> Dict[str, Any]:
        """Get status of a communication channel"""
        if channel_id not in self.channels:
            return {"error": "Channel not found"}

        channel = self.channels[channel_id]

        return {
            "channel_id": channel_id,
            "participants": list(channel.participants),
            "message_count": len(channel.message_history),
            "last_activity": max([msg.timestamp for msg in channel.message_history], default=0),
            "queue_size": channel.message_queue.qsize(),
            "metadata": channel.channel_metadata
        }

    def export_communication_state(self) -> Dict[str, Any]:
        """Export current communication state for persistence"""
        return {
            "agent_registry": self.agent_registry,
            "capabilities_cache": {
                agent_id: [
                    {
                        "name": cap.get("name") if isinstance(cap, dict) else cap.name,
                        "confidence": cap.get("confidence", 0.8) if isinstance(cap, dict) else cap.confidence,
                        "token_cost_estimate": cap.get("token_cost_estimate", 1000) if isinstance(cap, dict) else cap.token_cost_estimate,
                        "preferred_providers": cap.get("preferred_providers", ["openrouter"]) if isinstance(cap, dict) else cap.preferred_providers,
                        "async_capable": cap.get("async_capable", True) if isinstance(cap, dict) else cap.async_capable
                    }
                    for cap in caps
                ]
                for agent_id, caps in self.capabilities_cache.items()
            },
            "active_collaborations": self.active_collaborations,
            "channel_metadata": {
                channel_id: {
                    "participants": list(channel.participants),
                    "message_count": len(channel.message_history),
                    "metadata": channel.channel_metadata
                }
                for channel_id, channel in self.channels.items()
            },
            "export_timestamp": time.time()
        }

# Global protocol instance
_protocol_instance = None

def get_communication_protocol() -> AgentCommunicationProtocol:
    """Get singleton communication protocol instance"""
    global _protocol_instance
    if _protocol_instance is None:
        _protocol_instance = AgentCommunicationProtocol()
    return _protocol_instance

# Example usage patterns following LCEL conventions
@tool
def send_agent_message(recipient: str, message: str, message_type: str = "request", metadata: Dict[str, Any] = None):
    """Send message to another agent through the communication protocol"""
    protocol = get_communication_protocol()

    agent_message = AgentMessage(
        sender_id="tool_caller",
        recipient_id=recipient,
        message_type=MessageType(message_type.lower()),
        content=message,
        metadata=metadata or {}
    )

    # Run async in event loop
    loop = asyncio.get_event_loop()
    if loop.is_running():
        asyncio.create_task(protocol.send_message(agent_message))
    else:
        loop.run_until_complete(protocol.send_message(agent_message))

    return f"Message sent to {recipient}"

@tool
def request_agent_collaboration(capability: str, context: Dict[str, Any] = None):
    """Request collaboration from agents with specific capability"""
    protocol = get_communication_protocol()

    # Run async in event loop
    loop = asyncio.get_event_loop()

    async def _request():
        return await protocol.request_collaboration(
            requester_id="tool_caller",
            capability=capability,
            context=context or {}
        )

    if loop.is_running():
        return asyncio.create_task(_request())
    else:
        return loop.run_until_complete(_request())

if __name__ == "__main__":
    # Test the communication protocol
    async def test_protocol():
        protocol = AgentCommunicationProtocol()

        # Register some test agents
        protocol.register_agent("template_agent", ["template", "parse"])
        protocol.register_agent("analysis_agent", ["analyze", "emit"])
        protocol.register_agent("consensus_agent", ["consensus", "validate"])

        # Create test channel
        channel = protocol.create_channel("test_channel", ["template_agent", "analysis_agent"])

        # Test direct message
        message = AgentMessage(
            sender_id="template_agent",
            recipient_id="analysis_agent",
            message_type=MessageType.REQUEST,
            content="Need help analyzing template error",
            metadata={"error_type": "template_parse"}
        )

        await protocol.send_message(message, "test_channel")

        # Test collaboration request
        collaboration_id = await protocol.request_collaboration(
            requester_id="analysis_agent",
            capability="consensus",
            context={"analysis_result": "Template syntax error detected"}
        )

        print(f"Protocol initialized with {len(protocol.agent_registry)} agents")
        print(f"Created collaboration: {collaboration_id}")
        print(f"Channel status: {protocol.get_channel_status('test_channel')}")

    asyncio.run(test_protocol())