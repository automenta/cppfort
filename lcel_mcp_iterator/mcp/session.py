"""Session management for MCP conversations with comprehensive persistence."""
import asyncio
import json
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, Optional, List, Set
from dataclasses import dataclass, field, asdict
from enum import Enum
import aiofiles
import orjson

from ..config.logging import get_logger, LogContext
from ..config.settings import get_settings


class SessionStatus(str, Enum):
    """Session status enumeration."""
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    EXPIRED = "expired"


class ConversationTurn(str, Enum):
    """Conversation turn types."""
    REQUEST = "request"
    RESPONSE = "response"
    SYSTEM = "system"
    ERROR = "error"


@dataclass
class ConversationEntry:
    """Single conversation entry."""
    turn_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    turn_type: ConversationTurn = ConversationTurn.REQUEST
    timestamp: float = field(default_factory=time.time)
    content: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ConversationEntry":
        """Create from dictionary."""
        return cls(**data)


@dataclass
class SessionMetrics:
    """Session performance metrics."""
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    total_latency: float = 0.0
    last_activity_time: float = field(default_factory=time.time)
    conversation_turns: int = 0

    def add_request(self, success: bool, latency: float) -> None:
        """Add a request to metrics."""
        self.total_requests += 1
        self.total_latency += latency
        self.last_activity_time = time.time()

        if success:
            self.successful_requests += 1
        else:
            self.failed_requests += 1

    def add_conversation_turn(self) -> None:
        """Add a conversation turn (legacy sync method)."""
        self.conversation_turns += 1
        self.last_activity_time = time.time()
        
        # Note: For performance monitoring, trace collection happens in async add_conversation_turn
        self.trace_collection_count = getattr(self, 'trace_collection_count', 0) + 1

    @property
    def success_rate(self) -> float:
        """Calculate success rate."""
        if self.total_requests == 0:
            return 0.0
        return self.successful_requests / self.total_requests

    @property
    def average_latency(self) -> float:
        """Calculate average latency."""
        if self.total_requests == 0:
            return 0.0
        return self.total_latency / self.total_requests


class Session:
    """Enhanced session with conversation history, persistence, and trace collection."""

    def __init__(
        self,
        session_id: Optional[str] = None,
        target: Optional[str] = None,
        created_by: str = "lcel_mcp_iterator",
        trace_collector: Optional['TraceCollector'] = None
    ):
        self.id = session_id or f"session-{uuid.uuid4()}"
        self.target = target
        self.created_by = created_by
        self.created_at = time.time()
        self.updated_at = self.created_at
        self.expires_at = self.created_at + 3600  # 1 hour default

        # Session state
        self.status = SessionStatus.ACTIVE
        self.state: Dict[str, Any] = {}
        self.tags: Set[str] = set()

        # Conversation history
        self.conversation: List[ConversationEntry] = []
        self._conversation_index: Dict[str, ConversationEntry] = {}

        # Performance metrics
        self.metrics = SessionMetrics()

        # MCP specific state
        self.mcp_session_id: Optional[str] = None
        self.current_analysis_type: Optional[str] = None
        self.build_context: Dict[str, Any] = {}

        # Trace collection
        self.trace_collector = trace_collector or TraceCollector(self.id)

        self.logger = get_logger(f"lcel_mcp_iterator.session.{self.id}")

    def touch(self) -> None:
        """Update last activity timestamp."""
        self.updated_at = time.time()
        self.metrics.last_activity_time = self.updated_at

    def is_expired(self) -> bool:
        """Check if session has expired."""
        return time.time() > self.expires_at

    def extend_expiry(self, seconds: int = 3600) -> None:
        """Extend session expiry time."""
        self.expires_at = time.time() + seconds
        self.touch()

    async def add_conversation_turn(
        self,
        turn_type: ConversationTurn,
        content: Dict[str, Any],
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """Add a conversation turn with trace collection."""
        # Create trace unit for conversation turn
        trace_unit = await self.trace_collector.create_trace_unit(
            agent_id=f"session_{self.id}",
            trace_type="conversation_turn",
            metadata={
                "turn_type": turn_type.value,
                "content_keys": list(content.keys()),
                "metadata_keys": list((metadata or {}).keys())
            },
            correlation_keys=[f"session_{self.id}", f"turn_{turn_type.value}"],
            confidence_score=1.0  # Conversation turns are factual
        )

        entry = ConversationEntry(
            turn_type=turn_type,
            content=content,
            metadata=metadata or {}
        )

        self.conversation.append(entry)
        self._conversation_index[entry.turn_id] = entry
        self.metrics.add_conversation_turn()
        self.touch()

        # Collect trace with conversation details
        trace_unit.metadata.update({
            "conversation_turn_id": entry.turn_id,
            "turn_count": len(self.conversation),
            "content_size": len(str(content))
        })
        await self.trace_collector.collect_trace(trace_unit)

        self.logger.debug(
            "Added conversation turn with trace",
            turn_id=entry.turn_id,
            trace_id=trace_unit.trace_id,
            turn_type=turn_type,
            turn_count=len(self.conversation)
        )

        return entry.turn_id

    def get_conversation_turn(self, turn_id: str) -> Optional[ConversationEntry]:
        """Get specific conversation turn by ID."""
        return self._conversation_index.get(turn_id)

    def get_conversation_history(
        self,
        limit: Optional[int] = None,
        turn_type: Optional[ConversationTurn] = None
    ) -> List[ConversationEntry]:
        """Get conversation history with optional filtering."""
        history = self.conversation

        if turn_type:
            history = [entry for entry in history if entry.turn_type == turn_type]

        if limit:
            history = history[-limit:]

        return history

    def set_state(self, key: str, value: Any) -> None:
        """Set session state value."""
        self.state[key] = value
        self.touch()

    def get_state(self, key: str, default: Any = None) -> Any:
        """Get session state value."""
        return self.state.get(key, default)

    def add_tag(self, tag: str) -> None:
        """Add a tag to the session."""
        self.tags.add(tag)
        self.touch()

    def remove_tag(self, tag: str) -> None:
        """Remove a tag from the session."""
        self.tags.discard(tag)
        self.touch()

    def has_tag(self, tag: str) -> bool:
        """Check if session has a specific tag."""
        return tag in self.tags

    def set_build_context(self, context: Dict[str, Any]) -> None:
        """Set build context for the session."""
        self.build_context.update(context)
        self.touch()

    def to_dict(self) -> Dict[str, Any]:
        """Convert session to dictionary for serialization."""
        return {
            "id": self.id,
            "target": self.target,
            "created_by": self.created_by,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "expires_at": self.expires_at,
            "status": self.status.value,
            "state": self.state,
            "tags": list(self.tags),
            "conversation": [entry.to_dict() for entry in self.conversation],
            "metrics": asdict(self.metrics),
            "mcp_session_id": self.mcp_session_id,
            "current_analysis_type": self.current_analysis_type,
            "build_context": self.build_context,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Session":
        """Create session from dictionary."""
        session = cls(
            session_id=data["id"],
            target=data.get("target"),
            created_by=data.get("created_by", "lcel_mcp_iterator")
        )

        session.created_at = data["created_at"]
        session.updated_at = data["updated_at"]
        session.expires_at = data["expires_at"]
        session.status = SessionStatus(data["status"])
        session.state = data["state"]
        session.tags = set(data["tags"])
        session.mcp_session_id = data.get("mcp_session_id")
        session.current_analysis_type = data.get("current_analysis_type")
        session.build_context = data.get("build_context", {})

        # Restore conversation
        for entry_data in data.get("conversation", []):
            entry = ConversationEntry.from_dict(entry_data)
            session.conversation.append(entry)
            session._conversation_index[entry.turn_id] = entry

        # Restore metrics
        if "metrics" in data:
            session.metrics = SessionMetrics(**data["metrics"])

        return session


class SessionStore:
    """Persistent session store with file-based storage."""

    def __init__(self, settings=None):
        self.settings = settings or get_settings()
        self.logger = get_logger("lcel_mcp_iterator.session_store")

        # In-memory cache
        self._sessions: Dict[str, Session] = {}
        self._lock = asyncio.Lock()

        # Storage configuration
        self.storage_dir = Path(self.settings.session.storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)

        # Cleanup task
        self._cleanup_task: Optional[asyncio.Task] = None
        if self.settings.session.persistence_enabled:
            self._cleanup_task = asyncio.create_task(self._periodic_cleanup())

    async def create_session(
        self,
        session_id: Optional[str] = None,
        target: Optional[str] = None,
        created_by: str = "lcel_mcp_iterator"
    ) -> Session:
        """Create a new session."""
        async with self._lock:
            session = Session(session_id, target, created_by)

            # Check session limit
            if len(self._sessions) >= self.settings.session.max_sessions:
                await self._cleanup_expired_sessions()

                if len(self._sessions) >= self.settings.session.max_sessions:
                    # Remove oldest session
                    oldest_session = min(
                        self._sessions.values(),
                        key=lambda s: s.updated_at
                    )
                    await self.delete_session(oldest_session.id)

            self._sessions[session.id] = session

            # Persist if enabled
            if self.settings.session.persistence_enabled:
                await self._save_session(session)

            self.logger.info("Session created", session_id=session.id, target=target)
            return session

    async def get_session(self, session_id: str) -> Optional[Session]:
        """Get session by ID."""
        async with self._lock:
            # Check in-memory cache first
            if session_id in self._sessions:
                session = self._sessions[session_id]
                if not session.is_expired():
                    return session
                else:
                    # Session expired, remove it
                    await self.delete_session(session_id)
                    return None

            # Try to load from storage
            if self.settings.session.persistence_enabled:
                session = await self._load_session(session_id)
                if session and not session.is_expired():
                    self._sessions[session_id] = session
                    return session

            return None

    async def update_session(self, session: Session) -> None:
        """Update an existing session."""
        async with self._lock:
            session.touch()
            self._sessions[session.id] = session

            # Persist if enabled
            if self.settings.session.persistence_enabled:
                await self._save_session(session)

    async def delete_session(self, session_id: str) -> bool:
        """Delete a session."""
        async with self._lock:
            # Remove from memory
            session = self._sessions.pop(session_id, None)

            # Remove from storage
            if self.settings.session.persistence_enabled:
                storage_path = self._get_session_path(session_id)
                try:
                    storage_path.unlink(missing_ok=True)
                except Exception as e:
                    self.logger.warning("Failed to delete session file", session_id=session_id, error=str(e))

            if session:
                self.logger.info("Session deleted", session_id=session_id)
                return True

            return False

    async def list_sessions(
        self,
        status: Optional[SessionStatus] = None,
        tag: Optional[str] = None,
        limit: Optional[int] = None
    ) -> List[Session]:
        """List sessions with optional filtering."""
        async with self._lock:
            sessions = list(self._sessions.values())

            # Filter by status
            if status:
                sessions = [s for s in sessions if s.status == status]

            # Filter by tag
            if tag:
                sessions = [s for s in sessions if s.has_tag(tag)]

            # Sort by update time (newest first)
            sessions.sort(key=lambda s: s.updated_at, reverse=True)

            # Apply limit
            if limit:
                sessions = sessions[:limit]

            return sessions

    async def cleanup_expired_sessions(self) -> int:
        """Clean up expired sessions."""
        async with self._lock:
            return await self._cleanup_expired_sessions()

    async def _cleanup_expired_sessions(self) -> int:
        """Internal cleanup method (assumes lock is held)."""
        expired_sessions = [
            session_id for session_id, session in self._sessions.items()
            if session.is_expired()
        ]

        for session_id in expired_sessions:
            await self.delete_session(session_id)

        if expired_sessions:
            self.logger.info("Cleaned up expired sessions", count=len(expired_sessions))

        return len(expired_sessions)

    async def _periodic_cleanup(self) -> None:
        """Periodic cleanup task."""
        while True:
            try:
                await asyncio.sleep(self.settings.session.cleanup_interval)
                await self.cleanup_expired_sessions()
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error("Error in periodic cleanup", error=str(e))

    def _get_session_path(self, session_id: str) -> Path:
        """Get file path for session storage."""
        return self.storage_dir / f"{session_id}.json"

    async def _save_session(self, session: Session) -> None:
        """Save session to persistent storage."""
        try:
            storage_path = self._get_session_path(session.id)
            session_data = session.to_dict()

            async with aiofiles.open(storage_path, 'wb') as f:
                await f.write(orjson.dumps(session_data, option=orjson.OPT_INDENT_2))

        except Exception as e:
            self.logger.error("Failed to save session", session_id=session.id, error=str(e))

    async def _load_session(self, session_id: str) -> Optional[Session]:
        """Load session from persistent storage."""
        try:
            storage_path = self._get_session_path(session_id)
            if not storage_path.exists():
                return None

            async with aiofiles.open(storage_path, 'rb') as f:
                session_data = orjson.loads(await f.read())

            return Session.from_dict(session_data)

        except Exception as e:
            self.logger.error("Failed to load session", session_id=session_id, error=str(e))
            return None

    async def close(self) -> None:
        """Close the session store and cleanup resources."""
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass

        self.logger.info("Session store closed")

    def get_stats(self) -> Dict[str, Any]:
        """Get session store statistics."""
        active_sessions = sum(1 for s in self._sessions.values() if s.status == SessionStatus.ACTIVE)
        total_sessions = len(self._sessions)

        return {
            "total_sessions": total_sessions,
            "active_sessions": active_sessions,
            "storage_enabled": self.settings.session.persistence_enabled,
            "storage_directory": str(self.storage_dir),
            "cleanup_interval": self.settings.session.cleanup_interval,
            "max_sessions": self.settings.session.max_sessions,
        }
