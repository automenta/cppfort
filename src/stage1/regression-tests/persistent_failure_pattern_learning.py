#!/usr/bin/env python3
"""
Persistent Failure Pattern Learning System

Implements comprehensive failure pattern learning that persists across runs:
- Captures patterns from all autonomous agent components
- Builds persistent knowledge base of failure characteristics
- Enables pattern-based prediction and prevention
- Provides evolutionary learning and pattern refinement
- Integrates with test execution, remediation, and retry systems
- Supports cross-run learning and knowledge accumulation
- Creates feedback loops for continuous system improvement

Features advanced pattern recognition, temporal analysis, and
predictive modeling for autonomous failure management.
"""

import sys
import os
import json
import time
import sqlite3
import pickle
import hashlib
import logging
import traceback
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple, Set, Callable, Union
from pathlib import Path
from dataclasses import dataclass, field, asdict
from enum import Enum
from collections import defaultdict, Counter, deque
import importlib.util
import threading
import asyncio

# ML and pattern recognition imports (optional)
ML_AVAILABLE = True
try:
    import numpy as np
    from sklearn.cluster import KMeans, DBSCAN
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    from sklearn.preprocessing import StandardScaler
    from sklearn.decomposition import PCA
except ImportError:
    ML_AVAILABLE = False

# Integration availability checks
COMPREHENSIVE_TEST_AVAILABLE = True
REMEDIATION_AVAILABLE = True
AUTOMATIC_RETRY_AVAILABLE = True

try:
    from comprehensive_test_executor import (
        CapturedFailure, FailureCategory, FailureSeverity
    )
except ImportError:
    COMPREHENSIVE_TEST_AVAILABLE = False

try:
    from agent_driven_remediation import RemediationOutcome, RemediationResult
except ImportError:
    REMEDIATION_AVAILABLE = False

try:
    from automatic_test_retry import RetrySession, RetryResult
except ImportError:
    AUTOMATIC_RETRY_AVAILABLE = False

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/tmp/persistent_failure_pattern_learning.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class PatternType(Enum):
    """Types of failure patterns"""
    ERROR_MESSAGE_PATTERN = "error_message_pattern"
    STACK_TRACE_PATTERN = "stack_trace_pattern"
    COMPONENT_FAILURE_PATTERN = "component_failure_pattern"
    TEMPORAL_PATTERN = "temporal_pattern"
    SEQUENTIAL_PATTERN = "sequential_pattern"
    CONTEXTUAL_PATTERN = "contextual_pattern"
    CORRELATION_PATTERN = "correlation_pattern"
    REMEDIATION_PATTERN = "remediation_pattern"
    RETRY_PATTERN = "retry_pattern"
    ENVIRONMENTAL_PATTERN = "environmental_pattern"

class PatternConfidence(Enum):
    """Confidence levels for pattern recognition"""
    VERY_HIGH = "very_high"  # 0.9+
    HIGH = "high"            # 0.7-0.9
    MEDIUM = "medium"        # 0.5-0.7
    LOW = "low"              # 0.3-0.5
    VERY_LOW = "very_low"    # <0.3

@dataclass
class FailurePattern:
    """Represents a discovered failure pattern"""
    pattern_id: str
    pattern_type: PatternType
    pattern_signature: str
    pattern_description: str
    confidence: float
    frequency: int
    first_seen: datetime
    last_seen: datetime
    affected_components: List[str] = field(default_factory=list)
    associated_errors: List[str] = field(default_factory=list)
    successful_remediations: List[str] = field(default_factory=list)
    failed_remediations: List[str] = field(default_factory=list)
    context_patterns: Dict[str, Any] = field(default_factory=dict)
    evolution_history: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            "pattern_id": self.pattern_id,
            "pattern_type": self.pattern_type.value,
            "pattern_signature": self.pattern_signature,
            "pattern_description": self.pattern_description,
            "confidence": self.confidence,
            "frequency": self.frequency,
            "first_seen": self.first_seen.isoformat(),
            "last_seen": self.last_seen.isoformat(),
            "affected_components": self.affected_components,
            "associated_errors": self.associated_errors,
            "successful_remediations": self.successful_remediations,
            "failed_remediations": self.failed_remediations,
            "context_patterns": self.context_patterns,
            "evolution_history": self.evolution_history
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'FailurePattern':
        """Create from dictionary"""
        return cls(
            pattern_id=data["pattern_id"],
            pattern_type=PatternType(data["pattern_type"]),
            pattern_signature=data["pattern_signature"],
            pattern_description=data["pattern_description"],
            confidence=data["confidence"],
            frequency=data["frequency"],
            first_seen=datetime.fromisoformat(data["first_seen"]),
            last_seen=datetime.fromisoformat(data["last_seen"]),
            affected_components=data.get("affected_components", []),
            associated_errors=data.get("associated_errors", []),
            successful_remediations=data.get("successful_remediations", []),
            failed_remediations=data.get("failed_remediations", []),
            context_patterns=data.get("context_patterns", {}),
            evolution_history=data.get("evolution_history", [])
        )

@dataclass
class PatternPrediction:
    """Represents a pattern-based failure prediction"""
    prediction_id: str
    predicted_failure_type: str
    confidence: float
    supporting_patterns: List[str]
    risk_factors: List[str]
    prevention_suggestions: List[str]
    time_horizon: str  # immediate, short_term, long_term
    components_at_risk: List[str] = field(default_factory=list)

class PatternRecognitionEngine:
    """Advanced pattern recognition using ML techniques"""

    def __init__(self):
        self.vectorizer = None
        self.scaler = None
        self.clustering_model = None
        self.pattern_vectors = {}
        self.pattern_features = {}

        if ML_AVAILABLE:
            self.vectorizer = TfidfVectorizer(max_features=1000, stop_words='english')
            self.scaler = StandardScaler()
            self.clustering_model = DBSCAN(eps=0.5, min_samples=3)

    def extract_error_message_patterns(self, error_messages: List[str]) -> List[FailurePattern]:
        """Extract patterns from error messages using NLP"""
        patterns = []

        if not ML_AVAILABLE or not error_messages:
            return patterns

        try:
            # Vectorize error messages
            message_vectors = self.vectorizer.fit_transform(error_messages)

            # Cluster similar error messages
            clusters = self.clustering_model.fit_predict(message_vectors.toarray())

            # Create patterns from clusters
            cluster_groups = defaultdict(list)
            for idx, cluster_id in enumerate(clusters):
                if cluster_id != -1:  # -1 is noise in DBSCAN
                    cluster_groups[cluster_id].append(idx)

            for cluster_id, message_indices in cluster_groups.items():
                if len(message_indices) >= 2:  # Pattern needs at least 2 occurrences
                    # Find common elements in clustered messages
                    cluster_messages = [error_messages[i] for i in message_indices]
                    common_elements = self._find_common_elements(cluster_messages)

                    pattern_id = f"error_pattern_{cluster_id}_{int(time.time())}"
                    pattern_signature = self._create_pattern_signature(common_elements)

                    pattern = FailurePattern(
                        pattern_id=pattern_id,
                        pattern_type=PatternType.ERROR_MESSAGE_PATTERN,
                        pattern_signature=pattern_signature,
                        pattern_description=f"Error pattern found in {len(cluster_messages)} messages",
                        confidence=min(0.9, len(message_indices) / len(error_messages)),
                        frequency=len(message_indices),
                        first_seen=datetime.now(),
                        last_seen=datetime.now(),
                        associated_errors=cluster_messages
                    )

                    patterns.append(pattern)

            logger.info(f"Extracted {len(patterns)} error message patterns")

        except Exception as e:
            logger.error(f"Error extracting error message patterns: {e}")

        return patterns

    def _find_common_elements(self, messages: List[str]) -> List[str]:
        """Find common elements across multiple messages"""
        if not messages:
            return []

        # Simple approach: find common words/phrases
        words_count = Counter()
        for message in messages:
            words = message.lower().split()
            words_count.update(words)

        # Return words that appear in most messages
        threshold = len(messages) * 0.7  # 70% threshold
        common_elements = [word for word, count in words_count.items() if count >= threshold]

        return common_elements

    def _create_pattern_signature(self, elements: List[str]) -> str:
        """Create a unique signature for pattern elements"""
        sorted_elements = sorted(elements)
        signature_text = "|".join(sorted_elements)
        return hashlib.md5(signature_text.encode()).hexdigest()

    def extract_stack_trace_patterns(self, stack_traces: List[str]) -> List[FailurePattern]:
        """Extract patterns from stack traces"""
        patterns = []

        try:
            # Group stack traces by similarity
            trace_signatures = []
            for trace in stack_traces:
                # Extract function call pattern
                signature = self._extract_stack_signature(trace)
                trace_signatures.append(signature)

            # Find similar signatures
            signature_groups = defaultdict(list)
            for idx, signature in enumerate(trace_signatures):
                signature_groups[signature].append(idx)

            for signature, trace_indices in signature_groups.items():
                if len(trace_indices) >= 2:
                    pattern_id = f"stack_pattern_{hashlib.md5(signature.encode()).hexdigest()[:8]}"

                    pattern = FailurePattern(
                        pattern_id=pattern_id,
                        pattern_type=PatternType.STACK_TRACE_PATTERN,
                        pattern_signature=signature,
                        pattern_description=f"Stack trace pattern in {len(trace_indices)} traces",
                        confidence=min(0.95, len(trace_indices) / len(stack_traces)),
                        frequency=len(trace_indices),
                        first_seen=datetime.now(),
                        last_seen=datetime.now(),
                        associated_errors=[stack_traces[i] for i in trace_indices]
                    )

                    patterns.append(pattern)

            logger.info(f"Extracted {len(patterns)} stack trace patterns")

        except Exception as e:
            logger.error(f"Error extracting stack trace patterns: {e}")

        return patterns

    def _extract_stack_signature(self, stack_trace: str) -> str:
        """Extract signature from stack trace"""
        lines = stack_trace.split('\n')
        function_calls = []

        for line in lines:
            line = line.strip()
            if 'File "' in line and ', line ' in line:
                # Extract function name pattern
                if 'in ' in line:
                    function_name = line.split('in ')[-1].strip()
                    function_calls.append(function_name)

        # Create signature from function call chain
        return " -> ".join(function_calls[:5])  # Top 5 calls

    def detect_temporal_patterns(
        self,
        failures_with_timestamps: List[Tuple['CapturedFailure', datetime]]
    ) -> List[FailurePattern]:
        """Detect temporal patterns in failures"""
        patterns = []

        if not COMPREHENSIVE_TEST_AVAILABLE:
            return patterns

        try:
            # Group failures by time windows
            time_windows = [
                timedelta(minutes=5),
                timedelta(minutes=30),
                timedelta(hours=1),
                timedelta(hours=6),
                timedelta(days=1)
            ]

            for window in time_windows:
                temporal_groups = self._group_by_time_window(failures_with_timestamps, window)

                # Look for groups with multiple failures
                for window_start, failures in temporal_groups.items():
                    if len(failures) >= 3:  # Pattern needs at least 3 failures
                        pattern_id = f"temporal_pattern_{window_start.timestamp()}_{window.total_seconds()}"

                        # Analyze failure types in this window
                        failure_types = [f[0].category.value for f in failures]
                        type_distribution = Counter(failure_types)

                        pattern = FailurePattern(
                            pattern_id=pattern_id,
                            pattern_type=PatternType.TEMPORAL_PATTERN,
                            pattern_signature=f"window_{window.total_seconds()}s",
                            pattern_description=f"Temporal cluster: {len(failures)} failures in {window}",
                            confidence=min(0.8, len(failures) / 10),  # Max confidence at 10+ failures
                            frequency=len(failures),
                            first_seen=failures[0][1],
                            last_seen=failures[-1][1],
                            affected_components=list(set(f[0].component for f in failures)),
                            context_patterns={
                                "time_window": str(window),
                                "failure_distribution": dict(type_distribution)
                            }
                        )

                        patterns.append(pattern)

            logger.info(f"Detected {len(patterns)} temporal patterns")

        except Exception as e:
            logger.error(f"Error detecting temporal patterns: {e}")

        return patterns

    def _group_by_time_window(
        self,
        failures_with_timestamps: List[Tuple['CapturedFailure', datetime]],
        window: timedelta
    ) -> Dict[datetime, List[Tuple['CapturedFailure', datetime]]]:
        """Group failures by time windows"""
        groups = defaultdict(list)

        # Sort by timestamp
        sorted_failures = sorted(failures_with_timestamps, key=lambda x: x[1])

        if not sorted_failures:
            return groups

        # Create time windows
        start_time = sorted_failures[0][1]
        current_window = start_time

        for failure, timestamp in sorted_failures:
            # Find appropriate window
            while timestamp >= current_window + window:
                current_window += window

            groups[current_window].append((failure, timestamp))

        return groups

class PersistentKnowledgeBase:
    """Persistent storage for failure patterns and learning data"""

    def __init__(self, db_path: str):
        self.db_path = db_path
        self.connection = None
        self._initialize_database()

    def _initialize_database(self):
        """Initialize SQLite database for persistent storage"""
        try:
            self.connection = sqlite3.connect(self.db_path, check_same_thread=False)
            self.connection.execute("PRAGMA foreign_keys = ON")

            # Create tables
            self._create_tables()

            logger.info(f"Initialized persistent knowledge base at {self.db_path}")

        except Exception as e:
            logger.error(f"Error initializing database: {e}")

    def _create_tables(self):
        """Create database tables"""
        cursor = self.connection.cursor()

        # Failure patterns table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS failure_patterns (
                pattern_id TEXT PRIMARY KEY,
                pattern_type TEXT NOT NULL,
                pattern_signature TEXT NOT NULL,
                pattern_description TEXT,
                confidence REAL NOT NULL,
                frequency INTEGER NOT NULL,
                first_seen TEXT NOT NULL,
                last_seen TEXT NOT NULL,
                pattern_data TEXT,  -- JSON blob for additional data
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Pattern observations table (for tracking pattern occurrences)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pattern_observations (
                observation_id INTEGER PRIMARY KEY AUTOINCREMENT,
                pattern_id TEXT NOT NULL,
                observed_at TEXT NOT NULL,
                component TEXT,
                context TEXT,  -- JSON blob
                FOREIGN KEY (pattern_id) REFERENCES failure_patterns (pattern_id)
            )
        """)

        # Remediation effectiveness table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS remediation_effectiveness (
                record_id INTEGER PRIMARY KEY AUTOINCREMENT,
                pattern_id TEXT NOT NULL,
                remediation_type TEXT NOT NULL,
                success BOOLEAN NOT NULL,
                execution_time REAL,
                recorded_at TEXT DEFAULT CURRENT_TIMESTAMP,
                details TEXT,  -- JSON blob
                FOREIGN KEY (pattern_id) REFERENCES failure_patterns (pattern_id)
            )
        """)

        # Pattern evolution table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pattern_evolution (
                evolution_id INTEGER PRIMARY KEY AUTOINCREMENT,
                pattern_id TEXT NOT NULL,
                evolution_type TEXT NOT NULL,
                old_confidence REAL,
                new_confidence REAL,
                changes TEXT,  -- JSON blob describing changes
                evolved_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (pattern_id) REFERENCES failure_patterns (pattern_id)
            )
        """)

        self.connection.commit()

    def store_pattern(self, pattern: FailurePattern) -> bool:
        """Store or update a failure pattern"""
        try:
            cursor = self.connection.cursor()

            # Check if pattern exists
            cursor.execute(
                "SELECT pattern_id FROM failure_patterns WHERE pattern_id = ?",
                (pattern.pattern_id,)
            )

            exists = cursor.fetchone() is not None

            if exists:
                # Update existing pattern
                cursor.execute("""
                    UPDATE failure_patterns SET
                        confidence = ?,
                        frequency = ?,
                        last_seen = ?,
                        pattern_data = ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE pattern_id = ?
                """, (
                    pattern.confidence,
                    pattern.frequency,
                    pattern.last_seen.isoformat(),
                    json.dumps(pattern.to_dict()),
                    pattern.pattern_id
                ))
            else:
                # Insert new pattern
                cursor.execute("""
                    INSERT INTO failure_patterns (
                        pattern_id, pattern_type, pattern_signature, pattern_description,
                        confidence, frequency, first_seen, last_seen, pattern_data
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    pattern.pattern_id,
                    pattern.pattern_type.value,
                    pattern.pattern_signature,
                    pattern.pattern_description,
                    pattern.confidence,
                    pattern.frequency,
                    pattern.first_seen.isoformat(),
                    pattern.last_seen.isoformat(),
                    json.dumps(pattern.to_dict())
                ))

            self.connection.commit()
            return True

        except Exception as e:
            logger.error(f"Error storing pattern {pattern.pattern_id}: {e}")
            return False

    def get_pattern(self, pattern_id: str) -> Optional[FailurePattern]:
        """Retrieve a specific pattern"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "SELECT pattern_data FROM failure_patterns WHERE pattern_id = ?",
                (pattern_id,)
            )

            row = cursor.fetchone()
            if row:
                pattern_data = json.loads(row[0])
                return FailurePattern.from_dict(pattern_data)

        except Exception as e:
            logger.error(f"Error retrieving pattern {pattern_id}: {e}")

        return None

    def search_patterns(
        self,
        pattern_type: Optional[PatternType] = None,
        min_confidence: float = 0.0,
        component: Optional[str] = None
    ) -> List[FailurePattern]:
        """Search for patterns with specified criteria"""
        patterns = []

        try:
            cursor = self.connection.cursor()
            query = "SELECT pattern_data FROM failure_patterns WHERE confidence >= ?"
            params = [min_confidence]

            if pattern_type:
                query += " AND pattern_type = ?"
                params.append(pattern_type.value)

            cursor.execute(query, params)

            for row in cursor.fetchall():
                pattern_data = json.loads(row[0])
                pattern = FailurePattern.from_dict(pattern_data)

                # Additional filtering by component
                if component and component not in pattern.affected_components:
                    continue

                patterns.append(pattern)

        except Exception as e:
            logger.error(f"Error searching patterns: {e}")

        return patterns

    def record_pattern_observation(
        self,
        pattern_id: str,
        component: str,
        context: Dict[str, Any]
    ) -> bool:
        """Record an observation of a pattern"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                INSERT INTO pattern_observations (
                    pattern_id, observed_at, component, context
                ) VALUES (?, ?, ?, ?)
            """, (
                pattern_id,
                datetime.now().isoformat(),
                component,
                json.dumps(context)
            ))

            self.connection.commit()
            return True

        except Exception as e:
            logger.error(f"Error recording pattern observation: {e}")
            return False

    def record_remediation_outcome(
        self,
        pattern_id: str,
        remediation_type: str,
        success: bool,
        execution_time: float,
        details: Dict[str, Any]
    ) -> bool:
        """Record remediation outcome for a pattern"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                INSERT INTO remediation_effectiveness (
                    pattern_id, remediation_type, success, execution_time, details
                ) VALUES (?, ?, ?, ?, ?)
            """, (
                pattern_id,
                remediation_type,
                success,
                execution_time,
                json.dumps(details)
            ))

            self.connection.commit()
            return True

        except Exception as e:
            logger.error(f"Error recording remediation outcome: {e}")
            return False

    def get_pattern_statistics(self) -> Dict[str, Any]:
        """Get comprehensive statistics about stored patterns"""
        stats = {}

        try:
            cursor = self.connection.cursor()

            # Total patterns by type
            cursor.execute("""
                SELECT pattern_type, COUNT(*) as count
                FROM failure_patterns
                GROUP BY pattern_type
            """)

            stats["patterns_by_type"] = dict(cursor.fetchall())

            # High confidence patterns
            cursor.execute("""
                SELECT COUNT(*) FROM failure_patterns WHERE confidence > 0.8
            """)
            stats["high_confidence_patterns"] = cursor.fetchone()[0]

            # Recent patterns (last 7 days)
            week_ago = (datetime.now() - timedelta(days=7)).isoformat()
            cursor.execute("""
                SELECT COUNT(*) FROM failure_patterns WHERE first_seen > ?
            """, (week_ago,))
            stats["recent_patterns"] = cursor.fetchone()[0]

            # Most observed patterns
            cursor.execute("""
                SELECT pattern_id, frequency
                FROM failure_patterns
                ORDER BY frequency DESC
                LIMIT 10
            """)
            stats["most_frequent_patterns"] = dict(cursor.fetchall())

        except Exception as e:
            logger.error(f"Error getting pattern statistics: {e}")

        return stats

    def close(self):
        """Close database connection"""
        if self.connection:
            self.connection.close()

class PersistentFailurePatternLearning:
    """Main system for persistent failure pattern learning"""

    def __init__(self, workspace_directory: Optional[str] = None):
        self.workspace_directory = workspace_directory or os.getcwd()

        # Initialize components
        self.pattern_engine = PatternRecognitionEngine()
        self.knowledge_base = PersistentKnowledgeBase(
            str(Path(self.workspace_directory) / "failure_patterns.db")
        )

        # Caching for performance
        self.pattern_cache = {}
        self.prediction_cache = {}

        # Learning state
        self.learning_active = True
        self.learning_thread = None

        # Integration components
        self.integrated_components = []

        # Start background learning
        self._start_background_learning()

        logger.info("Initialized persistent failure pattern learning system")

    def _start_background_learning(self):
        """Start background learning thread"""
        try:
            self.learning_thread = threading.Thread(
                target=self._background_learning_loop,
                daemon=True
            )
            self.learning_thread.start()
            logger.info("Started background learning thread")

        except Exception as e:
            logger.error(f"Error starting background learning: {e}")

    def _background_learning_loop(self):
        """Background learning loop"""
        while self.learning_active:
            try:
                # Periodic pattern discovery
                self._discover_new_patterns()

                # Pattern evolution and refinement
                self._evolve_existing_patterns()

                # Clean up and optimization
                self._optimize_knowledge_base()

                # Sleep between learning cycles
                time.sleep(300)  # 5 minutes

            except Exception as e:
                logger.error(f"Error in background learning loop: {e}")
                time.sleep(60)  # Wait before retrying

    def _discover_new_patterns(self):
        """Discover new patterns from recent data"""
        try:
            # This would integrate with other components to get recent failures
            logger.debug("Discovering new patterns from recent data")

            # For now, this is a placeholder
            # In practice, would query other components for new failure data

        except Exception as e:
            logger.error(f"Error discovering new patterns: {e}")

    def _evolve_existing_patterns(self):
        """Evolve and refine existing patterns"""
        try:
            # Get patterns that might need evolution
            patterns = self.knowledge_base.search_patterns(min_confidence=0.1)

            for pattern in patterns:
                # Check if pattern needs evolution based on recent observations
                self._evolve_pattern(pattern)

        except Exception as e:
            logger.error(f"Error evolving patterns: {e}")

    def _evolve_pattern(self, pattern: FailurePattern):
        """Evolve a specific pattern based on new observations"""
        try:
            # Simple evolution: adjust confidence based on recent success/failure rate
            old_confidence = pattern.confidence

            # This would analyze recent remediation outcomes for this pattern
            # and adjust confidence accordingly

            # For now, just slight confidence decay over time
            age_factor = (datetime.now() - pattern.last_seen).days
            if age_factor > 30:  # Pattern not seen for 30 days
                pattern.confidence *= 0.95

            if abs(old_confidence - pattern.confidence) > 0.01:
                # Store evolution record
                pattern.evolution_history.append({
                    "timestamp": datetime.now().isoformat(),
                    "type": "confidence_adjustment",
                    "old_confidence": old_confidence,
                    "new_confidence": pattern.confidence,
                    "reason": "temporal_decay"
                })

                # Update in database
                self.knowledge_base.store_pattern(pattern)

        except Exception as e:
            logger.error(f"Error evolving pattern {pattern.pattern_id}: {e}")

    def _optimize_knowledge_base(self):
        """Optimize knowledge base for performance"""
        try:
            # Clear old cache entries
            if len(self.pattern_cache) > 1000:
                self.pattern_cache.clear()

            if len(self.prediction_cache) > 500:
                self.prediction_cache.clear()

            logger.debug("Optimized knowledge base")

        except Exception as e:
            logger.error(f"Error optimizing knowledge base: {e}")

    def learn_from_failure(self, failure: 'CapturedFailure', context: Dict[str, Any] = None):
        """Learn from a single failure"""
        if not COMPREHENSIVE_TEST_AVAILABLE:
            return

        try:
            context = context or {}

            # Extract patterns from this failure
            error_patterns = self.pattern_engine.extract_error_message_patterns([failure.error_message])
            stack_patterns = self.pattern_engine.extract_stack_trace_patterns([failure.stack_trace])

            # Store or update patterns
            all_patterns = error_patterns + stack_patterns

            for pattern in all_patterns:
                # Check if similar pattern exists
                existing_pattern = self._find_similar_pattern(pattern)

                if existing_pattern:
                    # Update existing pattern
                    existing_pattern.frequency += 1
                    existing_pattern.last_seen = datetime.now()
                    existing_pattern.confidence = min(
                        0.99,
                        existing_pattern.confidence + 0.05
                    )

                    # Add component if not already tracked
                    if failure.component not in existing_pattern.affected_components:
                        existing_pattern.affected_components.append(failure.component)

                    # Store updated pattern
                    self.knowledge_base.store_pattern(existing_pattern)

                    # Record observation
                    self.knowledge_base.record_pattern_observation(
                        existing_pattern.pattern_id,
                        failure.component,
                        context
                    )

                else:
                    # Store new pattern
                    pattern.affected_components = [failure.component]
                    self.knowledge_base.store_pattern(pattern)

            logger.info(f"Learned from failure {failure.failure_id}, extracted {len(all_patterns)} patterns")

        except Exception as e:
            logger.error(f"Error learning from failure: {e}")

    def learn_from_remediation(
        self,
        outcome: 'RemediationOutcome',
        associated_failures: List['CapturedFailure']
    ):
        """Learn from remediation outcomes"""
        if not REMEDIATION_AVAILABLE or not COMPREHENSIVE_TEST_AVAILABLE:
            return

        try:
            # Find patterns associated with the failures that were remediated
            for failure in associated_failures:
                # Find patterns that match this failure
                matching_patterns = self._find_patterns_for_failure(failure)

                for pattern in matching_patterns:
                    # Record remediation outcome
                    success = outcome.result == RemediationResult.SUCCESS
                    self.knowledge_base.record_remediation_outcome(
                        pattern.pattern_id,
                        "agent_driven",  # Simplified
                        success,
                        outcome.execution_time,
                        {
                            "outcome_id": outcome.outcome_id,
                            "actions_executed": outcome.actions_executed,
                            "lessons_learned": outcome.lessons_learned
                        }
                    )

                    # Update pattern success rates
                    if success:
                        if "agent_driven" not in pattern.successful_remediations:
                            pattern.successful_remediations.append("agent_driven")
                    else:
                        if "agent_driven" not in pattern.failed_remediations:
                            pattern.failed_remediations.append("agent_driven")

                    # Store updated pattern
                    self.knowledge_base.store_pattern(pattern)

            logger.info(f"Learned from remediation {outcome.outcome_id}")

        except Exception as e:
            logger.error(f"Error learning from remediation: {e}")

    def learn_from_retry_session(self, session: 'RetrySession'):
        """Learn from retry session outcomes"""
        if not AUTOMATIC_RETRY_AVAILABLE:
            return

        try:
            # Extract patterns from retry behavior
            for attempt in session.retry_attempts:
                # Learn about strategy effectiveness
                strategy_pattern = FailurePattern(
                    pattern_id=f"retry_strategy_{attempt.strategy.value}_{int(time.time())}",
                    pattern_type=PatternType.RETRY_PATTERN,
                    pattern_signature=f"strategy:{attempt.strategy.value}",
                    pattern_description=f"Retry strategy: {attempt.strategy.value}",
                    confidence=0.6,
                    frequency=1,
                    first_seen=attempt.start_time,
                    last_seen=attempt.end_time or attempt.start_time,
                    context_patterns={
                        "strategy": attempt.strategy.value,
                        "modifications": attempt.modifications_applied,
                        "result": attempt.result.value if attempt.result else "unknown"
                    }
                )

                self.knowledge_base.store_pattern(strategy_pattern)

            logger.info(f"Learned from retry session {session.session_id}")

        except Exception as e:
            logger.error(f"Error learning from retry session: {e}")

    def _find_similar_pattern(self, target_pattern: FailurePattern) -> Optional[FailurePattern]:
        """Find existing similar pattern"""
        try:
            # Search for patterns of the same type with similar signatures
            similar_patterns = self.knowledge_base.search_patterns(
                pattern_type=target_pattern.pattern_type,
                min_confidence=0.1
            )

            # Simple similarity check based on signature
            for pattern in similar_patterns:
                if pattern.pattern_signature == target_pattern.pattern_signature:
                    return pattern

                # More sophisticated similarity could use ML techniques
                if self._calculate_pattern_similarity(pattern, target_pattern) > 0.8:
                    return pattern

        except Exception as e:
            logger.error(f"Error finding similar pattern: {e}")

        return None

    def _calculate_pattern_similarity(
        self,
        pattern1: FailurePattern,
        pattern2: FailurePattern
    ) -> float:
        """Calculate similarity between two patterns"""
        try:
            if pattern1.pattern_type != pattern2.pattern_type:
                return 0.0

            # Simple similarity based on description and signature overlap
            desc1_words = set(pattern1.pattern_description.lower().split())
            desc2_words = set(pattern2.pattern_description.lower().split())

            if not desc1_words or not desc2_words:
                return 0.0

            overlap = len(desc1_words.intersection(desc2_words))
            total = len(desc1_words.union(desc2_words))

            return overlap / total if total > 0 else 0.0

        except Exception:
            return 0.0

    def _find_patterns_for_failure(self, failure: 'CapturedFailure') -> List[FailurePattern]:
        """Find patterns that match a specific failure"""
        if not COMPREHENSIVE_TEST_AVAILABLE:
            return []

        matching_patterns = []

        try:
            # Search for patterns that might match this failure
            all_patterns = self.knowledge_base.search_patterns(min_confidence=0.3)

            for pattern in all_patterns:
                if self._pattern_matches_failure(pattern, failure):
                    matching_patterns.append(pattern)

        except Exception as e:
            logger.error(f"Error finding patterns for failure: {e}")

        return matching_patterns

    def _pattern_matches_failure(
        self,
        pattern: FailurePattern,
        failure: 'CapturedFailure'
    ) -> bool:
        """Check if a pattern matches a specific failure"""
        try:
            # Check component match
            if failure.component in pattern.affected_components:
                return True

            # Check error message match
            if pattern.pattern_type == PatternType.ERROR_MESSAGE_PATTERN:
                for error in pattern.associated_errors:
                    if error in failure.error_message or failure.error_message in error:
                        return True

            # Check stack trace match
            if pattern.pattern_type == PatternType.STACK_TRACE_PATTERN:
                for trace in pattern.associated_errors:
                    if trace in failure.stack_trace or failure.stack_trace in trace:
                        return True

        except Exception:
            pass

        return False

    def predict_failures(
        self,
        current_context: Dict[str, Any],
        time_horizon: str = "short_term"
    ) -> List[PatternPrediction]:
        """Predict potential failures based on learned patterns"""
        predictions = []

        try:
            # Get high-confidence patterns
            reliable_patterns = self.knowledge_base.search_patterns(min_confidence=0.7)

            for pattern in reliable_patterns:
                # Simple prediction logic: if pattern has been seen recently
                # and matches current context, predict potential occurrence
                prediction_confidence = self._calculate_prediction_confidence(
                    pattern, current_context
                )

                if prediction_confidence > 0.5:
                    prediction_id = f"pred_{pattern.pattern_id}_{int(time.time())}"

                    prediction = PatternPrediction(
                        prediction_id=prediction_id,
                        predicted_failure_type=pattern.pattern_type.value,
                        confidence=prediction_confidence,
                        supporting_patterns=[pattern.pattern_id],
                        risk_factors=self._identify_risk_factors(pattern, current_context),
                        prevention_suggestions=self._generate_prevention_suggestions(pattern),
                        time_horizon=time_horizon,
                        components_at_risk=pattern.affected_components
                    )

                    predictions.append(prediction)

            # Sort by confidence
            predictions.sort(key=lambda x: x.confidence, reverse=True)

            logger.info(f"Generated {len(predictions)} failure predictions")

        except Exception as e:
            logger.error(f"Error predicting failures: {e}")

        return predictions

    def _calculate_prediction_confidence(
        self,
        pattern: FailurePattern,
        context: Dict[str, Any]
    ) -> float:
        """Calculate confidence for failure prediction"""
        try:
            base_confidence = pattern.confidence

            # Adjust based on pattern frequency
            frequency_factor = min(1.0, pattern.frequency / 10.0)

            # Adjust based on recency
            days_since_last = (datetime.now() - pattern.last_seen).days
            recency_factor = max(0.1, 1.0 - (days_since_last / 30.0))

            # Context matching (simplified)
            context_factor = 0.5  # Default neutral
            if 'component' in context and context['component'] in pattern.affected_components:
                context_factor = 0.8

            prediction_confidence = base_confidence * frequency_factor * recency_factor * context_factor

            return min(0.99, prediction_confidence)

        except Exception:
            return 0.0

    def _identify_risk_factors(
        self,
        pattern: FailurePattern,
        context: Dict[str, Any]
    ) -> List[str]:
        """Identify risk factors for pattern occurrence"""
        risk_factors = []

        try:
            # Pattern-specific risk factors
            if pattern.pattern_type == PatternType.ERROR_MESSAGE_PATTERN:
                risk_factors.append("Error-prone code paths active")

            if pattern.pattern_type == PatternType.TEMPORAL_PATTERN:
                risk_factors.append("Peak usage time approaching")

            # Context-based risk factors
            if 'load' in context and context['load'] > 0.8:
                risk_factors.append("High system load")

            if pattern.frequency > 5:
                risk_factors.append("Recurring pattern with high frequency")

        except Exception:
            pass

        return risk_factors

    def _generate_prevention_suggestions(self, pattern: FailurePattern) -> List[str]:
        """Generate prevention suggestions for a pattern"""
        suggestions = []

        try:
            # Based on successful remediations
            if pattern.successful_remediations:
                suggestions.append(f"Apply proven remediation: {pattern.successful_remediations[0]}")

            # Pattern-specific suggestions
            if pattern.pattern_type == PatternType.ERROR_MESSAGE_PATTERN:
                suggestions.append("Review error-prone code sections")
                suggestions.append("Add defensive programming checks")

            if pattern.pattern_type == PatternType.TEMPORAL_PATTERN:
                suggestions.append("Schedule maintenance during low-usage periods")
                suggestions.append("Implement load balancing")

            # Generic suggestions
            suggestions.append("Monitor pattern indicators closely")
            suggestions.append("Prepare rollback procedures")

        except Exception:
            pass

        return suggestions

    def get_learning_statistics(self) -> Dict[str, Any]:
        """Get comprehensive learning statistics"""
        stats = self.knowledge_base.get_pattern_statistics()

        try:
            # Add system-level statistics
            stats.update({
                "learning_active": self.learning_active,
                "cache_size": len(self.pattern_cache),
                "prediction_cache_size": len(self.prediction_cache),
                "integrated_components": len(self.integrated_components),
                "ml_available": ML_AVAILABLE,
                "database_path": self.knowledge_base.db_path
            })

        except Exception as e:
            logger.error(f"Error getting learning statistics: {e}")

        return stats

    def shutdown(self):
        """Shutdown the learning system"""
        try:
            self.learning_active = False

            if self.learning_thread and self.learning_thread.is_alive():
                self.learning_thread.join(timeout=5.0)

            self.knowledge_base.close()

            logger.info("Shutdown persistent failure pattern learning system")

        except Exception as e:
            logger.error(f"Error during shutdown: {e}")

def main():
    """Main execution function for testing"""
    workspace = os.getcwd()

    # Create learning system
    learning_system = PersistentFailurePatternLearning(workspace)

    try:
        # Print configuration
        print("\n" + "="*60)
        print("PERSISTENT FAILURE PATTERN LEARNING SYSTEM")
        print("="*60)

        stats = learning_system.get_learning_statistics()
        print(f"Database: {stats.get('database_path', 'Not available')}")
        print(f"ML Available: {stats.get('ml_available', False)}")
        print(f"Learning Active: {stats.get('learning_active', False)}")

        if stats.get('patterns_by_type'):
            print("\nPattern Distribution:")
            for pattern_type, count in stats['patterns_by_type'].items():
                print(f"  {pattern_type}: {count}")

        print(f"\nHigh Confidence Patterns: {stats.get('high_confidence_patterns', 0)}")
        print(f"Recent Patterns (7 days): {stats.get('recent_patterns', 0)}")

        if stats.get('most_frequent_patterns'):
            print("\nMost Frequent Patterns:")
            for pattern_id, frequency in list(stats['most_frequent_patterns'].items())[:5]:
                print(f"  {pattern_id}: {frequency}")

        # Keep system running for demonstration
        print("\nLearning system is active. Press Ctrl+C to stop...")
        time.sleep(10)

    except KeyboardInterrupt:
        print("\nShutting down learning system...")

    finally:
        learning_system.shutdown()

if __name__ == "__main__":
    main()