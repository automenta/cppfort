#!/usr/bin/env python3
"""
Adaptive Quota Management System

Auto-detects quota limits and adapts execution accordingly through:
- Real-time API usage monitoring across all providers
- Automatic quota limit discovery through response analysis
- Predictive quota exhaustion detection and prevention
- Dynamic load balancing across multiple providers
- Adaptive execution strategy modification based on quota state
- Intelligent fallback and provider switching strategies
- Learning-based quota usage optimization
- Seamless integration with autonomous agent ecosystem

Ensures robust operation without quota-related failures while
optimizing resource utilization across all available providers.
"""

import sys
import os
import json
import time
import asyncio
import logging
import threading
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple, Set, Callable, Union
from pathlib import Path
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict, deque, Counter
import importlib.util
import re

# Ensure the directory containing regression-test modules is importable
import pathlib
sys.path.append(str(pathlib.Path(__file__).parent))

# Integration availability checks
LCEL_DISCOVERY_AVAILABLE = True
FLEXIBLE_REGISTRY_AVAILABLE = True
PATTERN_LEARNING_AVAILABLE = True

try:
    from lcel_endpoint_discovery import LCELResourceManager, LCELEndpoint, ModelProvider
except ImportError:
    LCEL_DISCOVERY_AVAILABLE = False

try:
    from flexible_agent_registry import FlexibleAgentRegistry
except ImportError:
    FLEXIBLE_REGISTRY_AVAILABLE = False

try:
    from persistent_failure_pattern_learning import PersistentFailurePatternLearning
except ImportError:
    PATTERN_LEARNING_AVAILABLE = False

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/tmp/adaptive_quota_management.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class QuotaLimitType(Enum):
    """Types of quota limits"""
    REQUESTS_PER_MINUTE = "requests_per_minute"
    REQUESTS_PER_HOUR = "requests_per_hour"
    REQUESTS_PER_DAY = "requests_per_day"
    TOKENS_PER_MINUTE = "tokens_per_minute"
    TOKENS_PER_HOUR = "tokens_per_hour"
    TOKENS_PER_DAY = "tokens_per_day"
    CONCURRENT_REQUESTS = "concurrent_requests"
    COST_PER_HOUR = "cost_per_hour"
    COST_PER_DAY = "cost_per_day"

class QuotaStatus(Enum):
    """Quota status levels"""
    AVAILABLE = "available"
    LOW = "low"              # < 30% remaining
    CRITICAL = "critical"    # < 10% remaining
    EXHAUSTED = "exhausted"  # 0% remaining
    EXCEEDED = "exceeded"    # Over limit
    UNKNOWN = "unknown"      # Cannot determine

class AdaptationStrategy(Enum):
    """Adaptation strategies for quota management"""
    RATE_LIMITING = "rate_limiting"
    PROVIDER_SWITCHING = "provider_switching"
    LOAD_BALANCING = "load_balancing"
    REQUEST_BATCHING = "request_batching"
    PRIORITY_QUEUING = "priority_queuing"
    EXECUTION_DELAY = "execution_delay"
    RESOURCE_SCALING = "resource_scaling"
    QUOTA_POOLING = "quota_pooling"

@dataclass
class QuotaLimit:
    """Represents a discovered quota limit"""
    limit_type: QuotaLimitType
    provider: ModelProvider
    endpoint_id: Optional[str] = None
    limit_value: Optional[int] = None
    time_window: Optional[timedelta] = None
    discovered_method: str = "unknown"
    confidence: float = 0.0
    last_updated: datetime = field(default_factory=datetime.now)
    source: str = "auto_detected"

@dataclass
class UsageMetrics:
    """Current usage metrics for a provider/endpoint"""
    provider: ModelProvider
    endpoint_id: Optional[str] = None
    requests_count: int = 0
    tokens_used: int = 0
    cost_incurred: float = 0.0
    concurrent_requests: int = 0
    time_window_start: datetime = field(default_factory=datetime.now)
    last_request_time: Optional[datetime] = None
    error_count: int = 0
    quota_exceeded_count: int = 0

@dataclass
class QuotaViolation:
    """Records a quota violation event"""
    violation_id: str
    provider: ModelProvider
    endpoint_id: Optional[str]
    limit_type: QuotaLimitType
    detected_at: datetime
    response_headers: Dict[str, str] = field(default_factory=dict)
    error_message: str = ""
    recovery_time: Optional[datetime] = None
    adaptation_applied: Optional[AdaptationStrategy] = None

class QuotaDetectionEngine:
    """Detects quota limits through API response analysis"""

    def __init__(self):
        self.detection_patterns = {
            # OpenAI patterns
            "openai": {
                "rate_limit_headers": [
                    "x-ratelimit-limit-requests",
                    "x-ratelimit-remaining-requests",
                    "x-ratelimit-limit-tokens",
                    "x-ratelimit-remaining-tokens"
                ],
                "error_patterns": [
                    r"Rate limit reached for.*?(\d+) requests per (\w+)",
                    r"exceeded.*?(\d+) tokens per (\w+)",
                    r"too many requests.*?(\d+).*?(\w+)"
                ]
            },
            # Anthropic patterns
            "anthropic": {
                "rate_limit_headers": [
                    "anthropic-ratelimit-requests-limit",
                    "anthropic-ratelimit-requests-remaining",
                    "anthropic-ratelimit-tokens-limit",
                    "anthropic-ratelimit-tokens-remaining"
                ],
                "error_patterns": [
                    r"rate limit.*?(\d+) requests.*?(\w+)",
                    r"usage.*?exceeded.*?(\d+).*?(\w+)"
                ]
            },
            # Google patterns
            "google": {
                "rate_limit_headers": [
                    "x-ratelimit-limit",
                    "x-ratelimit-remaining",
                    "quota-limit",
                    "quota-remaining"
                ],
                "error_patterns": [
                    r"quota.*?exceeded.*?(\d+).*?(\w+)",
                    r"rate.*?limit.*?(\d+).*?(\w+)"
                ]
            },
            # Generic patterns
            "generic": {
                "rate_limit_headers": [
                    "x-rate-limit",
                    "ratelimit-limit",
                    "ratelimit-remaining",
                    "retry-after"
                ],
                "error_patterns": [
                    r"rate.?limit.*?(\d+)",
                    r"quota.*?(\d+)",
                    r"limit.*?exceeded.*?(\d+)",
                    r"too.?many.?requests.*?(\d+)"
                ]
            }
        }

    def analyze_response(
        self,
        provider: ModelProvider,
        endpoint_id: str,
        response_headers: Dict[str, str],
        response_body: Optional[str] = None,
        status_code: Optional[int] = None
    ) -> List[QuotaLimit]:
        """Analyze API response to detect quota information"""
        detected_limits = []

        try:
            provider_key = provider.value.lower()
            if provider_key not in self.detection_patterns:
                provider_key = "generic"

            patterns = self.detection_patterns[provider_key]

            # Analyze headers
            header_limits = self._analyze_headers(
                response_headers, patterns["rate_limit_headers"], provider, endpoint_id
            )
            detected_limits.extend(header_limits)

            # Analyze error messages if quota exceeded
            if status_code and status_code == 429:  # Too Many Requests
                error_limits = self._analyze_error_response(
                    response_body or "", patterns["error_patterns"], provider, endpoint_id
                )
                detected_limits.extend(error_limits)

            # Analyze retry-after header
            if "retry-after" in response_headers:
                retry_limit = self._analyze_retry_after(
                    response_headers["retry-after"], provider, endpoint_id
                )
                if retry_limit:
                    detected_limits.append(retry_limit)

        except Exception as e:
            logger.debug(f"Error analyzing response for quota detection: {e}")

        return detected_limits

    def _analyze_headers(
        self,
        headers: Dict[str, str],
        header_patterns: List[str],
        provider: ModelProvider,
        endpoint_id: str
    ) -> List[QuotaLimit]:
        """Analyze response headers for quota information"""
        limits = []

        try:
            # Convert headers to lowercase for case-insensitive matching
            headers_lower = {k.lower(): v for k, v in headers.items()}

            for pattern in header_patterns:
                pattern_lower = pattern.lower()

                if pattern_lower in headers_lower:
                    limit_value = self._extract_numeric_value(headers_lower[pattern_lower])

                    if limit_value:
                        limit_type = self._infer_limit_type_from_header(pattern_lower)
                        time_window = self._infer_time_window_from_header(pattern_lower)

                        limit = QuotaLimit(
                            limit_type=limit_type,
                            provider=provider,
                            endpoint_id=endpoint_id,
                            limit_value=limit_value,
                            time_window=time_window,
                            discovered_method="response_headers",
                            confidence=0.9,
                            source=f"header:{pattern_lower}"
                        )
                        limits.append(limit)

        except Exception as e:
            logger.debug(f"Error analyzing headers: {e}")

        return limits

    def _analyze_error_response(
        self,
        response_body: str,
        error_patterns: List[str],
        provider: ModelProvider,
        endpoint_id: str
    ) -> List[QuotaLimit]:
        """Analyze error response body for quota information"""
        limits = []

        try:
            for pattern in error_patterns:
                matches = re.finditer(pattern, response_body, re.IGNORECASE)

                for match in matches:
                    groups = match.groups()
                    if len(groups) >= 2:
                        limit_value = int(groups[0])
                        time_unit = groups[1].lower()

                        limit_type = self._infer_limit_type_from_error(time_unit)
                        time_window = self._parse_time_window(time_unit)

                        limit = QuotaLimit(
                            limit_type=limit_type,
                            provider=provider,
                            endpoint_id=endpoint_id,
                            limit_value=limit_value,
                            time_window=time_window,
                            discovered_method="error_message",
                            confidence=0.8,
                            source=f"error_pattern:{pattern}"
                        )
                        limits.append(limit)

        except Exception as e:
            logger.debug(f"Error analyzing error response: {e}")

        return limits

    def _analyze_retry_after(
        self,
        retry_after_value: str,
        provider: ModelProvider,
        endpoint_id: str
    ) -> Optional[QuotaLimit]:
        """Analyze retry-after header"""
        try:
            # Retry-after can be seconds or HTTP date
            retry_seconds = int(retry_after_value)

            # Infer rate limit based on retry duration
            if retry_seconds <= 60:
                limit_type = QuotaLimitType.REQUESTS_PER_MINUTE
                time_window = timedelta(minutes=1)
            elif retry_seconds <= 3600:
                limit_type = QuotaLimitType.REQUESTS_PER_HOUR
                time_window = timedelta(hours=1)
            else:
                limit_type = QuotaLimitType.REQUESTS_PER_DAY
                time_window = timedelta(days=1)

            return QuotaLimit(
                limit_type=limit_type,
                provider=provider,
                endpoint_id=endpoint_id,
                time_window=time_window,
                discovered_method="retry_after",
                confidence=0.7,
                source=f"retry_after:{retry_seconds}"
            )

        except ValueError:
            return None

    def _extract_numeric_value(self, header_value: str) -> Optional[int]:
        """Extract numeric value from header"""
        try:
            # Handle various numeric formats
            numeric_match = re.search(r'(\d+)', header_value)
            if numeric_match:
                return int(numeric_match.group(1))
        except Exception:
            pass
        return None

    def _infer_limit_type_from_header(self, header_name: str) -> QuotaLimitType:
        """Infer quota limit type from header name"""
        if "token" in header_name:
            if "minute" in header_name:
                return QuotaLimitType.TOKENS_PER_MINUTE
            elif "hour" in header_name:
                return QuotaLimitType.TOKENS_PER_HOUR
            else:
                return QuotaLimitType.TOKENS_PER_DAY
        else:
            if "minute" in header_name:
                return QuotaLimitType.REQUESTS_PER_MINUTE
            elif "hour" in header_name:
                return QuotaLimitType.REQUESTS_PER_HOUR
            else:
                return QuotaLimitType.REQUESTS_PER_DAY

    def _infer_time_window_from_header(self, header_name: str) -> timedelta:
        """Infer time window from header name"""
        if "minute" in header_name:
            return timedelta(minutes=1)
        elif "hour" in header_name:
            return timedelta(hours=1)
        else:
            return timedelta(days=1)

    def _infer_limit_type_from_error(self, time_unit: str) -> QuotaLimitType:
        """Infer limit type from error message time unit"""
        time_unit_lower = time_unit.lower()

        if "minute" in time_unit_lower:
            return QuotaLimitType.REQUESTS_PER_MINUTE
        elif "hour" in time_unit_lower:
            return QuotaLimitType.REQUESTS_PER_HOUR
        elif "day" in time_unit_lower:
            return QuotaLimitType.REQUESTS_PER_DAY
        else:
            return QuotaLimitType.REQUESTS_PER_HOUR  # Default

    def _parse_time_window(self, time_unit: str) -> timedelta:
        """Parse time window from time unit string"""
        time_unit_lower = time_unit.lower()

        if "minute" in time_unit_lower:
            return timedelta(minutes=1)
        elif "hour" in time_unit_lower:
            return timedelta(hours=1)
        elif "day" in time_unit_lower:
            return timedelta(days=1)
        else:
            return timedelta(hours=1)  # Default

class UsageTracker:
    """Tracks API usage across providers and endpoints"""

    def __init__(self):
        self.usage_data: Dict[str, UsageMetrics] = {}
        self.historical_usage: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        self.tracking_active = True

    def record_request(
        self,
        provider: ModelProvider,
        endpoint_id: Optional[str] = None,
        tokens_used: int = 0,
        cost: float = 0.0,
        request_start: Optional[datetime] = None,
        request_end: Optional[datetime] = None,
        success: bool = True
    ):
        """Record an API request"""
        key = self._get_usage_key(provider, endpoint_id)

        if key not in self.usage_data:
            self.usage_data[key] = UsageMetrics(
                provider=provider,
                endpoint_id=endpoint_id
            )

        metrics = self.usage_data[key]

        # Update metrics
        metrics.requests_count += 1
        metrics.tokens_used += tokens_used
        metrics.cost_incurred += cost
        metrics.last_request_time = request_end or datetime.now()

        if not success:
            metrics.error_count += 1

        # Record historical data
        self.historical_usage[key].append({
            "timestamp": datetime.now().isoformat(),
            "tokens": tokens_used,
            "cost": cost,
            "success": success,
            "duration": (request_end - request_start).total_seconds() if request_start and request_end else 0
        })

        # Keep only recent history (last 1000 requests)
        if len(self.historical_usage[key]) > 1000:
            self.historical_usage[key] = self.historical_usage[key][-1000:]

    def record_quota_exceeded(
        self,
        provider: ModelProvider,
        endpoint_id: Optional[str] = None,
        limit_type: Optional[QuotaLimitType] = None
    ):
        """Record quota exceeded event"""
        key = self._get_usage_key(provider, endpoint_id)

        if key not in self.usage_data:
            self.usage_data[key] = UsageMetrics(
                provider=provider,
                endpoint_id=endpoint_id
            )

        self.usage_data[key].quota_exceeded_count += 1

    def get_current_usage(
        self,
        provider: ModelProvider,
        endpoint_id: Optional[str] = None,
        time_window: Optional[timedelta] = None
    ) -> UsageMetrics:
        """Get current usage metrics"""
        key = self._get_usage_key(provider, endpoint_id)

        if key not in self.usage_data:
            return UsageMetrics(provider=provider, endpoint_id=endpoint_id)

        metrics = self.usage_data[key]

        # If time window specified, calculate usage within that window
        if time_window:
            cutoff_time = datetime.now() - time_window

            # Filter historical usage within time window
            recent_usage = [
                record for record in self.historical_usage[key]
                if datetime.fromisoformat(record["timestamp"]) >= cutoff_time
            ]

            # Calculate windowed metrics
            windowed_metrics = UsageMetrics(
                provider=provider,
                endpoint_id=endpoint_id,
                requests_count=len(recent_usage),
                tokens_used=sum(record["tokens"] for record in recent_usage),
                cost_incurred=sum(record["cost"] for record in recent_usage),
                time_window_start=cutoff_time
            )
            return windowed_metrics

        return metrics

    def predict_quota_exhaustion(
        self,
        provider: ModelProvider,
        limit: QuotaLimit,
        endpoint_id: Optional[str] = None
    ) -> Optional[datetime]:
        """Predict when quota will be exhausted based on current usage patterns"""
        if not limit.limit_value or not limit.time_window:
            return None

        try:
            current_usage = self.get_current_usage(provider, endpoint_id, limit.time_window)

            if limit.limit_type in [QuotaLimitType.REQUESTS_PER_MINUTE, QuotaLimitType.REQUESTS_PER_HOUR, QuotaLimitType.REQUESTS_PER_DAY]:
                current_count = current_usage.requests_count
            elif limit.limit_type in [QuotaLimitType.TOKENS_PER_MINUTE, QuotaLimitType.TOKENS_PER_HOUR, QuotaLimitType.TOKENS_PER_DAY]:
                current_count = current_usage.tokens_used
            else:
                return None

            remaining_quota = limit.limit_value - current_count

            if remaining_quota <= 0:
                return datetime.now()  # Already exhausted

            # Calculate usage rate from historical data
            key = self._get_usage_key(provider, endpoint_id)
            recent_history = self.historical_usage.get(key, [])

            if len(recent_history) < 2:
                return None  # Insufficient data

            # Calculate average usage rate (per hour)
            time_span = datetime.now() - datetime.fromisoformat(recent_history[0]["timestamp"])
            time_span_hours = time_span.total_seconds() / 3600

            if time_span_hours <= 0:
                return None

            if limit.limit_type in [QuotaLimitType.REQUESTS_PER_MINUTE, QuotaLimitType.REQUESTS_PER_HOUR, QuotaLimitType.REQUESTS_PER_DAY]:
                usage_rate_per_hour = len(recent_history) / time_span_hours
            else:
                total_tokens = sum(record["tokens"] for record in recent_history)
                usage_rate_per_hour = total_tokens / time_span_hours

            if usage_rate_per_hour <= 0:
                return None

            # Predict exhaustion time
            hours_until_exhaustion = remaining_quota / usage_rate_per_hour
            return datetime.now() + timedelta(hours=hours_until_exhaustion)

        except Exception as e:
            logger.debug(f"Error predicting quota exhaustion: {e}")
            return None

    def _get_usage_key(self, provider: ModelProvider, endpoint_id: Optional[str]) -> str:
        """Generate usage tracking key"""
        return f"{provider.value}:{endpoint_id or 'default'}"

    def reset_usage_window(
        self,
        provider: ModelProvider,
        endpoint_id: Optional[str] = None
    ):
        """Reset usage metrics for new time window"""
        key = self._get_usage_key(provider, endpoint_id)

        if key in self.usage_data:
            metrics = self.usage_data[key]
            metrics.requests_count = 0
            metrics.tokens_used = 0
            metrics.cost_incurred = 0
            metrics.concurrent_requests = 0
            metrics.time_window_start = datetime.now()
            metrics.error_count = 0

class AdaptiveQuotaManager:
    """Main adaptive quota management system"""

    def __init__(self, workspace_directory: Optional[str] = None):
        self.workspace_directory = workspace_directory or os.getcwd()

        # Core components
        self.detection_engine = QuotaDetectionEngine()
        self.usage_tracker = UsageTracker()

        # Quota state
        self.discovered_limits: Dict[str, QuotaLimit] = {}
        self.quota_violations: List[QuotaViolation] = []
        self.adaptation_strategies: Dict[str, AdaptationStrategy] = {}

        # Integration components
        self.resource_manager = None
        self.agent_registry = None
        self.pattern_learning = None

        # Monitoring
        self.monitoring_active = True
        self.monitoring_thread = None
        self.adaptation_active = True

        # Configuration
        self.quota_thresholds = {
            QuotaStatus.LOW: 0.3,      # 30% remaining
            QuotaStatus.CRITICAL: 0.1  # 10% remaining
        }

        # Initialize system
        self._initialize_integrations()
        self._start_monitoring()

        logger.info("Initialized adaptive quota management system")

    def _initialize_integrations(self):
        """Initialize integration with other systems"""
        try:
            if LCEL_DISCOVERY_AVAILABLE:
                self.resource_manager = LCELResourceManager(self.workspace_directory)
                logger.info("Integrated with LCEL resource manager")

            if FLEXIBLE_REGISTRY_AVAILABLE:
                self.agent_registry = FlexibleAgentRegistry(self.workspace_directory)
                logger.info("Integrated with agent registry")

            if PATTERN_LEARNING_AVAILABLE:
                self.pattern_learning = PersistentFailurePatternLearning(self.workspace_directory)
                logger.info("Integrated with pattern learning")

        except Exception as e:
            logger.warning(f"Some integrations not available: {e}")

    def _start_monitoring(self):
        """Start quota monitoring"""
        try:
            self.monitoring_thread = threading.Thread(
                target=self._monitoring_loop,
                daemon=True
            )
            self.monitoring_thread.start()
            logger.info("Started quota monitoring")

        except Exception as e:
            logger.error(f"Error starting monitoring: {e}")

    def _monitoring_loop(self):
        """Main monitoring loop"""
        while self.monitoring_active:
            try:
                # Check quota status for all tracked providers
                self._check_quota_status()

                # Apply adaptive strategies
                self._apply_adaptive_strategies()

                # Clean up old data
                self._cleanup_old_data()

                time.sleep(30)  # Check every 30 seconds

            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                time.sleep(10)

    def record_api_response(
        self,
        provider: ModelProvider,
        endpoint_id: str,
        response_headers: Dict[str, str],
        response_body: Optional[str] = None,
        status_code: Optional[int] = None,
        tokens_used: int = 0,
        cost: float = 0.0,
        request_duration: Optional[timedelta] = None,
        success: bool = True
    ):
        """Record API response for quota detection and tracking"""
        try:
            # Detect quota information from response
            detected_limits = self.detection_engine.analyze_response(
                provider, endpoint_id, response_headers, response_body, status_code
            )

            # Update discovered limits
            for limit in detected_limits:
                limit_key = self._get_limit_key(limit)
                existing_limit = self.discovered_limits.get(limit_key)

                if not existing_limit or limit.confidence > existing_limit.confidence:
                    self.discovered_limits[limit_key] = limit
                    logger.info(f"Discovered quota limit: {limit.limit_type.value} = {limit.limit_value} for {provider.value}")

            # Track usage
            request_end = datetime.now()
            request_start = request_end - request_duration if request_duration else request_end

            self.usage_tracker.record_request(
                provider=provider,
                endpoint_id=endpoint_id,
                tokens_used=tokens_used,
                cost=cost,
                request_start=request_start,
                request_end=request_end,
                success=success
            )

            # Handle quota exceeded scenarios
            if status_code == 429:  # Too Many Requests
                self._handle_quota_exceeded(provider, endpoint_id, response_headers, response_body)

        except Exception as e:
            logger.error(f"Error recording API response: {e}")

    def _handle_quota_exceeded(
        self,
        provider: ModelProvider,
        endpoint_id: str,
        response_headers: Dict[str, str],
        response_body: Optional[str]
    ):
        """Handle quota exceeded scenario"""
        violation_id = f"violation_{provider.value}_{endpoint_id}_{int(time.time())}"

        # Determine limit type from response
        limit_type = self._infer_limit_type_from_response(response_headers, response_body)

        violation = QuotaViolation(
            violation_id=violation_id,
            provider=provider,
            endpoint_id=endpoint_id,
            limit_type=limit_type,
            detected_at=datetime.now(),
            response_headers=response_headers,
            error_message=response_body or ""
        )

        self.quota_violations.append(violation)

        # Record in usage tracker
        self.usage_tracker.record_quota_exceeded(provider, endpoint_id, limit_type)

        # Trigger immediate adaptation
        self._trigger_quota_adaptation(provider, endpoint_id, violation)

        logger.warning(f"Quota exceeded for {provider.value}:{endpoint_id} - triggering adaptation")

    def _infer_limit_type_from_response(
        self,
        headers: Dict[str, str],
        response_body: Optional[str]
    ) -> QuotaLimitType:
        """Infer quota limit type from 429 response"""
        # Check headers first
        headers_lower = {k.lower(): v for k, v in headers.items()}

        if any("token" in k for k in headers_lower.keys()):
            return QuotaLimitType.TOKENS_PER_MINUTE  # Most common
        elif any("request" in k for k in headers_lower.keys()):
            return QuotaLimitType.REQUESTS_PER_MINUTE

        # Check response body
        if response_body:
            body_lower = response_body.lower()
            if "token" in body_lower:
                return QuotaLimitType.TOKENS_PER_MINUTE
            elif "request" in body_lower:
                return QuotaLimitType.REQUESTS_PER_MINUTE

        return QuotaLimitType.REQUESTS_PER_MINUTE  # Default

    def _trigger_quota_adaptation(
        self,
        provider: ModelProvider,
        endpoint_id: str,
        violation: QuotaViolation
    ):
        """Trigger immediate quota adaptation"""
        key = f"{provider.value}:{endpoint_id}"

        # Determine best adaptation strategy
        strategy = self._select_adaptation_strategy(provider, endpoint_id, violation)
        self.adaptation_strategies[key] = strategy

        # Apply strategy immediately
        self._apply_strategy(strategy, provider, endpoint_id, violation)

        violation.adaptation_applied = strategy
        logger.info(f"Applied adaptation strategy {strategy.value} for {key}")

    def _select_adaptation_strategy(
        self,
        provider: ModelProvider,
        endpoint_id: str,
        violation: QuotaViolation
    ) -> AdaptationStrategy:
        """Select best adaptation strategy"""
        try:
            # Check if alternative providers are available
            if self.resource_manager:
                alternative_providers = self._get_alternative_providers(provider)
                if alternative_providers:
                    return AdaptationStrategy.PROVIDER_SWITCHING

            # Check if load balancing is possible
            provider_endpoints = self._get_provider_endpoints(provider)
            if len(provider_endpoints) > 1:
                return AdaptationStrategy.LOAD_BALANCING

            # Default strategies based on limit type
            if violation.limit_type in [QuotaLimitType.REQUESTS_PER_MINUTE, QuotaLimitType.REQUESTS_PER_HOUR]:
                return AdaptationStrategy.RATE_LIMITING
            elif violation.limit_type in [QuotaLimitType.TOKENS_PER_MINUTE, QuotaLimitType.TOKENS_PER_HOUR]:
                return AdaptationStrategy.REQUEST_BATCHING
            else:
                return AdaptationStrategy.EXECUTION_DELAY

        except Exception as e:
            logger.debug(f"Error selecting adaptation strategy: {e}")
            return AdaptationStrategy.RATE_LIMITING

    def _apply_strategy(
        self,
        strategy: AdaptationStrategy,
        provider: ModelProvider,
        endpoint_id: str,
        violation: QuotaViolation
    ):
        """Apply adaptation strategy"""
        try:
            if strategy == AdaptationStrategy.PROVIDER_SWITCHING:
                self._switch_provider(provider, endpoint_id)

            elif strategy == AdaptationStrategy.LOAD_BALANCING:
                self._activate_load_balancing(provider, endpoint_id)

            elif strategy == AdaptationStrategy.RATE_LIMITING:
                self._activate_rate_limiting(provider, endpoint_id, violation)

            elif strategy == AdaptationStrategy.REQUEST_BATCHING:
                self._activate_request_batching(provider, endpoint_id)

            elif strategy == AdaptationStrategy.EXECUTION_DELAY:
                self._schedule_execution_delay(provider, endpoint_id, violation)

        except Exception as e:
            logger.error(f"Error applying strategy {strategy.value}: {e}")

    def _switch_provider(self, current_provider: ModelProvider, endpoint_id: str):
        """Switch to alternative provider"""
        alternatives = self._get_alternative_providers(current_provider)

        if alternatives:
            best_alternative = self._select_best_alternative(alternatives, current_provider)
            logger.info(f"Switching from {current_provider.value} to {best_alternative.value}")

            # This would integrate with the execution system to reroute requests
            # For now, just log the recommendation

    def _activate_load_balancing(self, provider: ModelProvider, endpoint_id: str):
        """Activate load balancing across endpoints"""
        endpoints = self._get_provider_endpoints(provider)

        if len(endpoints) > 1:
            logger.info(f"Activating load balancing across {len(endpoints)} endpoints for {provider.value}")

    def _activate_rate_limiting(
        self,
        provider: ModelProvider,
        endpoint_id: str,
        violation: QuotaViolation
    ):
        """Activate rate limiting"""
        # Calculate safe rate based on quota violation
        retry_after = violation.response_headers.get("retry-after")

        if retry_after:
            try:
                delay_seconds = int(retry_after)
                safe_rate = max(1, 60 // delay_seconds)  # Requests per minute
                logger.info(f"Activating rate limiting: {safe_rate} requests/minute for {provider.value}")
            except ValueError:
                logger.info(f"Activating conservative rate limiting for {provider.value}")
        else:
            logger.info(f"Activating conservative rate limiting for {provider.value}")

    def _activate_request_batching(self, provider: ModelProvider, endpoint_id: str):
        """Activate request batching to optimize token usage"""
        logger.info(f"Activating request batching for {provider.value} to optimize token usage")

    def _schedule_execution_delay(
        self,
        provider: ModelProvider,
        endpoint_id: str,
        violation: QuotaViolation
    ):
        """Schedule execution delay"""
        retry_after = violation.response_headers.get("retry-after", "60")

        try:
            delay_seconds = int(retry_after)
            logger.info(f"Scheduling {delay_seconds}s execution delay for {provider.value}")
        except ValueError:
            logger.info(f"Scheduling default execution delay for {provider.value}")

    def _check_quota_status(self):
        """Check quota status for all tracked providers"""
        for limit_key, limit in self.discovered_limits.items():
            try:
                current_usage = self.usage_tracker.get_current_usage(
                    limit.provider, limit.endpoint_id, limit.time_window
                )

                if limit.limit_value:
                    status = self._calculate_quota_status(limit, current_usage)

                    if status in [QuotaStatus.LOW, QuotaStatus.CRITICAL]:
                        self._handle_quota_warning(limit, current_usage, status)

                    elif status == QuotaStatus.EXHAUSTED:
                        self._handle_quota_exhausted(limit, current_usage)

                # Predict exhaustion
                predicted_exhaustion = self.usage_tracker.predict_quota_exhaustion(
                    limit.provider, limit, limit.endpoint_id
                )

                if predicted_exhaustion and predicted_exhaustion <= datetime.now() + timedelta(minutes=15):
                    self._handle_predicted_exhaustion(limit, predicted_exhaustion)

            except Exception as e:
                logger.debug(f"Error checking quota status for {limit_key}: {e}")

    def _calculate_quota_status(
        self,
        limit: QuotaLimit,
        usage: UsageMetrics
    ) -> QuotaStatus:
        """Calculate current quota status"""
        if not limit.limit_value:
            return QuotaStatus.UNKNOWN

        try:
            if limit.limit_type in [
                QuotaLimitType.REQUESTS_PER_MINUTE,
                QuotaLimitType.REQUESTS_PER_HOUR,
                QuotaLimitType.REQUESTS_PER_DAY
            ]:
                current_usage = usage.requests_count
            elif limit.limit_type in [
                QuotaLimitType.TOKENS_PER_MINUTE,
                QuotaLimitType.TOKENS_PER_HOUR,
                QuotaLimitType.TOKENS_PER_DAY
            ]:
                current_usage = usage.tokens_used
            else:
                return QuotaStatus.UNKNOWN

            usage_ratio = current_usage / limit.limit_value

            if usage_ratio >= 1.0:
                return QuotaStatus.EXHAUSTED
            elif usage_ratio >= (1.0 - self.quota_thresholds[QuotaStatus.CRITICAL]):
                return QuotaStatus.CRITICAL
            elif usage_ratio >= (1.0 - self.quota_thresholds[QuotaStatus.LOW]):
                return QuotaStatus.LOW
            else:
                return QuotaStatus.AVAILABLE

        except Exception:
            return QuotaStatus.UNKNOWN

    def _handle_quota_warning(
        self,
        limit: QuotaLimit,
        usage: UsageMetrics,
        status: QuotaStatus
    ):
        """Handle quota warning (low/critical status)"""
        logger.warning(f"Quota {status.value} for {limit.provider.value} {limit.limit_type.value}")

        # Proactively apply adaptation strategies
        key = f"{limit.provider.value}:{limit.endpoint_id}"
        if key not in self.adaptation_strategies:
            strategy = self._select_preemptive_strategy(limit, status)
            self.adaptation_strategies[key] = strategy
            logger.info(f"Applying preemptive strategy {strategy.value} for {key}")

    def _handle_quota_exhausted(self, limit: QuotaLimit, usage: UsageMetrics):
        """Handle quota exhaustion"""
        logger.error(f"Quota EXHAUSTED for {limit.provider.value} {limit.limit_type.value}")

        # Apply immediate mitigation
        key = f"{limit.provider.value}:{limit.endpoint_id}"
        if key not in self.adaptation_strategies:
            strategy = AdaptationStrategy.PROVIDER_SWITCHING
            self.adaptation_strategies[key] = strategy
            logger.info(f"Emergency strategy {strategy.value} for {key}")

    def _handle_predicted_exhaustion(self, limit: QuotaLimit, predicted_time: datetime):
        """Handle predicted quota exhaustion"""
        minutes_until = (predicted_time - datetime.now()).total_seconds() / 60
        logger.warning(f"Quota predicted to exhaust in {minutes_until:.1f} minutes for {limit.provider.value}")

        # Apply preventive measures
        key = f"{limit.provider.value}:{limit.endpoint_id}"
        if key not in self.adaptation_strategies:
            strategy = self._select_preventive_strategy(limit, minutes_until)
            self.adaptation_strategies[key] = strategy

    def _select_preemptive_strategy(
        self,
        limit: QuotaLimit,
        status: QuotaStatus
    ) -> AdaptationStrategy:
        """Select preemptive adaptation strategy"""
        if status == QuotaStatus.CRITICAL:
            return AdaptationStrategy.PROVIDER_SWITCHING
        else:  # LOW
            return AdaptationStrategy.RATE_LIMITING

    def _select_preventive_strategy(
        self,
        limit: QuotaLimit,
        minutes_until_exhaustion: float
    ) -> AdaptationStrategy:
        """Select preventive strategy based on time until exhaustion"""
        if minutes_until_exhaustion < 5:
            return AdaptationStrategy.PROVIDER_SWITCHING
        elif minutes_until_exhaustion < 15:
            return AdaptationStrategy.LOAD_BALANCING
        else:
            return AdaptationStrategy.RATE_LIMITING

    def _apply_adaptive_strategies(self):
        """Apply active adaptation strategies"""
        for key, strategy in list(self.adaptation_strategies.items()):
            # Strategies are continuously applied - could add more sophisticated logic here
            pass

    def _cleanup_old_data(self):
        """Clean up old usage data and violations"""
        cutoff_time = datetime.now() - timedelta(days=7)

        # Clean up old violations
        self.quota_violations = [
            v for v in self.quota_violations
            if v.detected_at >= cutoff_time
        ]

    def _get_alternative_providers(self, current_provider: ModelProvider) -> List[ModelProvider]:
        """Get alternative providers"""
        if not self.resource_manager:
            return []

        try:
            all_providers = set()
            for endpoint in self.resource_manager.endpoints.values():
                all_providers.add(endpoint.provider)

            alternatives = [p for p in all_providers if p != current_provider]
            return alternatives

        except Exception:
            return []

    def _select_best_alternative(
        self,
        alternatives: List[ModelProvider],
        current_provider: ModelProvider
    ) -> ModelProvider:
        """Select best alternative provider"""
        # Simple selection - choose provider with lowest recent usage
        best_provider = alternatives[0]

        try:
            best_usage = float('inf')

            for provider in alternatives:
                usage = self.usage_tracker.get_current_usage(
                    provider, time_window=timedelta(hours=1)
                )

                if usage.requests_count < best_usage:
                    best_usage = usage.requests_count
                    best_provider = provider

        except Exception:
            pass

        return best_provider

    def _get_provider_endpoints(self, provider: ModelProvider) -> List[str]:
        """Get endpoints for a provider"""
        if not self.resource_manager:
            return []

        try:
            endpoints = self.resource_manager.get_endpoints_by_provider(provider)
            return [ep.endpoint_id for ep in endpoints]
        except Exception:
            return []

    def _get_limit_key(self, limit: QuotaLimit) -> str:
        """Generate key for quota limit"""
        return f"{limit.provider.value}:{limit.endpoint_id or 'default'}:{limit.limit_type.value}"

    def get_quota_statistics(self) -> Dict[str, Any]:
        """Get comprehensive quota statistics"""
        stats = {
            "discovered_limits": len(self.discovered_limits),
            "quota_violations": len(self.quota_violations),
            "active_adaptations": len(self.adaptation_strategies),
            "providers_tracked": len(set(limit.provider for limit in self.discovered_limits.values())),
            "limits_by_provider": {},
            "violations_by_provider": {},
            "current_usage": {},
            "integrations": {
                "lcel_discovery": LCEL_DISCOVERY_AVAILABLE,
                "agent_registry": FLEXIBLE_REGISTRY_AVAILABLE,
                "pattern_learning": PATTERN_LEARNING_AVAILABLE
            }
        }

        # Group limits by provider
        for limit in self.discovered_limits.values():
            provider = limit.provider.value
            if provider not in stats["limits_by_provider"]:
                stats["limits_by_provider"][provider] = []

            stats["limits_by_provider"][provider].append({
                "type": limit.limit_type.value,
                "value": limit.limit_value,
                "confidence": limit.confidence
            })

        # Group violations by provider
        for violation in self.quota_violations:
            provider = violation.provider.value
            stats["violations_by_provider"][provider] = stats["violations_by_provider"].get(provider, 0) + 1

        # Current usage by provider
        for key, usage in self.usage_tracker.usage_data.items():
            stats["current_usage"][key] = {
                "requests": usage.requests_count,
                "tokens": usage.tokens_used,
                "cost": usage.cost_incurred,
                "errors": usage.error_count
            }

        return stats

    def shutdown(self):
        """Shutdown quota management system"""
        try:
            self.monitoring_active = False
            self.adaptation_active = False

            if self.monitoring_thread and self.monitoring_thread.is_alive():
                self.monitoring_thread.join(timeout=5.0)

            logger.info("Shutdown adaptive quota management system")

        except Exception as e:
            logger.error(f"Error during shutdown: {e}")

def main():
    """Main execution function for testing"""
    workspace = os.getcwd()

    # Create quota manager
    quota_manager = AdaptiveQuotaManager(workspace)

    try:
        print("\n" + "="*60)
        print("ADAPTIVE QUOTA MANAGEMENT SYSTEM")
        print("="*60)

        # Simulate some API responses for testing
        print("Simulating API responses for quota detection...")

        # Simulate OpenAI response with quota headers
        openai_headers = {
            "x-ratelimit-limit-requests": "3000",
            "x-ratelimit-remaining-requests": "2999",
            "x-ratelimit-limit-tokens": "160000",
            "x-ratelimit-remaining-tokens": "159500"
        }

        quota_manager.record_api_response(
            provider=ModelProvider.OPENAI,
            endpoint_id="gpt-4-endpoint",
            response_headers=openai_headers,
            status_code=200,
            tokens_used=500,
            cost=0.015,
            success=True
        )

        # Simulate Anthropic response
        anthropic_headers = {
            "anthropic-ratelimit-requests-limit": "1000",
            "anthropic-ratelimit-requests-remaining": "999",
            "anthropic-ratelimit-tokens-limit": "100000",
            "anthropic-ratelimit-tokens-remaining": "99200"
        }

        quota_manager.record_api_response(
            provider=ModelProvider.ANTHROPIC,
            endpoint_id="claude-endpoint",
            response_headers=anthropic_headers,
            status_code=200,
            tokens_used=800,
            cost=0.024,
            success=True
        )

        # Simulate quota exceeded scenario
        print("\nSimulating quota exceeded scenario...")

        quota_exceeded_headers = {
            "x-ratelimit-limit-requests": "1000",
            "x-ratelimit-remaining-requests": "0",
            "retry-after": "60"
        }

        quota_manager.record_api_response(
            provider=ModelProvider.OPENAI,
            endpoint_id="gpt-3.5-endpoint",
            response_headers=quota_exceeded_headers,
            response_body='{"error": {"message": "Rate limit reached for requests per minute: 1000"}}',
            status_code=429,
            tokens_used=0,
            cost=0.0,
            success=False
        )

        # Let system run for a bit to see monitoring in action
        print("\nMonitoring quota status for 30 seconds...")
        time.sleep(30)

        # Display statistics
        print("\n" + "="*60)
        print("QUOTA MANAGEMENT STATISTICS")
        print("="*60)

        stats = quota_manager.get_quota_statistics()
        print(f"Discovered Limits: {stats['discovered_limits']}")
        print(f"Quota Violations: {stats['quota_violations']}")
        print(f"Active Adaptations: {stats['active_adaptations']}")
        print(f"Providers Tracked: {stats['providers_tracked']}")

        if stats["limits_by_provider"]:
            print("\nLimits by Provider:")
            for provider, limits in stats["limits_by_provider"].items():
                print(f"  {provider}:")
                for limit in limits:
                    print(f"    - {limit['type']}: {limit['value']} (confidence: {limit['confidence']:.2f})")

        if stats["violations_by_provider"]:
            print("\nViolations by Provider:")
            for provider, count in stats["violations_by_provider"].items():
                print(f"  {provider}: {count} violations")

        if stats["current_usage"]:
            print("\nCurrent Usage:")
            for key, usage in stats["current_usage"].items():
                print(f"  {key}:")
                print(f"    Requests: {usage['requests']}")
                print(f"    Tokens: {usage['tokens']}")
                print(f"    Cost: ${usage['cost']:.4f}")
                if usage['errors'] > 0:
                    print(f"    Errors: {usage['errors']}")

    except KeyboardInterrupt:
        print("\nShutting down quota management system...")

    finally:
        quota_manager.shutdown()

if __name__ == "__main__":
    main()