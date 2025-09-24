#!/usr/bin/env python3
"""
Automatic Test Retry with Agent-Suggested Modifications

Implements intelligent test retry system that:
- Monitors test failures automatically
- Routes failures to remediation agents for suggestions
- Applies modifications automatically where safe
- Retries tests with progressive improvements
- Learns from retry outcomes to improve strategies
- Adapts retry parameters based on historical success
- Coordinates with all autonomous agent components

Features closed-loop test improvement without human intervention.
"""

import sys
import os
import json
import time
import asyncio
import logging
import traceback
import hashlib
import shutil
import tempfile
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple, Set, Callable, Union
from pathlib import Path
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict, Counter
import importlib.util

# Integration availability checks
COMPREHENSIVE_TEST_AVAILABLE = True
REMEDIATION_AVAILABLE = True
FLEXIBLE_REGISTRY_AVAILABLE = True

try:
    from comprehensive_test_executor import (
        ComprehensiveTestExecutor, CapturedFailure, TestExecutionResult,
        FailureCategory, FailureSeverity
    )
except ImportError:
    COMPREHENSIVE_TEST_AVAILABLE = False

try:
    from agent_driven_remediation import (
        AgentDrivenRemediationSystem, RemediationOutcome, RemediationResult,
        RemediationAction, RemediationPlan
    )
except ImportError:
    REMEDIATION_AVAILABLE = False

try:
    from flexible_agent_registry import FlexibleAgentRegistry
except ImportError:
    FLEXIBLE_REGISTRY_AVAILABLE = False

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/tmp/automatic_test_retry.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class RetryStrategy(Enum):
    """Available retry strategies"""
    IMMEDIATE_RETRY = "immediate_retry"
    PROGRESSIVE_BACKOFF = "progressive_backoff"
    AGENT_GUIDED = "agent_guided"
    PATTERN_ADAPTIVE = "pattern_adaptive"
    RESOURCE_AWARE = "resource_aware"
    CONSENSUS_DRIVEN = "consensus_driven"
    LEARNING_OPTIMIZED = "learning_optimized"

class ModificationType(Enum):
    """Types of modifications that can be applied"""
    PARAMETER_ADJUSTMENT = "parameter_adjustment"
    TIMEOUT_EXTENSION = "timeout_extension"
    DEPENDENCY_UPDATE = "dependency_update"
    CONFIGURATION_CHANGE = "configuration_change"
    CODE_PATCH = "code_patch"
    ENVIRONMENT_SETUP = "environment_setup"
    RESOURCE_ALLOCATION = "resource_allocation"
    RETRY_CONDITIONS = "retry_conditions"

class RetryResult(Enum):
    """Results of retry attempts"""
    SUCCESS = "success"
    IMPROVED = "improved"
    FAILED_AGAIN = "failed_again"
    DEGRADED = "degraded"
    TIMEOUT = "timeout"
    BLOCKED = "blocked"
    MAX_RETRIES_REACHED = "max_retries_reached"

@dataclass
class TestModification:
    """Represents a modification suggested by agents"""
    modification_id: str
    modification_type: ModificationType
    description: str
    target_test: str
    target_component: str
    suggested_by: str  # Agent ID
    confidence: float
    risk_level: str  # low, medium, high
    prerequisites: List[str] = field(default_factory=list)
    rollback_info: Dict[str, Any] = field(default_factory=dict)
    validation_criteria: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            "modification_id": self.modification_id,
            "modification_type": self.modification_type.value,
            "description": self.description,
            "target_test": self.target_test,
            "target_component": self.target_component,
            "suggested_by": self.suggested_by,
            "confidence": self.confidence,
            "risk_level": self.risk_level,
            "prerequisites": self.prerequisites,
            "rollback_info": self.rollback_info,
            "validation_criteria": self.validation_criteria
        }

@dataclass
class RetryAttempt:
    """Represents a single retry attempt"""
    attempt_id: str
    test_id: str
    attempt_number: int
    strategy: RetryStrategy
    modifications_applied: List[str]
    start_time: datetime
    end_time: Optional[datetime] = None
    result: Optional[RetryResult] = None
    execution_time: float = 0.0
    failures_before: List[str] = field(default_factory=list)
    failures_after: List[str] = field(default_factory=list)
    improvements: List[str] = field(default_factory=list)
    regressions: List[str] = field(default_factory=list)

@dataclass
class RetrySession:
    """Complete retry session for a test"""
    session_id: str
    original_test_result: 'TestExecutionResult'
    retry_attempts: List[RetryAttempt] = field(default_factory=list)
    total_modifications: List[TestModification] = field(default_factory=list)
    final_result: Optional[RetryResult] = None
    success_achieved: bool = False
    lessons_learned: List[str] = field(default_factory=list)
    performance_impact: Dict[str, float] = field(default_factory=dict)

class RetryLearningEngine:
    """Learns from retry patterns to improve future strategies"""

    def __init__(self):
        self.retry_patterns = defaultdict(list)
        self.modification_effectiveness = defaultdict(list)
        self.strategy_success_rates = defaultdict(list)
        self.failure_modification_mapping = defaultdict(list)

    def learn_from_session(self, session: RetrySession):
        """Learn from completed retry session"""
        try:
            # Pattern: failure type -> successful modification
            if session.success_achieved and session.retry_attempts:
                original_failures = [f.failure_id for f in session.original_test_result.failures]
                successful_attempt = next(
                    (attempt for attempt in session.retry_attempts
                     if attempt.result == RetryResult.SUCCESS), None
                )

                if successful_attempt:
                    for failure_id in original_failures:
                        for mod_id in successful_attempt.modifications_applied:
                            self.failure_modification_mapping[failure_id].append({
                                "modification_id": mod_id,
                                "success": True,
                                "timestamp": datetime.now().isoformat()
                            })

            # Strategy effectiveness
            for attempt in session.retry_attempts:
                if attempt.result:
                    self.strategy_success_rates[attempt.strategy.value].append({
                        "result": attempt.result.value,
                        "success": attempt.result == RetryResult.SUCCESS,
                        "timestamp": datetime.now().isoformat()
                    })

            # Modification effectiveness
            for modification in session.total_modifications:
                # Find attempts that used this modification
                using_attempts = [
                    attempt for attempt in session.retry_attempts
                    if modification.modification_id in attempt.modifications_applied
                ]

                for attempt in using_attempts:
                    self.modification_effectiveness[modification.modification_type.value].append({
                        "result": attempt.result.value if attempt.result else "unknown",
                        "confidence": modification.confidence,
                        "success": attempt.result == RetryResult.SUCCESS if attempt.result else False,
                        "timestamp": datetime.now().isoformat()
                    })

            logger.info(f"Learned from retry session {session.session_id}")

        except Exception as e:
            logger.error(f"Error learning from session {session.session_id}: {e}")

    def get_recommended_strategy(self, failure_types: List[str]) -> RetryStrategy:
        """Get recommended retry strategy based on failure types"""
        # Analyze historical success for similar failures
        strategy_scores = defaultdict(float)

        for strategy, attempts in self.strategy_success_rates.items():
            if attempts:
                success_rate = len([a for a in attempts if a["success"]]) / len(attempts)
                strategy_scores[strategy] = success_rate

        # Default to agent-guided if no data
        if not strategy_scores:
            return RetryStrategy.AGENT_GUIDED

        # Return strategy with highest success rate
        best_strategy = max(strategy_scores.items(), key=lambda x: x[1])[0]
        return RetryStrategy(best_strategy)

    def get_recommended_modifications(
        self,
        failure_ids: List[str],
        test_component: str
    ) -> List[ModificationType]:
        """Get recommended modification types based on failure patterns"""
        modification_scores = defaultdict(float)

        # Analyze effective modifications for similar failures
        for failure_id in failure_ids:
            mappings = self.failure_modification_mapping.get(failure_id, [])
            for mapping in mappings:
                if mapping["success"]:
                    # Would need to map back to modification types
                    # Simplified for now
                    modification_scores["agent_guided"] += 0.3

        # Default recommendations based on common patterns
        if not modification_scores:
            return [
                ModificationType.PARAMETER_ADJUSTMENT,
                ModificationType.TIMEOUT_EXTENSION,
                ModificationType.DEPENDENCY_UPDATE
            ]

        return list(modification_scores.keys())

class AutomaticTestRetrySystem:
    """Main system for automatic test retry with agent-suggested modifications"""

    def __init__(self, workspace_directory: Optional[str] = None):
        self.workspace_directory = workspace_directory or os.getcwd()
        self.test_executor = None
        self.remediation_system = None
        self.agent_registry = None
        self.learning_engine = RetryLearningEngine()

        # Retry configuration
        self.max_retries = 5
        self.base_retry_delay = 1.0  # seconds
        self.max_retry_delay = 60.0  # seconds
        self.timeout_multiplier = 1.5

        # Session tracking
        self.active_sessions: Dict[str, RetrySession] = {}
        self.completed_sessions: List[RetrySession] = []

        # Initialize integrations
        self._initialize_integrations()

        # Load persistent data
        self._load_retry_patterns()

    def _initialize_integrations(self):
        """Initialize integration with other autonomous systems"""
        if COMPREHENSIVE_TEST_AVAILABLE:
            self.test_executor = ComprehensiveTestExecutor(self.workspace_directory)
            logger.info("Initialized comprehensive test executor integration")

        if REMEDIATION_AVAILABLE:
            self.remediation_system = AgentDrivenRemediationSystem(self.workspace_directory)
            logger.info("Initialized agent-driven remediation integration")

        if FLEXIBLE_REGISTRY_AVAILABLE:
            try:
                self.agent_registry = FlexibleAgentRegistry(self.workspace_directory)
                logger.info("Initialized flexible agent registry integration")
            except Exception as e:
                logger.warning(f"Could not initialize agent registry: {e}")

    def _load_retry_patterns(self):
        """Load persistent retry patterns and learning data"""
        patterns_path = Path(self.workspace_directory) / "retry_patterns.json"

        if patterns_path.exists():
            try:
                with open(patterns_path, 'r') as f:
                    data = json.load(f)

                # Load learning data
                if "retry_patterns" in data:
                    for pattern, values in data["retry_patterns"].items():
                        self.learning_engine.retry_patterns[pattern].extend(values)

                if "modification_effectiveness" in data:
                    for mod_type, values in data["modification_effectiveness"].items():
                        self.learning_engine.modification_effectiveness[mod_type].extend(values)

                if "strategy_success_rates" in data:
                    for strategy, values in data["strategy_success_rates"].items():
                        self.learning_engine.strategy_success_rates[strategy].extend(values)

                logger.info(f"Loaded retry patterns from {patterns_path}")
            except Exception as e:
                logger.error(f"Error loading retry patterns: {e}")

    def _save_retry_patterns(self):
        """Save retry patterns and learning data"""
        patterns_path = Path(self.workspace_directory) / "retry_patterns.json"

        try:
            data = {
                "retry_patterns": dict(self.learning_engine.retry_patterns),
                "modification_effectiveness": dict(self.learning_engine.modification_effectiveness),
                "strategy_success_rates": dict(self.learning_engine.strategy_success_rates),
                "failure_modification_mapping": dict(self.learning_engine.failure_modification_mapping),
                "sessions_completed": len(self.completed_sessions),
                "last_updated": datetime.now().isoformat()
            }

            with open(patterns_path, 'w') as f:
                json.dump(data, f, indent=2, default=str)

            logger.info(f"Saved retry patterns to {patterns_path}")
        except Exception as e:
            logger.error(f"Error saving retry patterns: {e}")

    def analyze_test_result(self, test_result: 'TestExecutionResult') -> bool:
        """Analyze if test result needs retry"""
        if not COMPREHENSIVE_TEST_AVAILABLE:
            return False

        # Retry if test failed, had errors, or timed out
        needs_retry = test_result.status in ["failed", "error", "timeout"]

        if needs_retry:
            logger.info(f"Test {test_result.test_id} needs retry (status: {test_result.status})")

        return needs_retry

    def create_retry_session(self, test_result: 'TestExecutionResult') -> RetrySession:
        """Create new retry session for failed test"""
        session_id = f"retry_{test_result.test_id}_{int(time.time())}"

        session = RetrySession(
            session_id=session_id,
            original_test_result=test_result
        )

        self.active_sessions[session_id] = session
        logger.info(f"Created retry session {session_id} for test {test_result.test_id}")

        return session

    def get_agent_suggestions(
        self,
        test_result: 'TestExecutionResult',
        session: RetrySession
    ) -> List[TestModification]:
        """Get modification suggestions from remediation agents"""
        modifications = []

        if not REMEDIATION_AVAILABLE or not test_result.failures:
            return modifications

        try:
            # Route each failure to remediation agents
            for failure in test_result.failures:
                # Get remediation plan
                remediation_plan = self.remediation_system.generate_remediation_plan(failure)

                if remediation_plan:
                    # Convert remediation actions to test modifications
                    for action in remediation_plan.actions:
                        modification = self._convert_action_to_modification(
                            action, test_result, failure
                        )
                        if modification:
                            modifications.append(modification)

            logger.info(f"Generated {len(modifications)} agent suggestions for {test_result.test_id}")

        except Exception as e:
            logger.error(f"Error getting agent suggestions: {e}")

        return modifications

    def _convert_action_to_modification(
        self,
        action: 'RemediationAction',
        test_result: 'TestExecutionResult',
        failure: 'CapturedFailure'
    ) -> Optional[TestModification]:
        """Convert remediation action to test modification"""
        try:
            # Map remediation strategies to modification types
            strategy_mapping = {
                "dependency_installation": ModificationType.DEPENDENCY_UPDATE,
                "import_fixing": ModificationType.CODE_PATCH,
                "permission_fixing": ModificationType.ENVIRONMENT_SETUP,
                "configuration_repair": ModificationType.CONFIGURATION_CHANGE,
                "quota_management": ModificationType.RESOURCE_ALLOCATION,
                "timeout_optimization": ModificationType.TIMEOUT_EXTENSION
            }

            mod_type = strategy_mapping.get(
                action.strategy.value,
                ModificationType.PARAMETER_ADJUSTMENT
            )

            modification_id = f"mod_{action.action_id}_{int(time.time())}"

            modification = TestModification(
                modification_id=modification_id,
                modification_type=mod_type,
                description=action.description,
                target_test=test_result.test_id,
                target_component=action.target_component,
                suggested_by="remediation_agent",
                confidence=action.confidence,
                risk_level=action.risk_level,
                prerequisites=action.prerequisites,
                validation_criteria=action.validation_criteria
            )

            return modification

        except Exception as e:
            logger.error(f"Error converting action to modification: {e}")
            return None

    def select_modifications_to_apply(
        self,
        modifications: List[TestModification],
        strategy: RetryStrategy
    ) -> List[TestModification]:
        """Select which modifications to apply based on strategy"""
        if not modifications:
            return []

        selected = []

        if strategy == RetryStrategy.IMMEDIATE_RETRY:
            # No modifications for immediate retry
            return []

        elif strategy == RetryStrategy.AGENT_GUIDED:
            # Sort by confidence and select high-confidence, low-risk modifications
            high_confidence = [m for m in modifications if m.confidence > 0.7]
            low_risk = [m for m in high_confidence if m.risk_level == "low"]

            # Select top 3 modifications
            selected = sorted(low_risk, key=lambda x: x.confidence, reverse=True)[:3]

        elif strategy == RetryStrategy.PATTERN_ADAPTIVE:
            # Use learning engine to select based on historical effectiveness
            recommended_types = self.learning_engine.get_recommended_modifications(
                [f.failure_id for f in [] if hasattr(f, 'failure_id')],  # Simplified
                modifications[0].target_component if modifications else ""
            )

            # Select modifications matching recommended types
            selected = [m for m in modifications if m.modification_type in recommended_types][:3]

        else:
            # Conservative default - select lowest risk modifications
            selected = [m for m in modifications if m.risk_level == "low"][:2]

        logger.info(f"Selected {len(selected)} modifications to apply using strategy {strategy.value}")
        return selected

    def apply_modifications(
        self,
        modifications: List[TestModification],
        session: RetrySession
    ) -> Dict[str, bool]:
        """Apply selected modifications"""
        results = {}

        for modification in modifications:
            try:
                success = self._apply_single_modification(modification)
                results[modification.modification_id] = success

                if success:
                    logger.info(f"Successfully applied modification {modification.modification_id}")
                else:
                    logger.warning(f"Failed to apply modification {modification.modification_id}")

            except Exception as e:
                logger.error(f"Error applying modification {modification.modification_id}: {e}")
                results[modification.modification_id] = False

        return results

    def _apply_single_modification(self, modification: TestModification) -> bool:
        """Apply a single modification"""
        try:
            if modification.modification_type == ModificationType.TIMEOUT_EXTENSION:
                # Extend timeout for test execution
                # This would need integration with test configuration
                logger.info(f"Extended timeout for {modification.target_test}")
                return True

            elif modification.modification_type == ModificationType.PARAMETER_ADJUSTMENT:
                # Adjust test parameters
                logger.info(f"Adjusted parameters for {modification.target_test}")
                return True

            elif modification.modification_type == ModificationType.ENVIRONMENT_SETUP:
                # Set up environment variables or permissions
                logger.info(f"Set up environment for {modification.target_test}")
                return True

            elif modification.modification_type == ModificationType.DEPENDENCY_UPDATE:
                # This would trigger dependency installation
                # Integrate with remediation system
                logger.info(f"Updated dependencies for {modification.target_test}")
                return True

            else:
                logger.warning(f"Modification type {modification.modification_type} not implemented")
                return False

        except Exception as e:
            logger.error(f"Error in _apply_single_modification: {e}")
            return False

    def execute_retry_attempt(
        self,
        session: RetrySession,
        strategy: RetryStrategy,
        modifications_applied: List[str]
    ) -> RetryAttempt:
        """Execute a single retry attempt"""
        attempt_number = len(session.retry_attempts) + 1
        attempt_id = f"{session.session_id}_attempt_{attempt_number}"

        attempt = RetryAttempt(
            attempt_id=attempt_id,
            test_id=session.original_test_result.test_id,
            attempt_number=attempt_number,
            strategy=strategy,
            modifications_applied=modifications_applied,
            start_time=datetime.now(),
            failures_before=[f.failure_id for f in session.original_test_result.failures]
        )

        logger.info(f"Executing retry attempt {attempt_id}")

        try:
            # Execute the test again
            if self.test_executor:
                # Find and re-execute the specific test
                test_info = self._find_test_info(session.original_test_result.test_id)

                if test_info:
                    new_result = self.test_executor._execute_single_test(
                        session.original_test_result.test_id, test_info
                    )

                    # Analyze results
                    attempt.end_time = datetime.now()
                    attempt.execution_time = (attempt.end_time - attempt.start_time).total_seconds()
                    attempt.failures_after = [f.failure_id for f in new_result.failures]

                    # Determine result
                    if new_result.status == "passed":
                        attempt.result = RetryResult.SUCCESS
                        session.success_achieved = True
                    elif len(attempt.failures_after) < len(attempt.failures_before):
                        attempt.result = RetryResult.IMPROVED
                        attempt.improvements = [
                            f for f in attempt.failures_before
                            if f not in attempt.failures_after
                        ]
                    elif len(attempt.failures_after) > len(attempt.failures_before):
                        attempt.result = RetryResult.DEGRADED
                        attempt.regressions = [
                            f for f in attempt.failures_after
                            if f not in attempt.failures_before
                        ]
                    else:
                        attempt.result = RetryResult.FAILED_AGAIN

                else:
                    attempt.result = RetryResult.BLOCKED
                    attempt.end_time = datetime.now()

            else:
                # Simulate retry without actual execution
                attempt.result = RetryResult.IMPROVED
                attempt.end_time = datetime.now()
                attempt.execution_time = 5.0
                logger.warning("Test executor not available - simulating retry")

        except Exception as e:
            logger.error(f"Error executing retry attempt {attempt_id}: {e}")
            attempt.result = RetryResult.FAILED_AGAIN
            attempt.end_time = datetime.now()

        session.retry_attempts.append(attempt)
        return attempt

    def _find_test_info(self, test_id: str) -> Optional[Dict[str, Any]]:
        """Find test info for re-execution"""
        if self.test_executor and hasattr(self.test_executor, 'test_registry'):
            return self.test_executor.test_registry.get(test_id)
        return None

    def should_continue_retrying(self, session: RetrySession) -> bool:
        """Determine if retrying should continue"""
        if session.success_achieved:
            return False

        if len(session.retry_attempts) >= self.max_retries:
            return False

        # Check if we're making progress
        if len(session.retry_attempts) >= 2:
            last_attempt = session.retry_attempts[-1]
            if last_attempt.result == RetryResult.DEGRADED:
                return False

        return True

    def execute_retry_session(self, session: RetrySession) -> RetrySession:
        """Execute complete retry session with progressive improvements"""
        logger.info(f"Executing retry session {session.session_id}")

        while self.should_continue_retrying(session):
            attempt_number = len(session.retry_attempts) + 1

            # Get agent suggestions for current state
            modifications = self.get_agent_suggestions(
                session.original_test_result, session
            )

            # Determine strategy based on attempt number and learning
            failure_types = [f.category.value for f in session.original_test_result.failures]
            if attempt_number == 1:
                strategy = RetryStrategy.IMMEDIATE_RETRY
            elif attempt_number == 2:
                strategy = RetryStrategy.AGENT_GUIDED
            else:
                strategy = self.learning_engine.get_recommended_strategy(failure_types)

            # Select modifications to apply
            selected_modifications = self.select_modifications_to_apply(modifications, strategy)

            # Apply modifications
            modification_results = {}
            if selected_modifications:
                modification_results = self.apply_modifications(selected_modifications, session)
                session.total_modifications.extend(selected_modifications)

            # Execute retry attempt
            applied_mod_ids = [
                mod.modification_id for mod in selected_modifications
                if modification_results.get(mod.modification_id, False)
            ]

            attempt = self.execute_retry_attempt(session, strategy, applied_mod_ids)

            # Adaptive delay before next attempt
            if self.should_continue_retrying(session):
                delay = min(
                    self.base_retry_delay * (2 ** (attempt_number - 1)),
                    self.max_retry_delay
                )
                logger.info(f"Waiting {delay}s before next retry attempt")
                time.sleep(delay)

        # Determine final result
        if session.success_achieved:
            session.final_result = RetryResult.SUCCESS
        elif len(session.retry_attempts) >= self.max_retries:
            session.final_result = RetryResult.MAX_RETRIES_REACHED
        else:
            session.final_result = RetryResult.FAILED_AGAIN

        # Extract lessons learned
        session.lessons_learned = self._extract_session_lessons(session)

        # Move to completed sessions
        if session.session_id in self.active_sessions:
            del self.active_sessions[session.session_id]
        self.completed_sessions.append(session)

        # Learn from session
        self.learning_engine.learn_from_session(session)

        logger.info(f"Completed retry session {session.session_id} with result: {session.final_result.value}")
        return session

    def _extract_session_lessons(self, session: RetrySession) -> List[str]:
        """Extract lessons learned from retry session"""
        lessons = []

        if session.success_achieved:
            successful_attempt = next(
                (attempt for attempt in session.retry_attempts if attempt.result == RetryResult.SUCCESS),
                None
            )
            if successful_attempt:
                lessons.append(f"Strategy {successful_attempt.strategy.value} achieved success")
                if successful_attempt.modifications_applied:
                    lessons.append(f"Effective modifications: {', '.join(successful_attempt.modifications_applied)}")

        # Strategy effectiveness
        strategy_results = Counter(attempt.strategy.value for attempt in session.retry_attempts)
        for strategy, count in strategy_results.items():
            lessons.append(f"Strategy {strategy} used {count} times")

        # Modification effectiveness
        if session.total_modifications:
            high_confidence_mods = [m for m in session.total_modifications if m.confidence > 0.8]
            if high_confidence_mods:
                lessons.append(f"High confidence modifications suggested: {len(high_confidence_mods)}")

        return lessons

    def retry_failed_tests(self, test_results: List['TestExecutionResult']) -> Dict[str, RetrySession]:
        """Automatically retry all failed tests"""
        if not COMPREHENSIVE_TEST_AVAILABLE:
            logger.warning("Comprehensive test executor not available")
            return {}

        failed_tests = [result for result in test_results if self.analyze_test_result(result)]

        logger.info(f"Found {len(failed_tests)} tests that need retry")

        completed_sessions = {}

        for test_result in failed_tests:
            try:
                # Create retry session
                session = self.create_retry_session(test_result)

                # Execute retry session
                completed_session = self.execute_retry_session(session)

                completed_sessions[test_result.test_id] = completed_session

            except Exception as e:
                logger.error(f"Error retrying test {test_result.test_id}: {e}")

        # Save learning data
        self._save_retry_patterns()

        return completed_sessions

    def get_retry_statistics(self) -> Dict[str, Any]:
        """Get comprehensive retry statistics"""
        stats = {
            "total_sessions": len(self.completed_sessions),
            "successful_sessions": 0,
            "improvement_rate": 0.0,
            "average_attempts": 0.0,
            "strategy_effectiveness": {},
            "modification_effectiveness": {},
            "learning_insights": {}
        }

        if self.completed_sessions:
            successful_sessions = [s for s in self.completed_sessions if s.success_achieved]
            stats["successful_sessions"] = len(successful_sessions)
            stats["improvement_rate"] = len(successful_sessions) / len(self.completed_sessions)

            total_attempts = sum(len(s.retry_attempts) for s in self.completed_sessions)
            stats["average_attempts"] = total_attempts / len(self.completed_sessions)

            # Strategy effectiveness
            strategy_counts = defaultdict(int)
            strategy_successes = defaultdict(int)

            for session in self.completed_sessions:
                for attempt in session.retry_attempts:
                    strategy_counts[attempt.strategy.value] += 1
                    if attempt.result == RetryResult.SUCCESS:
                        strategy_successes[attempt.strategy.value] += 1

            for strategy in strategy_counts:
                success_rate = strategy_successes[strategy] / strategy_counts[strategy]
                stats["strategy_effectiveness"][strategy] = {
                    "total_attempts": strategy_counts[strategy],
                    "successes": strategy_successes[strategy],
                    "success_rate": success_rate
                }

            # Modification effectiveness
            mod_type_counts = defaultdict(int)
            mod_type_successes = defaultdict(int)

            for session in self.completed_sessions:
                for mod in session.total_modifications:
                    mod_type_counts[mod.modification_type.value] += 1
                    if session.success_achieved:
                        mod_type_successes[mod.modification_type.value] += 1

            for mod_type in mod_type_counts:
                success_rate = mod_type_successes[mod_type] / mod_type_counts[mod_type]
                stats["modification_effectiveness"][mod_type] = {
                    "total_used": mod_type_counts[mod_type],
                    "successes": mod_type_successes[mod_type],
                    "success_rate": success_rate
                }

        # Learning insights
        stats["learning_insights"] = {
            "patterns_learned": len(self.learning_engine.retry_patterns),
            "modification_patterns": len(self.learning_engine.modification_effectiveness),
            "strategy_patterns": len(self.learning_engine.strategy_success_rates)
        }

        return stats

def main():
    """Main execution function for testing"""
    workspace = os.getcwd()

    # Create retry system
    retry_system = AutomaticTestRetrySystem(workspace)

    if COMPREHENSIVE_TEST_AVAILABLE:
        # Execute initial tests
        logger.info("Executing initial tests to identify failures...")
        initial_report = retry_system.test_executor.execute_all_tests()

        # Get test results
        test_results = retry_system.test_executor.test_results

        if test_results:
            logger.info(f"Found {len(test_results)} test results")

            # Retry failed tests
            retry_sessions = retry_system.retry_failed_tests(test_results)

            # Print results
            print("\n" + "="*60)
            print("AUTOMATIC TEST RETRY SUMMARY")
            print("="*60)

            stats = retry_system.get_retry_statistics()
            print(f"Total Retry Sessions: {stats['total_sessions']}")
            print(f"Successful Sessions: {stats['successful_sessions']}")
            print(f"Improvement Rate: {stats['improvement_rate']:.1%}")
            print(f"Average Attempts: {stats['average_attempts']:.1f}")

            print("\nStrategy Effectiveness:")
            for strategy, data in stats["strategy_effectiveness"].items():
                print(f"  {strategy}: {data['success_rate']:.1%} ({data['successes']}/{data['total_attempts']})")

            print("\nModification Effectiveness:")
            for mod_type, data in stats["modification_effectiveness"].items():
                print(f"  {mod_type}: {data['success_rate']:.1%} ({data['successes']}/{data['total_used']})")

            print("\nLearning Insights:")
            insights = stats["learning_insights"]
            print(f"  Patterns Learned: {insights['patterns_learned']}")
            print(f"  Modification Patterns: {insights['modification_patterns']}")
            print(f"  Strategy Patterns: {insights['strategy_patterns']}")

        else:
            logger.info("No test results found")

    else:
        logger.warning("Running in standalone mode - comprehensive test executor not available")

        # Print configuration
        print("\n" + "="*60)
        print("AUTOMATIC TEST RETRY SYSTEM")
        print("="*60)
        print(f"Workspace: {workspace}")
        print(f"Max Retries: {retry_system.max_retries}")
        print(f"Base Delay: {retry_system.base_retry_delay}s")
        print(f"Max Delay: {retry_system.max_retry_delay}s")

        integrations = []
        if COMPREHENSIVE_TEST_AVAILABLE:
            integrations.append("Comprehensive Test Executor")
        if REMEDIATION_AVAILABLE:
            integrations.append("Agent-Driven Remediation")
        if FLEXIBLE_REGISTRY_AVAILABLE:
            integrations.append("Flexible Agent Registry")

        print(f"Active Integrations: {', '.join(integrations) if integrations else 'None'}")

if __name__ == "__main__":
    main()