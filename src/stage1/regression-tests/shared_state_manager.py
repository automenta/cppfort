#!/usr/bin/env python3
"""
Shared State Management System - Schema-free state sharing for agents.
Adapts to any data structure without predefined schemas.
"""

import asyncio
import json
import time
import uuid
import threading
from pathlib import Path
from typing import Dict, Any, List, Optional, Union, Callable, TypedDict, Set
from dataclasses import dataclass, field
from datetime import datetime
from collections import defaultdict
import weakref
import copy
import hashlib

# Import existing communication protocol
try:
    from agent_communication_protocol import get_communication_protocol, AgentMessage, MessageType
    COMMUNICATION_AVAILABLE = True
except ImportError:
    COMMUNICATION_AVAILABLE = False

class StateOperationType:
    """Types of state operations for tracking and synchronization"""
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    MERGE = "merge"
    LOCK = "lock"
    UNLOCK = "unlock"

@dataclass
class StateOperation:
    """Record of a state operation for audit and rollback"""
    operation_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    operation_type: str = ""
    agent_id: str = ""
    state_key: str = ""
    timestamp: float = field(default_factory=time.time)
    previous_value: Any = None
    new_value: Any = None
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class StateChangeSubscription:
    """Subscription for state change notifications"""
    subscription_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    agent_id: str = ""
    state_pattern: str = ""  # Supports wildcards
    callback: Optional[Callable] = None
    created_at: float = field(default_factory=time.time)
    notification_count: int = 0

class SchemaInferenceEngine:
    """Dynamically infers and adapts to data schemas without predefinition"""

    def __init__(self):
        self.schema_patterns: Dict[str, Dict[str, Any]] = {}
        self.type_frequencies: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))

    def infer_schema(self, key: str, data: Any) -> Dict[str, Any]:
        """Infer schema from data without requiring predefinition"""
        schema = {
            "inferred_at": time.time(),
            "primary_type": type(data).__name__,
            "complexity": self._calculate_complexity(data),
            "structure": self._analyze_structure(data)
        }

        # Track type frequency for learning
        self.type_frequencies[key][type(data).__name__] += 1

        # Store pattern for future inference
        self.schema_patterns[key] = schema

        return schema

    def _calculate_complexity(self, data: Any) -> str:
        """Calculate data complexity for optimization decisions"""
        if isinstance(data, (str, int, float, bool, type(None))):
            return "primitive"
        elif isinstance(data, (list, tuple)) and len(data) < 100:
            return "simple_collection"
        elif isinstance(data, dict) and len(data) < 20:
            return "simple_object"
        elif isinstance(data, (list, tuple, dict)) and self._calculate_nested_depth(data) > 3:
            return "deeply_nested"
        else:
            return "complex"

    def _calculate_nested_depth(self, data: Any, current_depth: int = 0) -> int:
        """Calculate nesting depth for complexity analysis"""
        if current_depth > 10:  # Prevent infinite recursion
            return current_depth

        if isinstance(data, dict):
            if not data:
                return current_depth
            return max(
                self._calculate_nested_depth(v, current_depth + 1)
                for v in data.values()
            )
        elif isinstance(data, (list, tuple)):
            if not data:
                return current_depth
            return max(
                self._calculate_nested_depth(item, current_depth + 1)
                for item in data[:5]  # Sample first 5 items
            )
        else:
            return current_depth

    def _analyze_structure(self, data: Any) -> Dict[str, Any]:
        """Analyze data structure for schema inference"""
        if isinstance(data, dict):
            return {
                "type": "object",
                "keys": list(data.keys()),
                "nested_types": {k: type(v).__name__ for k, v in data.items()},
                "estimated_size": len(str(data))
            }
        elif isinstance(data, (list, tuple)):
            sample_types = [type(item).__name__ for item in data[:10]]
            return {
                "type": "collection",
                "length": len(data),
                "element_types": list(set(sample_types)),
                "homogeneous": len(set(sample_types)) == 1,
                "estimated_size": len(str(data))
            }
        else:
            return {
                "type": "primitive",
                "value_type": type(data).__name__,
                "estimated_size": len(str(data)) if hasattr(data, '__len__') else 8
            }

class ConflictResolutionEngine:
    """Handles concurrent state modifications without predefined conflict rules"""

    def __init__(self):
        self.resolution_strategies = {
            "timestamp_wins": self._timestamp_resolution,
            "agent_priority": self._priority_resolution,
            "merge_compatible": self._merge_resolution,
            "preserve_both": self._preserve_both_resolution
        }

    def resolve_conflict(self, current_state: Any, new_state: Any, operation: StateOperation) -> Any:
        """Resolve state conflicts using adaptive strategies"""

        # If types are compatible, try merging
        if type(current_state) == type(new_state):
            if isinstance(current_state, dict):
                return self._merge_resolution(current_state, new_state, operation)
            elif isinstance(current_state, list):
                return self._list_merge_resolution(current_state, new_state, operation)

        # Default to timestamp-based resolution
        return self._timestamp_resolution(current_state, new_state, operation)

    def _timestamp_resolution(self, current_state: Any, new_state: Any, operation: StateOperation) -> Any:
        """Newest timestamp wins"""
        return new_state  # Operation already represents the newer state

    def _priority_resolution(self, current_state: Any, new_state: Any, operation: StateOperation) -> Any:
        """Agent priority-based resolution (could be enhanced with agent rankings)"""
        # For now, treat all agents equally and use timestamp
        return new_state

    def _merge_resolution(self, current_state: Any, new_state: Any, operation: StateOperation) -> Any:
        """Merge compatible data structures"""
        if isinstance(current_state, dict) and isinstance(new_state, dict):
            merged = copy.deepcopy(current_state)
            merged.update(new_state)
            return merged
        return new_state

    def _preserve_both_resolution(self, current_state: Any, new_state: Any, operation: StateOperation) -> Any:
        """Preserve both states in a conflict resolution structure"""
        return {
            "conflict_resolved_at": time.time(),
            "conflict_id": str(uuid.uuid4()),
            "current_state": current_state,
            "new_state": new_state,
            "operation": operation.operation_id,
            "resolution_strategy": "preserve_both"
        }

    def _list_merge_resolution(self, current_list: List, new_list: List, operation: StateOperation) -> List:
        """Merge lists by combining unique elements"""
        if all(isinstance(item, (str, int, float)) for item in current_list + new_list):
            # For primitive lists, combine and deduplicate
            combined = list(current_list)
            for item in new_list:
                if item not in combined:
                    combined.append(item)
            return combined
        else:
            # For complex lists, append new items
            return list(current_list) + list(new_list)

class SharedStateManager:
    """
    Schema-free shared state management system for agent coordination.
    Adapts to any data structure without requiring predefined schemas.
    """

    def __init__(self):
        self.state_store: Dict[str, Any] = {}
        self.state_metadata: Dict[str, Dict[str, Any]] = {}
        self.operation_log: List[StateOperation] = []
        self.subscriptions: Dict[str, StateChangeSubscription] = {}

        # Engines
        self.schema_engine = SchemaInferenceEngine()
        self.conflict_resolver = ConflictResolutionEngine()

        # Concurrency control
        self.locks: Dict[str, threading.RLock] = {}
        self.lock_owners: Dict[str, str] = {}  # key -> agent_id
        self.global_lock = threading.RLock()

        # Change tracking
        self.change_listeners: Dict[str, List[Callable]] = defaultdict(list)
        self.state_versions: Dict[str, int] = defaultdict(int)

        # Persistence
        self.persistence_enabled = True
        self.persistence_interval = 30  # seconds
        self.last_persistence = time.time()

        # Auto-discovery from existing systems
        self._discover_initial_state()

    def _discover_initial_state(self):
        """Discover initial state from existing registry systems"""
        try:
            # Load from agent registry
            registry_file = Path(__file__).parent / "flexible_agent_registry.json"
            if registry_file.exists():
                with open(registry_file, 'r') as f:
                    registry_data = json.load(f)

                self._set_state_internal(
                    "agents.registry",
                    registry_data,
                    "system",
                    {"source": "flexible_agent_registry", "auto_discovered": True}
                )

            # Load from routing data
            routing_file = Path(__file__).parent / "dynamic_routing_data.json"
            if routing_file.exists():
                with open(routing_file, 'r') as f:
                    routing_data = json.load(f)

                self._set_state_internal(
                    "routing.configuration",
                    routing_data,
                    "system",
                    {"source": "dynamic_routing_data", "auto_discovered": True}
                )

            # Load from quota configuration
            quota_file = Path(__file__).parent / "quota_configuration.json"
            if quota_file.exists():
                with open(quota_file, 'r') as f:
                    quota_data = json.load(f)

                self._set_state_internal(
                    "quota.configuration",
                    quota_data,
                    "system",
                    {"source": "quota_configuration", "auto_discovered": True}
                )

        except Exception as e:
            print(f"State discovery warning: {e}")

    def _get_lock(self, key: str) -> threading.RLock:
        """Get or create lock for state key"""
        with self.global_lock:
            if key not in self.locks:
                self.locks[key] = threading.RLock()
            return self.locks[key]

    def _set_state_internal(self, key: str, value: Any, agent_id: str, metadata: Dict[str, Any] = None):
        """Internal state setting without locking checks"""
        # Infer schema
        schema = self.schema_engine.infer_schema(key, value)

        # Update state
        previous_value = self.state_store.get(key)
        self.state_store[key] = value

        # Update metadata
        self.state_metadata[key] = {
            "schema": schema,
            "last_updated": time.time(),
            "last_agent": agent_id,
            "version": self.state_versions[key] + 1,
            "metadata": metadata or {}
        }

        self.state_versions[key] += 1

        # Log operation
        operation = StateOperation(
            operation_type=StateOperationType.UPDATE if previous_value is not None else StateOperationType.CREATE,
            agent_id=agent_id,
            state_key=key,
            previous_value=previous_value,
            new_value=value,
            metadata=metadata or {}
        )

        self.operation_log.append(operation)

        # Notify subscribers
        self._notify_subscribers(key, value, operation)

    def set_state(self, key: str, value: Any, agent_id: str, metadata: Dict[str, Any] = None) -> bool:
        """Set state value with automatic schema inference and conflict resolution"""

        lock = self._get_lock(key)

        with lock:
            # Check if key is locked by another agent
            if key in self.lock_owners and self.lock_owners[key] != agent_id:
                return False  # Cannot modify locked state

            # Handle conflicts if state exists
            if key in self.state_store:
                current_value = self.state_store[key]

                # Create operation for conflict resolution
                operation = StateOperation(
                    operation_type=StateOperationType.UPDATE,
                    agent_id=agent_id,
                    state_key=key,
                    previous_value=current_value,
                    new_value=value,
                    metadata=metadata or {}
                )

                # Resolve conflicts
                resolved_value = self.conflict_resolver.resolve_conflict(
                    current_value, value, operation
                )

                self._set_state_internal(key, resolved_value, agent_id, metadata)
            else:
                self._set_state_internal(key, value, agent_id, metadata)

        # Trigger persistence if needed
        self._check_persistence()

        return True

    def get_state(self, key: str, agent_id: str = None, default: Any = None) -> Any:
        """Get state value with optional agent tracking"""

        if key not in self.state_store:
            return default

        # Log read operation
        operation = StateOperation(
            operation_type=StateOperationType.READ,
            agent_id=agent_id or "unknown",
            state_key=key,
            new_value=self.state_store[key]
        )

        self.operation_log.append(operation)

        return copy.deepcopy(self.state_store[key])

    def get_state_with_metadata(self, key: str, agent_id: str = None) -> Dict[str, Any]:
        """Get state value along with its metadata"""
        return {
            "value": self.get_state(key, agent_id),
            "metadata": self.state_metadata.get(key, {}),
            "version": self.state_versions.get(key, 0)
        }

    def merge_state(self, key: str, partial_value: Any, agent_id: str, strategy: str = "deep_merge") -> bool:
        """Merge partial state with existing state"""

        lock = self._get_lock(key)

        with lock:
            if key in self.lock_owners and self.lock_owners[key] != agent_id:
                return False

            current_value = self.state_store.get(key, {})

            if strategy == "deep_merge" and isinstance(current_value, dict) and isinstance(partial_value, dict):
                merged = copy.deepcopy(current_value)
                merged.update(partial_value)
                merged_value = merged
            elif strategy == "list_append" and isinstance(current_value, list):
                if isinstance(partial_value, list):
                    merged_value = current_value + partial_value
                else:
                    merged_value = current_value + [partial_value]
            else:
                # Fallback to conflict resolution
                operation = StateOperation(
                    operation_type=StateOperationType.MERGE,
                    agent_id=agent_id,
                    state_key=key,
                    previous_value=current_value,
                    new_value=partial_value
                )

                merged_value = self.conflict_resolver.resolve_conflict(
                    current_value, partial_value, operation
                )

            self._set_state_internal(key, merged_value, agent_id, {"merge_strategy": strategy})

        return True

    def lock_state(self, key: str, agent_id: str, timeout: float = 30.0) -> bool:
        """Lock state for exclusive access"""

        lock = self._get_lock(key)

        acquired = lock.acquire(timeout=timeout)
        if acquired:
            self.lock_owners[key] = agent_id

            # Log lock operation
            operation = StateOperation(
                operation_type=StateOperationType.LOCK,
                agent_id=agent_id,
                state_key=key,
                metadata={"timeout": timeout}
            )

            self.operation_log.append(operation)

        return acquired

    def unlock_state(self, key: str, agent_id: str) -> bool:
        """Unlock state"""

        if key not in self.lock_owners or self.lock_owners[key] != agent_id:
            return False  # Not the lock owner

        lock = self._get_lock(key)

        try:
            del self.lock_owners[key]
            lock.release()

            # Log unlock operation
            operation = StateOperation(
                operation_type=StateOperationType.UNLOCK,
                agent_id=agent_id,
                state_key=key
            )

            self.operation_log.append(operation)

            return True
        except:
            return False

    def subscribe_to_changes(self, agent_id: str, state_pattern: str, callback: Callable = None) -> str:
        """Subscribe to state changes matching a pattern"""

        subscription = StateChangeSubscription(
            agent_id=agent_id,
            state_pattern=state_pattern,
            callback=callback
        )

        self.subscriptions[subscription.subscription_id] = subscription

        return subscription.subscription_id

    def unsubscribe_from_changes(self, subscription_id: str) -> bool:
        """Unsubscribe from state changes"""

        if subscription_id in self.subscriptions:
            del self.subscriptions[subscription_id]
            return True
        return False

    def _notify_subscribers(self, key: str, value: Any, operation: StateOperation):
        """Notify subscribers of state changes"""

        for subscription_id, subscription in self.subscriptions.items():
            if self._matches_pattern(key, subscription.state_pattern):
                subscription.notification_count += 1

                if subscription.callback:
                    try:
                        subscription.callback(key, value, operation)
                    except Exception as e:
                        print(f"Subscription callback error: {e}")

                # Also send via communication protocol if available
                if COMMUNICATION_AVAILABLE:
                    protocol = get_communication_protocol()
                    message = AgentMessage(
                        sender_id="state_manager",
                        recipient_id=subscription.agent_id,
                        message_type=MessageType.NOTIFICATION,
                        content={
                            "type": "state_change",
                            "key": key,
                            "value": value,
                            "operation": {
                                "type": operation.operation_type,
                                "agent": operation.agent_id,
                                "timestamp": operation.timestamp
                            }
                        },
                        metadata={
                            "subscription_id": subscription_id
                        }
                    )

                    asyncio.create_task(protocol.send_message(message))

    def _matches_pattern(self, key: str, pattern: str) -> bool:
        """Check if key matches subscription pattern (supports wildcards)"""

        import fnmatch
        return fnmatch.fnmatch(key, pattern)

    def get_all_keys(self, pattern: str = "*") -> List[str]:
        """Get all state keys matching pattern"""

        import fnmatch
        return [key for key in self.state_store.keys() if fnmatch.fnmatch(key, pattern)]

    def get_state_summary(self) -> Dict[str, Any]:
        """Get summary of current state"""

        return {
            "total_keys": len(self.state_store),
            "total_operations": len(self.operation_log),
            "active_subscriptions": len(self.subscriptions),
            "locked_keys": len(self.lock_owners),
            "schema_patterns": len(self.schema_engine.schema_patterns),
            "memory_usage_estimate": sum(
                self.state_metadata[key]["schema"]["structure"]["estimated_size"]
                for key in self.state_store.keys()
                if key in self.state_metadata
            ),
            "last_persistence": self.last_persistence,
            "state_versions": dict(self.state_versions)
        }

    def query_state(self, query: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Query state using flexible criteria"""

        results = []

        for key, value in self.state_store.items():
            metadata = self.state_metadata.get(key, {})

            match = True

            # Check key pattern
            if "key_pattern" in query:
                if not self._matches_pattern(key, query["key_pattern"]):
                    match = False

            # Check agent filter
            if "agent_id" in query and metadata.get("last_agent") != query["agent_id"]:
                match = False

            # Check type filter
            if "type" in query and type(value).__name__ != query["type"]:
                match = False

            # Check complexity filter
            if "complexity" in query:
                schema = metadata.get("schema", {})
                if schema.get("complexity") != query["complexity"]:
                    match = False

            # Check time range
            if "since" in query:
                if metadata.get("last_updated", 0) < query["since"]:
                    match = False

            if match:
                results.append({
                    "key": key,
                    "value": copy.deepcopy(value),
                    "metadata": metadata
                })

        return results

    def _check_persistence(self):
        """Check if persistence is needed"""

        if not self.persistence_enabled:
            return

        current_time = time.time()
        if current_time - self.last_persistence > self.persistence_interval:
            self.persist_state()

    def persist_state(self, file_path: Optional[str] = None) -> bool:
        """Persist current state to disk"""

        if not file_path:
            file_path = str(Path(__file__).parent / "shared_state_snapshot.json")

        try:
            state_snapshot = {
                "timestamp": time.time(),
                "state_store": self.state_store,
                "state_metadata": self.state_metadata,
                "state_versions": dict(self.state_versions),
                "operation_count": len(self.operation_log),
                "schema_patterns": self.schema_engine.schema_patterns,
                "summary": self.get_state_summary()
            }

            with open(file_path, 'w') as f:
                json.dump(state_snapshot, f, indent=2, default=str)

            self.last_persistence = time.time()

            return True

        except Exception as e:
            print(f"State persistence error: {e}")
            return False

    def load_state(self, file_path: str) -> bool:
        """Load state from disk"""

        try:
            with open(file_path, 'r') as f:
                state_snapshot = json.load(f)

            self.state_store = state_snapshot.get("state_store", {})
            self.state_metadata = state_snapshot.get("state_metadata", {})
            self.state_versions = defaultdict(int, state_snapshot.get("state_versions", {}))
            self.schema_engine.schema_patterns = state_snapshot.get("schema_patterns", {})

            return True

        except Exception as e:
            print(f"State loading error: {e}")
            return False

# Global state manager instance
_state_manager_instance = None

def get_shared_state_manager() -> SharedStateManager:
    """Get singleton shared state manager instance"""
    global _state_manager_instance
    if _state_manager_instance is None:
        _state_manager_instance = SharedStateManager()
    return _state_manager_instance

# Convenience functions for easy agent integration
def set_shared_state(key: str, value: Any, agent_id: str, metadata: Dict[str, Any] = None) -> bool:
    """Convenience function to set shared state"""
    return get_shared_state_manager().set_state(key, value, agent_id, metadata)

def get_shared_state(key: str, agent_id: str = None, default: Any = None) -> Any:
    """Convenience function to get shared state"""
    return get_shared_state_manager().get_state(key, agent_id, default)

def merge_shared_state(key: str, partial_value: Any, agent_id: str) -> bool:
    """Convenience function to merge shared state"""
    return get_shared_state_manager().merge_state(key, partial_value, agent_id)

if __name__ == "__main__":
    # Test the shared state manager
    def test_state_manager():
        manager = SharedStateManager()

        # Test basic operations
        manager.set_state("test.config", {"setting1": "value1"}, "test_agent")
        config = manager.get_state("test.config")
        print(f"Retrieved config: {config}")

        # Test schema inference
        manager.set_state("complex.data", {
            "nested": {"deep": [1, 2, {"even_deeper": True}]},
            "list": [1, 2, 3, 4, 5]
        }, "complex_agent")

        # Test merging
        manager.merge_state("test.config", {"setting2": "value2"}, "test_agent")
        merged_config = manager.get_state("test.config")
        print(f"Merged config: {merged_config}")

        # Test querying
        results = manager.query_state({"key_pattern": "test.*"})
        print(f"Query results: {len(results)} items")

        # Test state summary
        summary = manager.get_state_summary()
        print(f"State summary: {summary}")

        # Test persistence
        success = manager.persist_state()
        print(f"Persistence successful: {success}")

    test_state_manager()