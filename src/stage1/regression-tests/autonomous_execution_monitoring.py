#!/usr/bin/env python3

import asyncio
import logging
import time
import json
import uuid
import statistics
import threading
from typing import Dict, List, Any, Optional, Callable, Union, Set, Tuple
from dataclasses import dataclass, field
from enum import Enum, auto
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
import heapq
import inspect
import traceback
from pathlib import Path
import pickle

# Integration availability checks
try:
    from adaptive_resource_allocation import AdaptiveResourceAllocation
    RESOURCE_ALLOCATION_AVAILABLE = True
except ImportError:
    RESOURCE_ALLOCATION_AVAILABLE = False

try:
    from universal_execution_pipeline import UniversalExecutionPipeline
    PIPELINE_AVAILABLE = True
except ImportError:
    PIPELINE_AVAILABLE = False

try:
    from dynamic_fallback_strategies import DynamicFallbackStrategies
    FALLBACK_AVAILABLE = True
except ImportError:
    FALLBACK_AVAILABLE = False

try:
    from emergent_agent_consensus import EmergentAgentConsensusSystem
    CONSENSUS_AVAILABLE = True
except ImportError:
    CONSENSUS_AVAILABLE = False

logger = logging.getLogger(__name__)

class MetricType(Enum):
    """Types of metrics that can be discovered."""
    PERFORMANCE = auto()
    RESOURCE_USAGE = auto()
    ERROR_RATE = auto()
    THROUGHPUT = auto()
    LATENCY = auto()
    QUALITY = auto()
    BEHAVIORAL = auto()
    PATTERN = auto()
    CORRELATION = auto()
    ANOMALY = auto()

class MetricImportance(Enum):
    """Importance levels for discovered metrics."""
    CRITICAL = auto()
    HIGH = auto()
    MEDIUM = auto()
    LOW = auto()
    EXPERIMENTAL = auto()

class MonitoringScope(Enum):
    """Scope of monitoring."""
    AGENT_LEVEL = auto()
    PIPELINE_LEVEL = auto()
    SYSTEM_LEVEL = auto()
    CROSS_AGENT = auto()
    TEMPORAL = auto()

@dataclass
class ExecutionEvent:
    """Represents an execution event."""
    event_id: str
    agent_id: str
    event_type: str
    timestamp: float
    data: Dict[str, Any]
    execution_context: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class DiscoveredMetric:
    """A metric discovered through observation."""
    metric_id: str
    name: str
    metric_type: MetricType
    importance: MetricImportance
    description: str
    calculation_function: Callable[[List[ExecutionEvent]], float]
    scope: MonitoringScope
    discovery_timestamp: float
    usage_count: int = 0
    correlation_score: float = 0.0
    stability_score: float = 1.0
    predictive_power: float = 0.0

@dataclass
class MetricCalculation:
    """Result of a metric calculation."""
    metric_id: str
    value: float
    timestamp: float
    confidence: float
    contributing_events: List[str]
    anomaly_score: float = 0.0

@dataclass
class MonitoringInsight:
    """An insight discovered through monitoring."""
    insight_id: str
    title: str
    description: str
    insight_type: str
    confidence: float
    supporting_evidence: List[str]
    recommendation: Optional[str] = None
    timestamp: float = field(default_factory=time.time)

class EventCollector:
    """Collects execution events from various sources."""

    def __init__(self):
        self.event_buffer = deque(maxlen=10000)
        self.event_streams = {}
        self.collection_active = False
        self.collection_filters = []
        self.event_processors = []

    def start_collection(self):
        """Start collecting events."""
        self.collection_active = True
        logger.info("Event collection started")

    def stop_collection(self):
        """Stop collecting events."""
        self.collection_active = False
        logger.info("Event collection stopped")

    def add_event(self, event: ExecutionEvent):
        """Add an execution event."""
        if not self.collection_active:
            return

        # Apply filters
        for filter_func in self.collection_filters:
            if not filter_func(event):
                return

        # Store event
        self.event_buffer.append(event)

        # Process event
        for processor in self.event_processors:
            try:
                processor(event)
            except Exception as e:
                logger.error(f"Event processor failed: {e}")

    def add_filter(self, filter_func: Callable[[ExecutionEvent], bool]):
        """Add an event filter."""
        self.collection_filters.append(filter_func)

    def add_processor(self, processor_func: Callable[[ExecutionEvent], None]):
        """Add an event processor."""
        self.event_processors.append(processor_func)

    def get_events(self, agent_id: Optional[str] = None,
                   event_type: Optional[str] = None,
                   time_window: Optional[Tuple[float, float]] = None) -> List[ExecutionEvent]:
        """Get events matching criteria."""
        events = list(self.event_buffer)

        if agent_id:
            events = [e for e in events if e.agent_id == agent_id]

        if event_type:
            events = [e for e in events if e.event_type == event_type]

        if time_window:
            start_time, end_time = time_window
            events = [e for e in events if start_time <= e.timestamp <= end_time]

        return events

    def get_recent_events(self, count: int = 100) -> List[ExecutionEvent]:
        """Get most recent events."""
        return list(self.event_buffer)[-count:]

class MetricDiscoveryEngine:
    """Discovers metrics automatically from execution events."""

    def __init__(self, event_collector: EventCollector):
        self.event_collector = event_collector
        self.discovered_metrics = {}
        self.metric_templates = self._initialize_metric_templates()
        self.discovery_rules = self._initialize_discovery_rules()
        self.correlation_cache = {}

    def _initialize_metric_templates(self) -> Dict[str, Callable]:
        """Initialize metric calculation templates."""
        return {
            'execution_time': self._calculate_execution_time,
            'error_rate': self._calculate_error_rate,
            'throughput': self._calculate_throughput,
            'resource_efficiency': self._calculate_resource_efficiency,
            'success_rate': self._calculate_success_rate,
            'response_variability': self._calculate_response_variability,
            'agent_utilization': self._calculate_agent_utilization,
            'pattern_consistency': self._calculate_pattern_consistency,
            'correlation_strength': self._calculate_correlation_strength,
            'anomaly_frequency': self._calculate_anomaly_frequency
        }

    def _initialize_discovery_rules(self) -> List[Callable]:
        """Initialize discovery rules for new metrics."""
        return [
            self._discover_timing_metrics,
            self._discover_error_metrics,
            self._discover_throughput_metrics,
            self._discover_resource_metrics,
            self._discover_pattern_metrics,
            self._discover_correlation_metrics,
            self._discover_behavioral_metrics
        ]

    async def discover_metrics(self, agent_id: Optional[str] = None) -> List[DiscoveredMetric]:
        """Discover relevant metrics from recent execution events."""
        events = self.event_collector.get_recent_events(1000)
        if agent_id:
            events = [e for e in events if e.agent_id == agent_id]

        discovered = []

        # Apply discovery rules
        for rule in self.discovery_rules:
            try:
                metrics = await rule(events)
                discovered.extend(metrics)
            except Exception as e:
                logger.error(f"Metric discovery rule failed: {e}")

        # Score and filter metrics
        scored_metrics = []
        for metric in discovered:
            if metric.metric_id not in self.discovered_metrics:
                # Calculate importance score
                importance_score = await self._calculate_metric_importance(metric, events)
                metric.importance = self._score_to_importance(importance_score)
                metric.correlation_score = await self._calculate_correlation_score(metric, events)

                scored_metrics.append(metric)
                self.discovered_metrics[metric.metric_id] = metric

        return scored_metrics

    async def _discover_timing_metrics(self, events: List[ExecutionEvent]) -> List[DiscoveredMetric]:
        """Discover timing-related metrics."""
        metrics = []

        # Look for events with timing data
        timing_events = [
            e for e in events
            if any(k in e.data for k in ['duration', 'start_time', 'end_time', 'latency'])
        ]

        if len(timing_events) >= 10:  # Need enough data
            # Execution time metric
            execution_time_metric = DiscoveredMetric(
                metric_id='discovered_execution_time',
                name='Execution Time',
                metric_type=MetricType.PERFORMANCE,
                importance=MetricImportance.HIGH,
                description='Average execution time for operations',
                calculation_function=self._calculate_execution_time,
                scope=MonitoringScope.AGENT_LEVEL,
                discovery_timestamp=time.time()
            )
            metrics.append(execution_time_metric)

            # Latency variability metric
            if len([e for e in timing_events if 'latency' in e.data]) >= 5:
                latency_var_metric = DiscoveredMetric(
                    metric_id='discovered_latency_variability',
                    name='Latency Variability',
                    metric_type=MetricType.PERFORMANCE,
                    importance=MetricImportance.MEDIUM,
                    description='Variability in response latency',
                    calculation_function=self._calculate_response_variability,
                    scope=MonitoringScope.AGENT_LEVEL,
                    discovery_timestamp=time.time()
                )
                metrics.append(latency_var_metric)

        return metrics

    async def _discover_error_metrics(self, events: List[ExecutionEvent]) -> List[DiscoveredMetric]:
        """Discover error-related metrics."""
        metrics = []

        # Look for error events
        error_events = [
            e for e in events
            if any(k in e.data for k in ['error', 'exception', 'failure', 'success'])
        ]

        if error_events:
            error_rate_metric = DiscoveredMetric(
                metric_id='discovered_error_rate',
                name='Error Rate',
                metric_type=MetricType.ERROR_RATE,
                importance=MetricImportance.CRITICAL,
                description='Rate of errors in agent execution',
                calculation_function=self._calculate_error_rate,
                scope=MonitoringScope.AGENT_LEVEL,
                discovery_timestamp=time.time()
            )
            metrics.append(error_rate_metric)

        return metrics

    async def _discover_throughput_metrics(self, events: List[ExecutionEvent]) -> List[DiscoveredMetric]:
        """Discover throughput-related metrics."""
        metrics = []

        # Look for events that indicate processing units
        processing_events = [
            e for e in events
            if any(k in e.data for k in ['processed_items', 'completed_tasks', 'requests_handled'])
        ]

        if len(processing_events) >= 5:
            throughput_metric = DiscoveredMetric(
                metric_id='discovered_throughput',
                name='Processing Throughput',
                metric_type=MetricType.THROUGHPUT,
                importance=MetricImportance.HIGH,
                description='Rate of items processed per unit time',
                calculation_function=self._calculate_throughput,
                scope=MonitoringScope.AGENT_LEVEL,
                discovery_timestamp=time.time()
            )
            metrics.append(throughput_metric)

        return metrics

    async def _discover_resource_metrics(self, events: List[ExecutionEvent]) -> List[DiscoveredMetric]:
        """Discover resource usage metrics."""
        metrics = []

        # Look for resource usage data
        resource_events = [
            e for e in events
            if any(k in e.data for k in ['cpu_usage', 'memory_usage', 'resource_utilization'])
        ]

        if len(resource_events) >= 10:
            resource_efficiency_metric = DiscoveredMetric(
                metric_id='discovered_resource_efficiency',
                name='Resource Efficiency',
                metric_type=MetricType.RESOURCE_USAGE,
                importance=MetricImportance.HIGH,
                description='Efficiency of resource utilization',
                calculation_function=self._calculate_resource_efficiency,
                scope=MonitoringScope.AGENT_LEVEL,
                discovery_timestamp=time.time()
            )
            metrics.append(resource_efficiency_metric)

        return metrics

    async def _discover_pattern_metrics(self, events: List[ExecutionEvent]) -> List[DiscoveredMetric]:
        """Discover pattern-based metrics."""
        metrics = []

        if len(events) >= 20:  # Need enough data for pattern analysis
            pattern_consistency_metric = DiscoveredMetric(
                metric_id='discovered_pattern_consistency',
                name='Pattern Consistency',
                metric_type=MetricType.PATTERN,
                importance=MetricImportance.MEDIUM,
                description='Consistency of execution patterns',
                calculation_function=self._calculate_pattern_consistency,
                scope=MonitoringScope.AGENT_LEVEL,
                discovery_timestamp=time.time()
            )
            metrics.append(pattern_consistency_metric)

        return metrics

    async def _discover_correlation_metrics(self, events: List[ExecutionEvent]) -> List[DiscoveredMetric]:
        """Discover correlation-based metrics."""
        metrics = []

        if len(events) >= 50:  # Need substantial data for correlations
            correlation_metric = DiscoveredMetric(
                metric_id='discovered_correlation_strength',
                name='Cross-Agent Correlation',
                metric_type=MetricType.CORRELATION,
                importance=MetricImportance.MEDIUM,
                description='Strength of correlations between agent behaviors',
                calculation_function=self._calculate_correlation_strength,
                scope=MonitoringScope.CROSS_AGENT,
                discovery_timestamp=time.time()
            )
            metrics.append(correlation_metric)

        return metrics

    async def _discover_behavioral_metrics(self, events: List[ExecutionEvent]) -> List[DiscoveredMetric]:
        """Discover behavioral pattern metrics."""
        metrics = []

        # Look for recurring behavioral patterns
        agent_events = defaultdict(list)
        for event in events:
            agent_events[event.agent_id].append(event)

        for agent_id, agent_event_list in agent_events.items():
            if len(agent_event_list) >= 15:  # Enough data for behavioral analysis
                behavioral_metric = DiscoveredMetric(
                    metric_id=f'discovered_behavioral_pattern_{agent_id}',
                    name=f'Behavioral Pattern - {agent_id}',
                    metric_type=MetricType.BEHAVIORAL,
                    importance=MetricImportance.MEDIUM,
                    description=f'Behavioral pattern consistency for {agent_id}',
                    calculation_function=lambda events: self._calculate_behavioral_pattern(events, agent_id),
                    scope=MonitoringScope.AGENT_LEVEL,
                    discovery_timestamp=time.time()
                )
                metrics.append(behavioral_metric)

        return metrics

    async def _calculate_metric_importance(self, metric: DiscoveredMetric,
                                         events: List[ExecutionEvent]) -> float:
        """Calculate importance score for a metric."""
        score = 0.0

        # Base score by metric type
        type_scores = {
            MetricType.ERROR_RATE: 0.9,
            MetricType.PERFORMANCE: 0.8,
            MetricType.THROUGHPUT: 0.7,
            MetricType.RESOURCE_USAGE: 0.7,
            MetricType.QUALITY: 0.6,
            MetricType.BEHAVIORAL: 0.5,
            MetricType.PATTERN: 0.4,
            MetricType.CORRELATION: 0.3,
            MetricType.ANOMALY: 0.5
        }
        score += type_scores.get(metric.metric_type, 0.5)

        # Data availability score
        relevant_events = [e for e in events if self._metric_applies_to_event(metric, e)]
        data_availability = min(1.0, len(relevant_events) / 50)  # 50 events for full score
        score += data_availability * 0.3

        # Variability score (metrics with more variation are often more important)
        try:
            values = [metric.calculation_function([e]) for e in relevant_events[:10]]
            if len(values) > 1:
                variability = statistics.stdev(values) / (statistics.mean(values) + 0.001)
                score += min(0.2, variability)
        except:
            pass

        return min(1.0, score)

    async def _calculate_correlation_score(self, metric: DiscoveredMetric,
                                         events: List[ExecutionEvent]) -> float:
        """Calculate correlation score with other metrics."""
        # Simplified correlation calculation
        return 0.5  # Default moderate correlation

    def _metric_applies_to_event(self, metric: DiscoveredMetric, event: ExecutionEvent) -> bool:
        """Check if a metric applies to an event."""
        # Simple heuristic based on event data keys
        metric_keywords = {
            MetricType.PERFORMANCE: ['duration', 'time', 'latency'],
            MetricType.ERROR_RATE: ['error', 'exception', 'failure'],
            MetricType.THROUGHPUT: ['processed', 'completed', 'handled'],
            MetricType.RESOURCE_USAGE: ['cpu', 'memory', 'resource']
        }

        keywords = metric_keywords.get(metric.metric_type, [])
        return any(keyword in str(event.data).lower() for keyword in keywords)

    def _score_to_importance(self, score: float) -> MetricImportance:
        """Convert numeric score to importance level."""
        if score >= 0.8:
            return MetricImportance.CRITICAL
        elif score >= 0.6:
            return MetricImportance.HIGH
        elif score >= 0.4:
            return MetricImportance.MEDIUM
        elif score >= 0.2:
            return MetricImportance.LOW
        else:
            return MetricImportance.EXPERIMENTAL

    # Metric calculation functions
    def _calculate_execution_time(self, events: List[ExecutionEvent]) -> float:
        """Calculate average execution time."""
        times = []
        for event in events:
            if 'duration' in event.data:
                times.append(float(event.data['duration']))
            elif 'start_time' in event.data and 'end_time' in event.data:
                times.append(float(event.data['end_time']) - float(event.data['start_time']))

        return statistics.mean(times) if times else 0.0

    def _calculate_error_rate(self, events: List[ExecutionEvent]) -> float:
        """Calculate error rate."""
        error_events = sum(1 for e in events if 'error' in e.data or 'exception' in e.data)
        return error_events / len(events) if events else 0.0

    def _calculate_throughput(self, events: List[ExecutionEvent]) -> float:
        """Calculate processing throughput."""
        if not events:
            return 0.0

        total_processed = 0
        time_span = 0

        for event in events:
            total_processed += event.data.get('processed_items', 1)

        if len(events) > 1:
            time_span = events[-1].timestamp - events[0].timestamp
            return total_processed / max(time_span, 1.0) if time_span > 0 else 0.0

        return total_processed

    def _calculate_resource_efficiency(self, events: List[ExecutionEvent]) -> float:
        """Calculate resource efficiency."""
        efficiency_values = []
        for event in events:
            if 'resource_utilization' in event.data:
                efficiency_values.append(float(event.data['resource_utilization']))

        return statistics.mean(efficiency_values) if efficiency_values else 1.0

    def _calculate_success_rate(self, events: List[ExecutionEvent]) -> float:
        """Calculate success rate."""
        success_events = sum(1 for e in events if e.data.get('success', False))
        return success_events / len(events) if events else 0.0

    def _calculate_response_variability(self, events: List[ExecutionEvent]) -> float:
        """Calculate response time variability."""
        response_times = []
        for event in events:
            if 'latency' in event.data:
                response_times.append(float(event.data['latency']))

        if len(response_times) < 2:
            return 0.0

        return statistics.stdev(response_times) / statistics.mean(response_times)

    def _calculate_agent_utilization(self, events: List[ExecutionEvent]) -> float:
        """Calculate agent utilization rate."""
        if not events:
            return 0.0

        active_time = 0
        for event in events:
            active_time += event.data.get('duration', 1.0)

        total_time = events[-1].timestamp - events[0].timestamp if len(events) > 1 else 1.0
        return min(1.0, active_time / total_time)

    def _calculate_pattern_consistency(self, events: List[ExecutionEvent]) -> float:
        """Calculate consistency of execution patterns."""
        if len(events) < 5:
            return 1.0

        # Simple pattern consistency based on event type sequences
        event_types = [e.event_type for e in events]
        unique_patterns = set()

        for i in range(len(event_types) - 2):
            pattern = tuple(event_types[i:i+3])
            unique_patterns.add(pattern)

        # More unique patterns = less consistency
        max_possible_patterns = min(len(events) - 2, 10)
        consistency = 1.0 - (len(unique_patterns) / max_possible_patterns)
        return max(0.0, consistency)

    def _calculate_correlation_strength(self, events: List[ExecutionEvent]) -> float:
        """Calculate correlation strength between different data points."""
        # Simplified correlation calculation
        return 0.5  # Default moderate correlation

    def _calculate_anomaly_frequency(self, events: List[ExecutionEvent]) -> float:
        """Calculate frequency of anomalous events."""
        anomaly_count = sum(1 for e in events if e.data.get('anomaly', False))
        return anomaly_count / len(events) if events else 0.0

    def _calculate_behavioral_pattern(self, events: List[ExecutionEvent], agent_id: str) -> float:
        """Calculate behavioral pattern score for specific agent."""
        agent_events = [e for e in events if e.agent_id == agent_id]
        if len(agent_events) < 3:
            return 1.0

        # Analyze timing patterns
        intervals = []
        for i in range(1, len(agent_events)):
            interval = agent_events[i].timestamp - agent_events[i-1].timestamp
            intervals.append(interval)

        if intervals:
            mean_interval = statistics.mean(intervals)
            if len(intervals) > 1:
                interval_variability = statistics.stdev(intervals) / mean_interval
                return max(0.0, 1.0 - interval_variability)

        return 0.5

class AdaptiveMonitoringEngine:
    """Adapts monitoring based on discovered patterns and importance."""

    def __init__(self, event_collector: EventCollector, discovery_engine: MetricDiscoveryEngine):
        self.event_collector = event_collector
        self.discovery_engine = discovery_engine
        self.active_metrics = {}
        self.metric_calculations = defaultdict(deque)
        self.monitoring_insights = []
        self.adaptation_rules = self._initialize_adaptation_rules()

    def _initialize_adaptation_rules(self) -> List[Callable]:
        """Initialize rules for monitoring adaptation."""
        return [
            self._adapt_metric_frequency,
            self._adapt_metric_importance,
            self._adapt_monitoring_scope,
            self._detect_metric_degradation,
            self._discover_new_correlations
        ]

    async def start_adaptive_monitoring(self):
        """Start adaptive monitoring process."""
        asyncio.create_task(self._monitoring_loop())
        logger.info("Adaptive monitoring started")

    async def _monitoring_loop(self):
        """Main monitoring loop."""
        while True:
            try:
                await self._update_metrics()
                await self._apply_adaptations()
                await self._generate_insights()
                await asyncio.sleep(5.0)  # Monitor every 5 seconds
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Monitoring loop error: {e}")
                await asyncio.sleep(5.0)

    async def _update_metrics(self):
        """Update all active metrics."""
        current_time = time.time()
        recent_events = self.event_collector.get_recent_events(500)

        for metric_id, metric in self.active_metrics.items():
            try:
                # Calculate metric value
                relevant_events = [e for e in recent_events
                                 if self.discovery_engine._metric_applies_to_event(metric, e)]

                if relevant_events:
                    value = metric.calculation_function(relevant_events)
                    calculation = MetricCalculation(
                        metric_id=metric_id,
                        value=value,
                        timestamp=current_time,
                        confidence=min(1.0, len(relevant_events) / 20),
                        contributing_events=[e.event_id for e in relevant_events[-10:]]
                    )

                    # Store calculation
                    self.metric_calculations[metric_id].append(calculation)
                    if len(self.metric_calculations[metric_id]) > 100:
                        self.metric_calculations[metric_id].popleft()

                    # Update metric usage
                    metric.usage_count += 1

            except Exception as e:
                logger.error(f"Failed to update metric {metric_id}: {e}")

    async def _apply_adaptations(self):
        """Apply adaptation rules."""
        for rule in self.adaptation_rules:
            try:
                await rule()
            except Exception as e:
                logger.error(f"Adaptation rule failed: {e}")

    async def _adapt_metric_frequency(self):
        """Adapt how frequently metrics are calculated."""
        for metric_id, calculations in self.metric_calculations.items():
            if len(calculations) < 10:
                continue

            # Calculate metric stability
            recent_values = [c.value for c in list(calculations)[-10:]]
            if len(recent_values) > 1:
                variability = statistics.stdev(recent_values) / (statistics.mean(recent_values) + 0.001)

                metric = self.active_metrics[metric_id]
                if variability < 0.1:  # Very stable
                    metric.stability_score = min(1.0, metric.stability_score + 0.1)
                else:  # Variable
                    metric.stability_score = max(0.1, metric.stability_score - 0.1)

    async def _adapt_metric_importance(self):
        """Adapt metric importance based on usage and correlation."""
        for metric_id, metric in self.active_metrics.items():
            calculations = list(self.metric_calculations[metric_id])
            if len(calculations) < 5:
                continue

            # Increase importance if frequently used and correlated
            if metric.usage_count > 50 and metric.correlation_score > 0.7:
                if metric.importance == MetricImportance.MEDIUM:
                    metric.importance = MetricImportance.HIGH
                elif metric.importance == MetricImportance.LOW:
                    metric.importance = MetricImportance.MEDIUM

    async def _adapt_monitoring_scope(self):
        """Adapt the scope of monitoring based on patterns."""
        # Check if any agent-level metrics should become system-level
        agent_metrics = {k: v for k, v in self.active_metrics.items()
                        if v.scope == MonitoringScope.AGENT_LEVEL}

        for metric_id, metric in agent_metrics.items():
            if metric.usage_count > 100 and metric.correlation_score > 0.8:
                metric.scope = MonitoringScope.SYSTEM_LEVEL
                logger.info(f"Expanded metric {metric_id} to system level")

    async def _detect_metric_degradation(self):
        """Detect when metrics become less useful."""
        degraded_metrics = []

        for metric_id, metric in self.active_metrics.items():
            calculations = list(self.metric_calculations[metric_id])
            if len(calculations) < 20:
                continue

            # Check if metric has become constant (less useful)
            recent_values = [c.value for c in calculations[-10:]]
            if len(set(recent_values)) == 1:  # All same values
                degraded_metrics.append(metric_id)

        # Remove degraded metrics
        for metric_id in degraded_metrics:
            del self.active_metrics[metric_id]
            logger.info(f"Removed degraded metric: {metric_id}")

    async def _discover_new_correlations(self):
        """Discover new correlations between metrics."""
        # Simplified correlation discovery
        if len(self.active_metrics) < 2:
            return

        metric_pairs = []
        metrics_list = list(self.active_metrics.items())

        for i in range(len(metrics_list)):
            for j in range(i + 1, len(metrics_list)):
                metric_pairs.append((metrics_list[i], metrics_list[j]))

        # Analyze correlations (simplified)
        for (id1, metric1), (id2, metric2) in metric_pairs[:5]:  # Limit analysis
            calculations1 = list(self.metric_calculations[id1])[-10:]
            calculations2 = list(self.metric_calculations[id2])[-10:]

            if len(calculations1) >= 3 and len(calculations2) >= 3:
                # Simple correlation check based on trend direction
                values1 = [c.value for c in calculations1]
                values2 = [c.value for c in calculations2]

                if len(values1) > 1 and len(values2) > 1:
                    trend1 = values1[-1] - values1[0]
                    trend2 = values2[-1] - values2[0]

                    # If trends are in same direction, increase correlation
                    if (trend1 > 0 and trend2 > 0) or (trend1 < 0 and trend2 < 0):
                        metric1.correlation_score = min(1.0, metric1.correlation_score + 0.1)
                        metric2.correlation_score = min(1.0, metric2.correlation_score + 0.1)

    async def _generate_insights(self):
        """Generate insights from monitoring data."""
        insights = []

        # Performance insights
        performance_metrics = [m for m in self.active_metrics.values()
                             if m.metric_type == MetricType.PERFORMANCE]

        for metric in performance_metrics:
            calculations = list(self.metric_calculations[metric.metric_id])[-10:]
            if len(calculations) >= 5:
                values = [c.value for c in calculations]
                recent_avg = statistics.mean(values[-3:])
                overall_avg = statistics.mean(values)

                if recent_avg > overall_avg * 1.2:  # 20% increase
                    insight = MonitoringInsight(
                        insight_id=str(uuid.uuid4()),
                        title=f"Performance Degradation in {metric.name}",
                        description=f"{metric.name} has increased by {((recent_avg/overall_avg - 1) * 100):.1f}%",
                        insight_type="performance_alert",
                        confidence=0.8,
                        supporting_evidence=[c.metric_id for c in calculations[-3:]],
                        recommendation="Consider investigating recent changes or resource constraints"
                    )
                    insights.append(insight)

        # Error rate insights
        error_metrics = [m for m in self.active_metrics.values()
                        if m.metric_type == MetricType.ERROR_RATE]

        for metric in error_metrics:
            calculations = list(self.metric_calculations[metric.metric_id])[-10:]
            if len(calculations) >= 3:
                recent_values = [c.value for c in calculations[-3:]]
                if any(v > 0.1 for v in recent_values):  # Error rate > 10%
                    insight = MonitoringInsight(
                        insight_id=str(uuid.uuid4()),
                        title=f"Elevated Error Rate in {metric.name}",
                        description=f"Error rate has reached {max(recent_values)*100:.1f}%",
                        insight_type="error_alert",
                        confidence=0.9,
                        supporting_evidence=[c.metric_id for c in calculations[-3:]],
                        recommendation="Investigate recent failures and consider implementing fallback strategies"
                    )
                    insights.append(insight)

        # Store insights
        self.monitoring_insights.extend(insights)
        self.monitoring_insights = self.monitoring_insights[-100:]  # Keep last 100

        if insights:
            logger.info(f"Generated {len(insights)} new insights")

    def add_metric(self, metric: DiscoveredMetric):
        """Add a discovered metric to active monitoring."""
        self.active_metrics[metric.metric_id] = metric
        logger.info(f"Added metric to active monitoring: {metric.name}")

    def get_current_insights(self) -> List[MonitoringInsight]:
        """Get current monitoring insights."""
        return self.monitoring_insights.copy()

    def get_metric_values(self, metric_id: str, count: int = 10) -> List[MetricCalculation]:
        """Get recent values for a metric."""
        calculations = list(self.metric_calculations.get(metric_id, []))
        return calculations[-count:] if calculations else []

class AutonomousExecutionMonitoring:
    """Main system for autonomous execution monitoring."""

    def __init__(self):
        self.event_collector = EventCollector()
        self.discovery_engine = MetricDiscoveryEngine(self.event_collector)
        self.adaptive_engine = AdaptiveMonitoringEngine(self.event_collector, self.discovery_engine)

        self.monitoring_active = False
        self.discovery_task = None
        self.integration_monitoring = {}

        # Integration components
        self.resource_allocation = None
        self.pipeline = None
        self.fallback_system = None
        self.consensus_system = None

        self._initialize_integrations()

    def _initialize_integrations(self):
        """Initialize integrations with other systems."""
        if RESOURCE_ALLOCATION_AVAILABLE:
            try:
                self.resource_allocation = AdaptiveResourceAllocation()
                logger.info("Resource allocation integration initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize resource allocation: {e}")

        if PIPELINE_AVAILABLE:
            try:
                self.pipeline = UniversalExecutionPipeline()
                logger.info("Pipeline integration initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize pipeline: {e}")

        if FALLBACK_AVAILABLE:
            try:
                self.fallback_system = DynamicFallbackStrategies()
                logger.info("Fallback system integration initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize fallback system: {e}")

        if CONSENSUS_AVAILABLE:
            try:
                self.consensus_system = EmergentAgentConsensusSystem()
                logger.info("Consensus system integration initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize consensus system: {e}")

    async def start_monitoring(self):
        """Start the autonomous monitoring system."""
        if self.monitoring_active:
            return

        self.monitoring_active = True

        # Start components
        self.event_collector.start_collection()
        await self.adaptive_engine.start_adaptive_monitoring()

        # Start discovery task
        self.discovery_task = asyncio.create_task(self._discovery_loop())

        # Set up integration monitoring
        await self._setup_integration_monitoring()

        logger.info("Autonomous execution monitoring started")

    async def stop_monitoring(self):
        """Stop the autonomous monitoring system."""
        if not self.monitoring_active:
            return

        self.monitoring_active = False

        # Stop components
        self.event_collector.stop_collection()

        if self.discovery_task:
            self.discovery_task.cancel()
            try:
                await self.discovery_task
            except asyncio.CancelledError:
                pass

        logger.info("Autonomous execution monitoring stopped")

    async def _discovery_loop(self):
        """Continuous metric discovery loop."""
        while self.monitoring_active:
            try:
                # Discover new metrics
                discovered_metrics = await self.discovery_engine.discover_metrics()

                # Add important metrics to active monitoring
                for metric in discovered_metrics:
                    if metric.importance in [MetricImportance.CRITICAL, MetricImportance.HIGH]:
                        self.adaptive_engine.add_metric(metric)

                await asyncio.sleep(30.0)  # Discover every 30 seconds

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Discovery loop error: {e}")
                await asyncio.sleep(30.0)

    async def _setup_integration_monitoring(self):
        """Set up monitoring for integrated systems."""
        # Add event processors for integrated systems
        self.event_collector.add_processor(self._process_integration_event)

        # Generate synthetic events for testing
        if not any([self.resource_allocation, self.pipeline, self.fallback_system]):
            asyncio.create_task(self._generate_synthetic_events())

    def _process_integration_event(self, event: ExecutionEvent):
        """Process events from integrated systems."""
        # Update integration monitoring metrics
        system_type = event.metadata.get('system_type', 'unknown')
        if system_type not in self.integration_monitoring:
            self.integration_monitoring[system_type] = {
                'event_count': 0,
                'last_event_time': 0,
                'error_count': 0
            }

        self.integration_monitoring[system_type]['event_count'] += 1
        self.integration_monitoring[system_type]['last_event_time'] = event.timestamp

        if 'error' in event.data:
            self.integration_monitoring[system_type]['error_count'] += 1

    async def _generate_synthetic_events(self):
        """Generate synthetic events for demonstration."""
        agents = ['agent_1', 'agent_2', 'agent_3', 'agent_4']
        event_types = ['execution', 'error', 'completion', 'resource_usage']

        while self.monitoring_active:
            try:
                # Generate random events
                for agent_id in agents:
                    event_type = event_types[hash(agent_id + str(time.time())) % len(event_types)]

                    event_data = {}
                    if event_type == 'execution':
                        event_data = {
                            'duration': 1.0 + (hash(agent_id) % 100) / 50.0,
                            'start_time': time.time() - 2.0,
                            'end_time': time.time(),
                            'success': True
                        }
                    elif event_type == 'error':
                        event_data = {
                            'error': 'Sample error message',
                            'error_type': 'RuntimeError',
                            'success': False
                        }
                    elif event_type == 'completion':
                        event_data = {
                            'processed_items': 10 + (hash(agent_id) % 50),
                            'success': True
                        }
                    elif event_type == 'resource_usage':
                        event_data = {
                            'cpu_usage': 0.5 + (hash(agent_id) % 40) / 100.0,
                            'memory_usage': 100 + (hash(agent_id) % 200),
                            'resource_utilization': 0.6 + (hash(agent_id) % 30) / 100.0
                        }

                    event = ExecutionEvent(
                        event_id=str(uuid.uuid4()),
                        agent_id=agent_id,
                        event_type=event_type,
                        timestamp=time.time(),
                        data=event_data,
                        metadata={'system_type': 'autonomous_monitoring_demo'}
                    )

                    self.event_collector.add_event(event)

                await asyncio.sleep(2.0)  # Generate events every 2 seconds

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Synthetic event generation error: {e}")
                await asyncio.sleep(2.0)

    def record_agent_event(self, agent_id: str, event_type: str,
                          data: Dict[str, Any], context: Optional[Dict[str, Any]] = None):
        """Record an event from an agent."""
        event = ExecutionEvent(
            event_id=str(uuid.uuid4()),
            agent_id=agent_id,
            event_type=event_type,
            timestamp=time.time(),
            data=data,
            execution_context=context or {},
            metadata={'source': 'agent_direct'}
        )

        self.event_collector.add_event(event)

    def get_monitoring_status(self) -> Dict[str, Any]:
        """Get comprehensive monitoring status."""
        status = {
            'monitoring_active': self.monitoring_active,
            'total_events_collected': len(self.event_collector.event_buffer),
            'active_metrics_count': len(self.adaptive_engine.active_metrics),
            'discovered_metrics_count': len(self.discovery_engine.discovered_metrics),
            'current_insights_count': len(self.adaptive_engine.monitoring_insights),
            'integration_monitoring': self.integration_monitoring,
            'integration_status': {
                'resource_allocation': RESOURCE_ALLOCATION_AVAILABLE,
                'pipeline': PIPELINE_AVAILABLE,
                'fallback_system': FALLBACK_AVAILABLE,
                'consensus_system': CONSENSUS_AVAILABLE
            }
        }

        # Add metric details
        status['active_metrics'] = {}
        for metric_id, metric in self.adaptive_engine.active_metrics.items():
            recent_calculations = self.adaptive_engine.get_metric_values(metric_id, 3)
            status['active_metrics'][metric_id] = {
                'name': metric.name,
                'type': metric.metric_type.name,
                'importance': metric.importance.name,
                'usage_count': metric.usage_count,
                'recent_values': [c.value for c in recent_calculations]
            }

        return status

    def get_recent_insights(self, count: int = 10) -> List[MonitoringInsight]:
        """Get recent monitoring insights."""
        insights = self.adaptive_engine.get_current_insights()
        return insights[-count:] if insights else []

async def main():
    """Main function to demonstrate autonomous execution monitoring."""
    logging.basicConfig(level=logging.INFO)

    monitoring_system = AutonomousExecutionMonitoring()

    print("=== Autonomous Execution Monitoring Demo ===")

    try:
        # Start monitoring
        print("\n1. Starting autonomous execution monitoring...")
        await monitoring_system.start_monitoring()
        await asyncio.sleep(3.0)  # Let monitoring initialize

        # Record some sample events
        print("\n2. Recording sample agent events...")
        sample_agents = ['analysis_agent', 'processing_agent', 'validation_agent']

        for i in range(15):
            agent = sample_agents[i % len(sample_agents)]

            # Vary event types and data
            if i % 4 == 0:
                monitoring_system.record_agent_event(
                    agent_id=agent,
                    event_type='task_completion',
                    data={
                        'duration': 1.5 + (i * 0.1),
                        'items_processed': 50 + i * 5,
                        'success': True,
                        'cpu_usage': 0.6 + (i * 0.02)
                    }
                )
            elif i % 4 == 1:
                monitoring_system.record_agent_event(
                    agent_id=agent,
                    event_type='error_occurred',
                    data={
                        'error': 'Connection timeout',
                        'error_type': 'NetworkError',
                        'recovery_attempted': True
                    }
                )
            else:
                monitoring_system.record_agent_event(
                    agent_id=agent,
                    event_type='resource_update',
                    data={
                        'memory_usage': 200 + i * 10,
                        'cpu_usage': 0.4 + (i * 0.03),
                        'network_io': 1000 + i * 100
                    }
                )

            await asyncio.sleep(0.5)  # Stagger events

        # Wait for metric discovery and adaptation
        print("\n3. Waiting for metric discovery and adaptation...")
        await asyncio.sleep(10.0)

        # Show discovered metrics
        print("\n4. Discovered metrics and monitoring status:")
        status = monitoring_system.get_monitoring_status()

        print(f"   Total events collected: {status['total_events_collected']}")
        print(f"   Active metrics: {status['active_metrics_count']}")
        print(f"   Discovered metrics: {status['discovered_metrics_count']}")
        print(f"   Current insights: {status['current_insights_count']}")

        print("\n   Active metrics details:")
        for metric_id, details in status['active_metrics'].items():
            print(f"     {details['name']} ({details['type']})")
            print(f"       Importance: {details['importance']}")
            print(f"       Usage count: {details['usage_count']}")
            if details['recent_values']:
                print(f"       Recent values: {[f'{v:.3f}' for v in details['recent_values']]}")

        # Continue monitoring to generate insights
        print("\n5. Continuing monitoring for insight generation...")
        await asyncio.sleep(15.0)

        # Show generated insights
        insights = monitoring_system.get_recent_insights(5)
        print(f"\n6. Generated insights ({len(insights)}):")
        for insight in insights:
            print(f"   {insight.title}")
            print(f"     {insight.description}")
            print(f"     Confidence: {insight.confidence:.2f}")
            if insight.recommendation:
                print(f"     Recommendation: {insight.recommendation}")

        # Final status
        final_status = monitoring_system.get_monitoring_status()
        print(f"\n7. Final monitoring statistics:")
        print(f"   Total events: {final_status['total_events_collected']}")
        print(f"   Active metrics: {final_status['active_metrics_count']}")
        print(f"   Generated insights: {final_status['current_insights_count']}")
        print(f"   Integration status: {final_status['integration_status']}")

    finally:
        # Clean shutdown
        print("\n8. Shutting down monitoring system...")
        await monitoring_system.stop_monitoring()

    print("\n=== Autonomous Execution Monitoring Demo Complete ===")

if __name__ == "__main__":
    asyncio.run(main())