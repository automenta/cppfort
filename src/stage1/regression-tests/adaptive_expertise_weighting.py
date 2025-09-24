#!/usr/bin/env python3
"""
Adaptive Expertise Weighting System - Dynamically weights agent contributions based on performance metrics.
Learns which agents are best at which types of tasks and adapts expertise ratings over time.
"""

import asyncio
import json
import time
import uuid
import math
import statistics
from pathlib import Path
from typing import Dict, Any, List, Optional, Union, Callable, Set, Tuple, NamedTuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from collections import defaultdict, deque
from enum import Enum
import threading

# Import existing systems
try:
    from flexible_consensus_builder import get_flexible_consensus_builder, AgentContribution
    from shared_state_manager import get_shared_state_manager
    from agent_communication_protocol import get_communication_protocol
    from dynamic_routing_engine import DynamicRoutingEngine
    INTEGRATION_AVAILABLE = True
except ImportError:
    INTEGRATION_AVAILABLE = False

class TaskType(str, Enum):
    """Types of tasks for expertise tracking"""
    TEMPLATE_ANALYSIS = "template_analysis"
    PARSING_ERROR = "parsing_error"
    CODE_GENERATION = "code_generation"
    ERROR_DIAGNOSIS = "error_diagnosis"
    PATTERN_RECOGNITION = "pattern_recognition"
    CONSENSUS_BUILDING = "consensus_building"
    OPTIMIZATION = "optimization"
    VALIDATION = "validation"
    DEBUGGING = "debugging"
    ARCHITECTURE = "architecture"

class PerformanceOutcome(str, Enum):
    """Outcomes of agent performance"""
    SUCCESS = "success"
    PARTIAL_SUCCESS = "partial_success"
    FAILURE = "failure"
    TIMEOUT = "timeout"
    ERROR = "error"

@dataclass
class PerformanceRecord:
    """Record of agent performance on a specific task"""
    record_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    agent_id: str = ""
    task_type: TaskType = TaskType.ERROR_DIAGNOSIS
    task_context: Dict[str, Any] = field(default_factory=dict)

    # Performance metrics
    outcome: PerformanceOutcome = PerformanceOutcome.SUCCESS
    confidence_claimed: float = 0.5
    accuracy_achieved: float = 0.0
    response_time: float = 0.0
    resource_usage: Dict[str, float] = field(default_factory=dict)

    # Quality metrics
    solution_quality: float = 0.0
    innovation_score: float = 0.0
    collaboration_effectiveness: float = 0.0

    # Timestamps
    task_started: float = field(default_factory=time.time)
    task_completed: Optional[float] = None

    # Context
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class ExpertiseProfile:
    """Dynamic expertise profile for an agent"""
    agent_id: str

    # Task-specific expertise ratings (0.0 to 1.0)
    task_expertise: Dict[TaskType, float] = field(default_factory=lambda: defaultdict(float))

    # Historical performance
    performance_history: deque = field(default_factory=lambda: deque(maxlen=100))  # Last 100 records
    success_rates: Dict[TaskType, float] = field(default_factory=lambda: defaultdict(float))
    average_accuracy: Dict[TaskType, float] = field(default_factory=lambda: defaultdict(float))
    average_response_time: Dict[TaskType, float] = field(default_factory=lambda: defaultdict(float))

    # Adaptive metrics
    confidence_calibration: Dict[TaskType, float] = field(default_factory=lambda: defaultdict(float))  # How well claimed confidence matches actual performance
    learning_rate: float = 0.1
    expertise_momentum: Dict[TaskType, float] = field(default_factory=lambda: defaultdict(float))

    # Collaboration metrics
    consensus_contribution_quality: float = 0.5
    leadership_effectiveness: float = 0.5
    peer_recognition_score: float = 0.5

    # Temporal patterns
    peak_performance_times: List[Tuple[int, int]] = field(default_factory=list)  # (hour, minute) tuples
    performance_trends: Dict[str, float] = field(default_factory=dict)

    # Last update
    last_updated: float = field(default_factory=time.time)

class PerformanceMetricsCollector:
    """Collects and processes agent performance metrics"""

    def __init__(self):
        self.active_tasks: Dict[str, PerformanceRecord] = {}
        self.completed_records: List[PerformanceRecord] = []
        self.collection_callbacks: List[Callable] = []

    def start_task_tracking(self, agent_id: str, task_type: TaskType,
                          task_context: Dict[str, Any] = None,
                          claimed_confidence: float = 0.5) -> str:
        """Start tracking performance for a new task"""

        record = PerformanceRecord(
            agent_id=agent_id,
            task_type=task_type,
            task_context=task_context or {},
            confidence_claimed=claimed_confidence,
            task_started=time.time()
        )

        self.active_tasks[record.record_id] = record
        return record.record_id

    def complete_task_tracking(self, record_id: str, outcome: PerformanceOutcome,
                             accuracy_achieved: float = 0.0,
                             solution_quality: float = 0.0,
                             additional_metrics: Dict[str, float] = None):
        """Complete task tracking with results"""

        if record_id not in self.active_tasks:
            return False

        record = self.active_tasks[record_id]
        record.task_completed = time.time()
        record.outcome = outcome
        record.accuracy_achieved = accuracy_achieved
        record.solution_quality = solution_quality
        record.response_time = record.task_completed - record.task_started

        if additional_metrics:
            record.metadata.update(additional_metrics)

        # Calculate derived metrics
        record.innovation_score = self._calculate_innovation_score(record)

        # Move to completed records
        self.completed_records.append(record)
        del self.active_tasks[record_id]

        # Notify callbacks
        for callback in self.collection_callbacks:
            try:
                callback(record)
            except Exception as e:
                print(f"Performance callback error: {e}")

        return True

    def _calculate_innovation_score(self, record: PerformanceRecord) -> float:
        """Calculate how innovative the agent's solution was"""

        # Look at similar tasks in history
        similar_tasks = [r for r in self.completed_records[-50:]  # Last 50 records
                        if r.task_type == record.task_type and r.agent_id != record.agent_id]

        if not similar_tasks:
            return 0.5  # No comparison data

        # Compare solution quality to historical average
        avg_quality = statistics.mean([r.solution_quality for r in similar_tasks])

        if record.solution_quality > avg_quality * 1.2:  # 20% better than average
            return min(1.0, 0.5 + (record.solution_quality - avg_quality))
        else:
            return max(0.0, 0.5 - (avg_quality - record.solution_quality))

    def get_agent_performance_summary(self, agent_id: str, days: int = 30) -> Dict[str, Any]:
        """Get performance summary for an agent"""

        cutoff_time = time.time() - (days * 24 * 3600)
        recent_records = [r for r in self.completed_records
                         if r.agent_id == agent_id and r.task_completed and r.task_completed > cutoff_time]

        if not recent_records:
            return {"message": "No recent performance data"}

        # Calculate summary statistics
        total_tasks = len(recent_records)
        successful_tasks = len([r for r in recent_records if r.outcome == PerformanceOutcome.SUCCESS])

        task_type_performance = defaultdict(list)
        for record in recent_records:
            task_type_performance[record.task_type].append(record)

        summary = {
            "agent_id": agent_id,
            "period_days": days,
            "total_tasks": total_tasks,
            "success_rate": successful_tasks / total_tasks if total_tasks > 0 else 0.0,
            "average_accuracy": statistics.mean([r.accuracy_achieved for r in recent_records]),
            "average_response_time": statistics.mean([r.response_time for r in recent_records]),
            "average_solution_quality": statistics.mean([r.solution_quality for r in recent_records]),
            "task_type_breakdown": {}
        }

        # Task-specific breakdown
        for task_type, records in task_type_performance.items():
            task_successes = len([r for r in records if r.outcome == PerformanceOutcome.SUCCESS])
            summary["task_type_breakdown"][task_type] = {
                "count": len(records),
                "success_rate": task_successes / len(records),
                "avg_accuracy": statistics.mean([r.accuracy_achieved for r in records]),
                "avg_quality": statistics.mean([r.solution_quality for r in records])
            }

        return summary

class AdaptiveExpertiseEngine:
    """Engine for adaptive expertise weighting based on performance"""

    def __init__(self):
        self.expertise_profiles: Dict[str, ExpertiseProfile] = {}
        self.performance_collector = PerformanceMetricsCollector()
        self.expertise_update_lock = threading.RLock()

        # Learning parameters
        self.learning_rate = 0.1
        self.momentum_factor = 0.9
        self.expertise_decay_rate = 0.01  # Slow decay over time

        # Integration with other systems
        if INTEGRATION_AVAILABLE:
            self.state_manager = get_shared_state_manager()
            self.performance_collector.collection_callbacks.append(self._on_performance_record)
        else:
            self.state_manager = None

        # Load existing expertise profiles
        self._load_expertise_profiles()

    def _load_expertise_profiles(self):
        """Load existing expertise profiles from storage"""
        try:
            if self.state_manager:
                profiles_data = self.state_manager.get_state("expertise.profiles", default={})

                for agent_id, profile_data in profiles_data.items():
                    profile = ExpertiseProfile(agent_id=agent_id)

                    # Restore task expertise
                    task_expertise_data = profile_data.get("task_expertise", {})
                    profile.task_expertise = {
                        TaskType(task_type): score
                        for task_type, score in task_expertise_data.items()
                        if task_type in TaskType.__members__
                    }

                    # Restore other metrics
                    profile.success_rates = defaultdict(float, profile_data.get("success_rates", {}))
                    profile.average_accuracy = defaultdict(float, profile_data.get("average_accuracy", {}))
                    profile.confidence_calibration = defaultdict(float, profile_data.get("confidence_calibration", {}))
                    profile.consensus_contribution_quality = profile_data.get("consensus_contribution_quality", 0.5)

                    self.expertise_profiles[agent_id] = profile

        except Exception as e:
            print(f"Expertise profile loading error: {e}")

    def _save_expertise_profiles(self):
        """Save expertise profiles to persistent storage"""
        try:
            if self.state_manager:
                profiles_data = {}

                for agent_id, profile in self.expertise_profiles.items():
                    profiles_data[agent_id] = {
                        "task_expertise": {task_type.value: score for task_type, score in profile.task_expertise.items()},
                        "success_rates": dict(profile.success_rates),
                        "average_accuracy": dict(profile.average_accuracy),
                        "confidence_calibration": dict(profile.confidence_calibration),
                        "consensus_contribution_quality": profile.consensus_contribution_quality,
                        "last_updated": profile.last_updated
                    }

                self.state_manager.set_state(
                    "expertise.profiles",
                    profiles_data,
                    "adaptive_expertise_engine",
                    {"save_timestamp": time.time()}
                )

        except Exception as e:
            print(f"Expertise profile saving error: {e}")

    def _on_performance_record(self, record: PerformanceRecord):
        """Callback when a performance record is completed"""
        asyncio.create_task(self._update_expertise_from_performance(record))

    async def _update_expertise_from_performance(self, record: PerformanceRecord):
        """Update agent expertise based on performance record"""

        with self.expertise_update_lock:
            agent_id = record.agent_id

            # Get or create expertise profile
            if agent_id not in self.expertise_profiles:
                self.expertise_profiles[agent_id] = ExpertiseProfile(agent_id=agent_id)

            profile = self.expertise_profiles[agent_id]

            # Add to performance history
            profile.performance_history.append(record)

            # Update task-specific expertise
            await self._update_task_expertise(profile, record)

            # Update success rates
            self._update_success_rates(profile, record)

            # Update confidence calibration
            self._update_confidence_calibration(profile, record)

            # Update collaboration metrics if applicable
            await self._update_collaboration_metrics(profile, record)

            # Update temporal patterns
            self._update_temporal_patterns(profile, record)

            profile.last_updated = time.time()

        # Save updated profiles
        self._save_expertise_profiles()

    async def _update_task_expertise(self, profile: ExpertiseProfile, record: PerformanceRecord):
        """Update task-specific expertise rating"""

        task_type = record.task_type

        # Calculate performance score (0.0 to 1.0)
        performance_score = self._calculate_performance_score(record)

        # Get current expertise level
        current_expertise = profile.task_expertise.get(task_type, 0.5)

        # Calculate expertise change using momentum
        expertise_momentum = profile.expertise_momentum.get(task_type, 0.0)
        expertise_change = self.learning_rate * (performance_score - current_expertise)

        # Apply momentum
        new_momentum = self.momentum_factor * expertise_momentum + expertise_change
        profile.expertise_momentum[task_type] = new_momentum

        # Update expertise with momentum
        new_expertise = current_expertise + new_momentum

        # Apply bounds and decay
        new_expertise = max(0.1, min(0.9, new_expertise))  # Keep within bounds

        # Apply gradual decay to prevent stagnation
        if time.time() - profile.last_updated > 86400:  # 24 hours
            new_expertise *= (1.0 - self.expertise_decay_rate)

        profile.task_expertise[task_type] = new_expertise

    def _calculate_performance_score(self, record: PerformanceRecord) -> float:
        """Calculate overall performance score from record"""

        # Base score from outcome
        outcome_scores = {
            PerformanceOutcome.SUCCESS: 1.0,
            PerformanceOutcome.PARTIAL_SUCCESS: 0.7,
            PerformanceOutcome.FAILURE: 0.2,
            PerformanceOutcome.TIMEOUT: 0.1,
            PerformanceOutcome.ERROR: 0.0
        }

        base_score = outcome_scores.get(record.outcome, 0.0)

        # Adjust for accuracy
        accuracy_weight = 0.3
        accuracy_score = record.accuracy_achieved * accuracy_weight

        # Adjust for solution quality
        quality_weight = 0.2
        quality_score = record.solution_quality * quality_weight

        # Adjust for response time (faster is better, up to a point)
        time_weight = 0.1
        optimal_time = 10.0  # 10 seconds considered optimal
        time_score = max(0.0, 1.0 - abs(record.response_time - optimal_time) / optimal_time) * time_weight

        # Innovation bonus
        innovation_weight = 0.1
        innovation_score = record.innovation_score * innovation_weight

        # Combine scores
        total_score = base_score * (1.0 - accuracy_weight - quality_weight - time_weight - innovation_weight)
        total_score += accuracy_score + quality_score + time_score + innovation_score

        return min(1.0, max(0.0, total_score))

    def _update_success_rates(self, profile: ExpertiseProfile, record: PerformanceRecord):
        """Update task-specific success rates"""

        task_type = record.task_type

        # Get recent records for this task type
        recent_records = [r for r in profile.performance_history
                         if r.task_type == task_type][-10:]  # Last 10 records

        if recent_records:
            successes = len([r for r in recent_records if r.outcome == PerformanceOutcome.SUCCESS])
            profile.success_rates[task_type] = successes / len(recent_records)

            # Update average accuracy
            accuracies = [r.accuracy_achieved for r in recent_records]
            profile.average_accuracy[task_type] = statistics.mean(accuracies)

            # Update average response time
            response_times = [r.response_time for r in recent_records]
            profile.average_response_time[task_type] = statistics.mean(response_times)

    def _update_confidence_calibration(self, profile: ExpertiseProfile, record: PerformanceRecord):
        """Update how well the agent's claimed confidence matches actual performance"""

        task_type = record.task_type

        # Calculate calibration error
        claimed_confidence = record.confidence_claimed
        actual_performance = self._calculate_performance_score(record)

        calibration_error = abs(claimed_confidence - actual_performance)

        # Good calibration has low error
        calibration_score = max(0.0, 1.0 - calibration_error)

        # Update running average
        current_calibration = profile.confidence_calibration.get(task_type, 0.5)
        profile.confidence_calibration[task_type] = (
            0.9 * current_calibration + 0.1 * calibration_score
        )

    async def _update_collaboration_metrics(self, profile: ExpertiseProfile, record: PerformanceRecord):
        """Update collaboration and consensus metrics"""

        # Check if this was part of a consensus
        if "consensus_id" in record.metadata:
            consensus_id = record.metadata["consensus_id"]

            # Get consensus results from flexible consensus builder
            if INTEGRATION_AVAILABLE:
                consensus_builder = get_flexible_consensus_builder()
                # This would need consensus results tracking to fully implement
                # For now, use a simple heuristic

                if record.outcome == PerformanceOutcome.SUCCESS:
                    profile.consensus_contribution_quality = min(1.0,
                        profile.consensus_contribution_quality * 0.9 + 0.1 * 1.0)
                else:
                    profile.consensus_contribution_quality = max(0.0,
                        profile.consensus_contribution_quality * 0.9 + 0.1 * 0.2)

    def _update_temporal_patterns(self, profile: ExpertiseProfile, record: PerformanceRecord):
        """Update temporal performance patterns"""

        if record.task_completed:
            # Extract time of day
            task_time = datetime.fromtimestamp(record.task_completed)
            hour_minute = (task_time.hour, task_time.minute)

            # Track if this was a good performance
            if record.outcome == PerformanceOutcome.SUCCESS and record.accuracy_achieved > 0.7:
                profile.peak_performance_times.append(hour_minute)

                # Keep only recent peak times (last 100)
                if len(profile.peak_performance_times) > 100:
                    profile.peak_performance_times = profile.peak_performance_times[-100:]

    def get_agent_expertise_weight(self, agent_id: str, task_type: TaskType,
                                 context: Dict[str, Any] = None) -> float:
        """Get adaptive expertise weight for an agent on a specific task type"""

        if agent_id not in self.expertise_profiles:
            return 0.5  # Neutral weight for unknown agents

        profile = self.expertise_profiles[agent_id]

        # Base expertise weight
        base_expertise = profile.task_expertise.get(task_type, 0.5)

        # Adjust for success rate
        success_rate = profile.success_rates.get(task_type, 0.5)
        success_adjustment = (success_rate - 0.5) * 0.2  # +/- 0.1 adjustment

        # Adjust for confidence calibration
        calibration = profile.confidence_calibration.get(task_type, 0.5)
        calibration_adjustment = (calibration - 0.5) * 0.1  # +/- 0.05 adjustment

        # Adjust for recent performance trend
        trend_adjustment = self._calculate_trend_adjustment(profile, task_type)

        # Context-specific adjustments
        context_adjustment = self._calculate_context_adjustment(profile, task_type, context)

        # Combine all adjustments
        final_weight = base_expertise + success_adjustment + calibration_adjustment + trend_adjustment + context_adjustment

        # Apply bounds
        final_weight = max(0.1, min(1.0, final_weight))

        return final_weight

    def _calculate_trend_adjustment(self, profile: ExpertiseProfile, task_type: TaskType) -> float:
        """Calculate adjustment based on recent performance trend"""

        recent_records = [r for r in profile.performance_history[-10:]  # Last 10 records
                         if r.task_type == task_type]

        if len(recent_records) < 3:
            return 0.0

        # Calculate trend in performance scores
        scores = [self._calculate_performance_score(r) for r in recent_records]

        # Simple linear trend
        if len(scores) >= 2:
            trend = scores[-1] - scores[0]  # Recent vs oldest
            return trend * 0.1  # Small adjustment based on trend

        return 0.0

    def _calculate_context_adjustment(self, profile: ExpertiseProfile,
                                   task_type: TaskType, context: Dict[str, Any]) -> float:
        """Calculate adjustment based on task context"""

        if not context:
            return 0.0

        adjustment = 0.0

        # Time-of-day adjustment
        current_hour = datetime.now().hour
        peak_hours = [hour for hour, _ in profile.peak_performance_times]

        if peak_hours:
            hour_counts = Counter(peak_hours)
            if current_hour in hour_counts:
                # Bonus if current time matches historical peak performance times
                peak_frequency = hour_counts[current_hour] / len(peak_hours)
                if peak_frequency > 0.2:  # 20% or more of peaks at this hour
                    adjustment += 0.05

        # Complexity adjustment
        if "complexity" in context:
            complexity = context["complexity"]
            # Some agents might be better at complex tasks
            complexity_performance = self._get_complexity_performance(profile, task_type)

            if complexity == "high" and complexity_performance > 0.7:
                adjustment += 0.05
            elif complexity == "low" and complexity_performance < 0.3:
                adjustment -= 0.05

        return adjustment

    def _get_complexity_performance(self, profile: ExpertiseProfile, task_type: TaskType) -> float:
        """Get agent's performance on complex tasks of this type"""

        complex_records = [r for r in profile.performance_history
                          if r.task_type == task_type and
                          r.metadata.get("complexity") == "high"]

        if not complex_records:
            return 0.5

        complex_scores = [self._calculate_performance_score(r) for r in complex_records]
        return statistics.mean(complex_scores)

    def get_top_experts(self, task_type: TaskType, limit: int = 5,
                       context: Dict[str, Any] = None) -> List[Tuple[str, float]]:
        """Get top experts for a specific task type"""

        expert_weights = []

        for agent_id in self.expertise_profiles:
            weight = self.get_agent_expertise_weight(agent_id, task_type, context)
            expert_weights.append((agent_id, weight))

        # Sort by weight descending
        expert_weights.sort(key=lambda x: x[1], reverse=True)

        return expert_weights[:limit]

    def start_performance_tracking(self, agent_id: str, task_type: TaskType,
                                 context: Dict[str, Any] = None,
                                 claimed_confidence: float = 0.5) -> str:
        """Start tracking performance for a task"""
        return self.performance_collector.start_task_tracking(
            agent_id, task_type, context, claimed_confidence
        )

    def complete_performance_tracking(self, record_id: str, outcome: PerformanceOutcome,
                                    accuracy: float = 0.0, quality: float = 0.0,
                                    additional_metrics: Dict[str, float] = None) -> bool:
        """Complete performance tracking"""
        return self.performance_collector.complete_task_tracking(
            record_id, outcome, accuracy, quality, additional_metrics
        )

    def get_expertise_summary(self) -> Dict[str, Any]:
        """Get summary of all expertise profiles"""

        summary = {
            "total_agents": len(self.expertise_profiles),
            "total_performance_records": len(self.performance_collector.completed_records),
            "task_type_coverage": {},
            "top_performers_by_task": {},
            "expertise_distribution": {}
        }

        # Task type coverage
        for task_type in TaskType:
            agents_with_expertise = len([
                agent for agent, profile in self.expertise_profiles.items()
                if profile.task_expertise.get(task_type, 0.0) > 0.6
            ])
            summary["task_type_coverage"][task_type.value] = agents_with_expertise

            # Top performers for this task
            top_experts = self.get_top_experts(task_type, limit=3)
            summary["top_performers_by_task"][task_type.value] = [
                {"agent": agent, "expertise_weight": weight}
                for agent, weight in top_experts
            ]

        # Expertise distribution
        all_expertises = []
        for profile in self.expertise_profiles.values():
            for task_type, expertise in profile.task_expertise.items():
                all_expertises.append(expertise)

        if all_expertises:
            summary["expertise_distribution"] = {
                "mean": statistics.mean(all_expertises),
                "std": statistics.stdev(all_expertises) if len(all_expertises) > 1 else 0.0,
                "min": min(all_expertises),
                "max": max(all_expertises)
            }

        return summary

# Global instance
_adaptive_expertise_engine = None

def get_adaptive_expertise_engine() -> AdaptiveExpertiseEngine:
    """Get singleton adaptive expertise engine"""
    global _adaptive_expertise_engine
    if _adaptive_expertise_engine is None:
        _adaptive_expertise_engine = AdaptiveExpertiseEngine()
    return _adaptive_expertise_engine

# Convenience functions
def get_expert_weight(agent_id: str, task_type: TaskType, context: Dict[str, Any] = None) -> float:
    """Get expertise weight for an agent"""
    engine = get_adaptive_expertise_engine()
    return engine.get_agent_expertise_weight(agent_id, task_type, context)

def track_agent_performance(agent_id: str, task_type: TaskType, context: Dict[str, Any] = None) -> str:
    """Start tracking agent performance"""
    engine = get_adaptive_expertise_engine()
    return engine.start_performance_tracking(agent_id, task_type, context)

def complete_agent_performance(record_id: str, success: bool, accuracy: float = 0.0) -> bool:
    """Complete agent performance tracking"""
    engine = get_adaptive_expertise_engine()
    outcome = PerformanceOutcome.SUCCESS if success else PerformanceOutcome.FAILURE
    return engine.complete_performance_tracking(record_id, outcome, accuracy)

if __name__ == "__main__":
    # Test the adaptive expertise weighting system
    async def test_adaptive_expertise():
        engine = AdaptiveExpertiseEngine()

        # Simulate some agent performance
        agents = ["template_expert", "parsing_specialist", "general_agent"]

        for agent_id in agents:
            # Simulate multiple tasks
            for i in range(10):
                record_id = engine.start_performance_tracking(
                    agent_id,
                    TaskType.TEMPLATE_ANALYSIS if "template" in agent_id else TaskType.PARSING_ERROR,
                    {"task_number": i},
                    claimed_confidence=0.7 if "expert" in agent_id else 0.5
                )

                # Simulate task completion
                success_rate = 0.9 if "expert" in agent_id else 0.6 if "specialist" in agent_id else 0.4
                outcome = PerformanceOutcome.SUCCESS if i < success_rate * 10 else PerformanceOutcome.FAILURE
                accuracy = 0.8 if outcome == PerformanceOutcome.SUCCESS else 0.3

                engine.complete_performance_tracking(record_id, outcome, accuracy, accuracy)

        # Get top experts
        template_experts = engine.get_top_experts(TaskType.TEMPLATE_ANALYSIS)
        parsing_experts = engine.get_top_experts(TaskType.PARSING_ERROR)

        print(f"Top template experts: {template_experts}")
        print(f"Top parsing experts: {parsing_experts}")

        # Get expertise summary
        summary = engine.get_expertise_summary()
        print(f"Expertise summary: {summary}")

    asyncio.run(test_adaptive_expertise())