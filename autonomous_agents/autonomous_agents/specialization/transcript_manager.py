"""Transcript-based state management inspired by Claude's meta-agent architecture.

Copyright (C) 2025 CppFort Trustless Compiler Project

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU Affero General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU Affero General Public License for more details.

You should have received a copy of the GNU Affero General Public License
along with this program.  If not, see <https://www.gnu.org/licenses/>.
"""

import json
import time
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from collections import defaultdict


@dataclass
class AgentMessage:
    """Single message in agent transcript."""
    timestamp: float
    agent_type: str
    message_type: str  # "system_prompt", "tool_call", "response", "thinking"
    content: Any
    context_id: str
    parent_context: Optional[str] = None


@dataclass
class AgentContext:
    """Isolated context for each agent, mirroring Claude's context isolation."""
    agent_type: str
    system_prompt: str
    tools_available: List[str]
    messages: List[AgentMessage]
    state: Dict[str, Any]
    created_at: float

    def add_message(self, message_type: str, content: Any, context_id: str):
        """Add message to this agent's context."""
        msg = AgentMessage(
            timestamp=time.time(),
            agent_type=self.agent_type,
            message_type=message_type,
            content=content,
            context_id=context_id
        )
        self.messages.append(msg)


class TranscriptManager:
    """Manages agent transcripts and context isolation like Claude."""

    def __init__(self, state_dir: Optional[str] = None):
        # Use .target/ hierarchy for state persistence
        if state_dir is None:
            state_dir = ".target/share/autonomous_agents/data"
        self.state_dir = Path(state_dir)
        self.state_dir.mkdir(parents=True, exist_ok=True)

        # Active agent contexts (in-memory)
        self.active_contexts: Dict[str, AgentContext] = {}

        # Global transcript log
        self.transcript: List[AgentMessage] = []

        # Agent routing based on descriptions (Claude's pattern)
        self.agent_registry: Dict[str, Dict[str, Any]] = {}

    def register_agent(self, agent_type: str, description: str,
                      system_prompt: str, tools: List[str]):
        """Register agent with description for Claude-style routing."""
        self.agent_registry[agent_type] = {
            "description": description,
            "system_prompt": system_prompt,
            "tools": tools,
            "registered_at": time.time()
        }

    def create_agent_context(self, agent_type: str, context_id: str) -> AgentContext:
        """Create isolated context for agent (mirrors Claude's context isolation)."""
        if agent_type not in self.agent_registry:
            raise ValueError(f"Agent type {agent_type} not registered")

        registry_entry = self.agent_registry[agent_type]
        context = AgentContext(
            agent_type=agent_type,
            system_prompt=registry_entry["system_prompt"],
            tools_available=registry_entry["tools"],
            messages=[],
            state={},
            created_at=time.time()
        )

        self.active_contexts[context_id] = context
        return context

    def delegate_to_agent(self, agent_type: str, task_prompt: str,
                         context_id: str, parent_context: str = None) -> Dict[str, Any]:
        """Delegate task to specific agent (Claude's primary→sub-agent pattern)."""

        # Create or get agent context
        if context_id not in self.active_contexts:
            context = self.create_agent_context(agent_type, context_id)
        else:
            context = self.active_contexts[context_id]

        # Add system prompt message (Claude gives sub-agents system prompts)
        context.add_message("system_prompt", context.system_prompt, context_id)

        # Add task delegation from primary agent
        context.add_message("task_delegation", {
            "task": task_prompt,
            "delegated_from": parent_context,
            "tools_available": context.tools_available
        }, context_id)

        # Log to global transcript
        delegation_msg = AgentMessage(
            timestamp=time.time(),
            agent_type=agent_type,
            message_type="delegation",
            content={"task": task_prompt, "from": parent_context},
            context_id=context_id,
            parent_context=parent_context
        )
        self.transcript.append(delegation_msg)

        return {
            "context_id": context_id,
            "agent_type": agent_type,
            "system_prompt": context.system_prompt,
            "task": task_prompt,
            "tools": context.tools_available
        }

    def agent_response(self, context_id: str, response_content: Any) -> None:
        """Record agent response (sub-agents respond to primary agent)."""
        if context_id not in self.active_contexts:
            raise ValueError(f"Context {context_id} not found")

        context = self.active_contexts[context_id]
        context.add_message("response", response_content, context_id)

        # Log to global transcript
        response_msg = AgentMessage(
            timestamp=time.time(),
            agent_type=context.agent_type,
            message_type="response",
            content=response_content,
            context_id=context_id
        )
        self.transcript.append(response_msg)

    def get_agent_state(self, context_id: str) -> Dict[str, Any]:
        """Get current state of agent context."""
        if context_id not in self.active_contexts:
            return {}

        context = self.active_contexts[context_id]
        return {
            "agent_type": context.agent_type,
            "message_count": len(context.messages),
            "state": context.state,
            "last_activity": context.messages[-1].timestamp if context.messages else context.created_at
        }

    def persist_transcript(self, session_id: str) -> str:
        """Persist transcript to .target/ (clean source tree)."""
        transcript_file = self.state_dir / f"transcript_{session_id}.json"

        # Convert transcript to JSON
        transcript_data = {
            "session_id": session_id,
            "created_at": time.time(),
            "agent_registry": self.agent_registry,
            "transcript": [asdict(msg) for msg in self.transcript],
            "active_contexts": {
                cid: {
                    "agent_type": ctx.agent_type,
                    "system_prompt": ctx.system_prompt,
                    "tools_available": ctx.tools_available,
                    "message_count": len(ctx.messages),
                    "state": ctx.state
                } for cid, ctx in self.active_contexts.items()
            }
        }

        with open(transcript_file, 'w') as f:
            json.dump(transcript_data, f, indent=2)

        return str(transcript_file)

    def load_transcript(self, session_id: str) -> bool:
        """Load persisted transcript state."""
        transcript_file = self.state_dir / f"transcript_{session_id}.json"

        if not transcript_file.exists():
            return False

        with open(transcript_file, 'r') as f:
            data = json.load(f)

        # Restore agent registry
        self.agent_registry = data.get("agent_registry", {})

        # Restore transcript
        self.transcript = [
            AgentMessage(**msg_data) for msg_data in data.get("transcript", [])
        ]

        return True

    def route_task_to_agent(self, task_description: str) -> Optional[str]:
        """Route task to appropriate agent based on description (Claude's pattern)."""
        # Simple keyword matching - could be enhanced with embedding similarity
        task_lower = task_description.lower()

        best_match = None
        best_score = 0

        for agent_type, registry_entry in self.agent_registry.items():
            description = registry_entry["description"].lower()

            # Count keyword matches
            score = sum(1 for word in task_lower.split() if word in description)

            if score > best_score:
                best_score = score
                best_match = agent_type

        return best_match

    def get_transcript_summary(self) -> Dict[str, Any]:
        """Get summary of transcript activity (for monitoring)."""
        agent_activity = defaultdict(int)
        message_types = defaultdict(int)

        for msg in self.transcript:
            agent_activity[msg.agent_type] += 1
            message_types[msg.message_type] += 1

        return {
            "total_messages": len(self.transcript),
            "active_contexts": len(self.active_contexts),
            "registered_agents": len(self.agent_registry),
            "agent_activity": dict(agent_activity),
            "message_types": dict(message_types),
            "state_dir": str(self.state_dir)
        }