#!/usr/bin/env python3
"""
Flexible Quota Management for Discovered Endpoints

Integrates with existing provider_manager.py to provide intelligent quota management
for discovered LCEL agents and their LLM endpoint requirements.
"""

import json
import os
import sys
import time
from typing import Dict, Any, List, Optional, Tuple, Set
from pathlib import Path
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from collections import defaultdict
from enum import Enum

# Add tools directory for provider manager access
sys.path.append(str(Path(__file__).parent.parent.parent / "tools"))

try:
    from provider_manager import ProviderManager
    PROVIDER_MANAGER_AVAILABLE = True
except ImportError:
    PROVIDER_MANAGER_AVAILABLE = False

# Import our agent registry
try:
    from flexible_agent_registry import FlexibleAgentRegistry
    AGENT_REGISTRY_AVAILABLE = True
except ImportError:
    AGENT_REGISTRY_AVAILABLE = False

class ProviderType(str, Enum):
    """LLM Provider types with different quota characteristics"""
    OPENAI = "openai"
    OPENROUTER = "openrouter"
    AZURE_OPENAI = "azure_openai"
    GEMINI = "gemini"
    HUGGINGFACE = "huggingface"
    XAI = "xai"
    NVIDIA = "nvidia"
    UNKNOWN = "unknown"

@dataclass
class QuotaLimits:
    """Quota limits for a provider"""
    requests_per_minute: Optional[int] = None
    requests_per_day: Optional[int] = None
    tokens_per_minute: Optional[int] = None
    tokens_per_day: Optional[int] = None
    concurrent_requests: Optional[int] = None
    cost_per_thousand_tokens: Optional[float] = None

@dataclass
class QuotaUsage:
    """Current quota usage tracking"""
    requests_used_minute: int = 0
    requests_used_day: int = 0
    tokens_used_minute: int = 0
    tokens_used_day: int = 0
    current_concurrent: int = 0
    cost_used_day: float = 0.0
    last_reset_minute: datetime = None
    last_reset_day: datetime = None

@dataclass
class AgentQuotaRequirement:
    """Agent's quota requirements"""
    agent_name: str
    estimated_tokens_per_request: int
    preferred_providers: List[str]
    fallback_providers: List[str]
    urgency: str  # 'low', 'medium', 'high'
    can_batch: bool = True
    max_concurrent: int = 1

class FlexibleQuotaManager:
    """
    Flexible quota management system that discovers available endpoints
    and manages quotas intelligently for discovered agents.
    """

    def __init__(self):
        self.provider_manager = None
        self.agent_registry = None
        self.quota_limits: Dict[str, QuotaLimits] = {}
        self.quota_usage: Dict[str, QuotaUsage] = {}
        self.agent_requirements: Dict[str, AgentQuotaRequirement] = {}
        self.provider_health: Dict[str, Dict[str, Any]] = {}

        # Initialize components if available
        if PROVIDER_MANAGER_AVAILABLE:
            self.provider_manager = ProviderManager()
            self.provider_manager.discover()

        if AGENT_REGISTRY_AVAILABLE:
            self.agent_registry = FlexibleAgentRegistry()

    def discover_quota_infrastructure(self, directory: str = ".") -> Dict[str, Any]:
        """Discover quota limits and agent requirements"""

        discovery_results = {
            "providers_discovered": 0,
            "agents_analyzed": 0,
            "quota_limits_inferred": 0,
            "requirements_mapped": 0
        }

        # Discover and analyze providers
        if self.provider_manager:
            providers = list(self.provider_manager.providers.keys())
            discovery_results["providers_discovered"] = len(providers)

            for provider_name in providers:
                self._infer_quota_limits(provider_name)
                self._initialize_quota_tracking(provider_name)
                self._assess_provider_health(provider_name)

        # Discover and analyze agent requirements
        if self.agent_registry:
            self.agent_registry.scan_directory(directory)
            discovery_results["agents_analyzed"] = len(self.agent_registry.agents)

            for agent in self.agent_registry.agents:
                requirements = self._infer_agent_requirements(agent)
                if requirements:
                    self.agent_requirements[agent["name"]] = requirements
                    discovery_results["requirements_mapped"] += 1

        discovery_results["quota_limits_inferred"] = len(self.quota_limits)

        print(f"📊 Quota infrastructure discovery completed:")
        for key, value in discovery_results.items():
            print(f"  {key}: {value}")

        return discovery_results

    def _infer_quota_limits(self, provider_name: str) -> None:
        """Infer quota limits for a provider based on type and environment"""

        provider_info = self.provider_manager.providers.get(provider_name, {})
        provider_type = provider_info.get("type", "unknown")

        # Default quota limits based on known provider characteristics
        quota_presets = {
            "openai": QuotaLimits(
                requests_per_minute=3500,
                tokens_per_minute=200000,
                concurrent_requests=10,
                cost_per_thousand_tokens=0.002
            ),
            "openrouter": QuotaLimits(
                requests_per_minute=1000,
                tokens_per_minute=100000,
                concurrent_requests=5,
                cost_per_thousand_tokens=0.001
            ),
            "gemini": QuotaLimits(
                requests_per_minute=1500,
                tokens_per_minute=75000,
                concurrent_requests=8,
                cost_per_thousand_tokens=0.0005
            ),
            "huggingface": QuotaLimits(
                requests_per_minute=500,
                tokens_per_minute=50000,
                concurrent_requests=3,
                cost_per_thousand_tokens=0.0001
            ),
            "azure_openai": QuotaLimits(
                requests_per_minute=2000,
                tokens_per_minute=150000,
                concurrent_requests=8,
                cost_per_thousand_tokens=0.002
            ),
            "xai": QuotaLimits(
                requests_per_minute=1000,
                tokens_per_minute=80000,
                concurrent_requests=5,
                cost_per_thousand_tokens=0.001
            ),
            "nvidia": QuotaLimits(
                requests_per_minute=800,
                tokens_per_minute=60000,
                concurrent_requests=4,
                cost_per_thousand_tokens=0.0008
            )
        }

        # Use preset or default limits
        if provider_type in quota_presets:
            self.quota_limits[provider_name] = quota_presets[provider_type]
        else:
            # Conservative defaults for unknown providers
            self.quota_limits[provider_name] = QuotaLimits(
                requests_per_minute=100,
                tokens_per_minute=10000,
                concurrent_requests=2,
                cost_per_thousand_tokens=0.01
            )

        # Check for environment-based overrides
        env_prefix = f"{provider_name.upper()}_"
        if os.getenv(f"{env_prefix}RPM"):
            self.quota_limits[provider_name].requests_per_minute = int(os.getenv(f"{env_prefix}RPM"))
        if os.getenv(f"{env_prefix}TPM"):
            self.quota_limits[provider_name].tokens_per_minute = int(os.getenv(f"{env_prefix}TPM"))

    def _initialize_quota_tracking(self, provider_name: str) -> None:
        """Initialize quota usage tracking for a provider"""
        now = datetime.now()
        self.quota_usage[provider_name] = QuotaUsage(
            last_reset_minute=now,
            last_reset_day=now
        )

    def _assess_provider_health(self, provider_name: str) -> None:
        """Assess provider health and availability"""
        provider_info = self.provider_manager.providers.get(provider_name, {})

        health_score = 1.0
        status_issues = []

        # Check API key availability
        env_var = provider_info.get("meta", {}).get("env_var")
        if env_var and not os.getenv(env_var):
            health_score *= 0.3
            status_issues.append("api_key_missing")

        # Check last seen timestamp
        last_seen = provider_info.get("last_seen", 0)
        hours_since_seen = (time.time() - last_seen) / 3600
        if hours_since_seen > 24:
            health_score *= 0.7
            status_issues.append("not_recently_verified")

        # Check provider type recognition
        if provider_info.get("type") == "unknown":
            health_score *= 0.8
            status_issues.append("unknown_type")

        self.provider_health[provider_name] = {
            "health_score": health_score,
            "status": "healthy" if health_score > 0.7 else "degraded" if health_score > 0.3 else "unhealthy",
            "issues": status_issues,
            "last_assessed": datetime.now().isoformat()
        }

    def _infer_agent_requirements(self, agent_info: Dict[str, Any]) -> Optional[AgentQuotaRequirement]:
        """Infer quota requirements for an agent based on its capabilities"""

        agent_name = agent_info["name"]
        capabilities = agent_info.get("capabilities", [])
        agent_type = agent_info.get("type", "unknown")

        # Estimate token requirements based on agent capabilities
        base_tokens = 1000  # Base token estimate

        capability_multipliers = {
            "analyze": 1.5,
            "template": 2.0,
            "consensus": 0.8,  # Lower per-request, but might need multiple requests
            "generate": 3.0,
            "trace": 1.2,
            "parse": 1.3,
            "emit": 2.5,
            "validate": 1.1
        }

        token_multiplier = 1.0
        for capability in capabilities:
            if capability in capability_multipliers:
                token_multiplier *= capability_multipliers[capability]

        estimated_tokens = int(base_tokens * token_multiplier)

        # Determine preferred providers based on agent characteristics
        preferred_providers = []
        fallback_providers = []

        complexity_score = agent_info.get("complexity_score", 0.5)
        is_tool = agent_info.get("is_tool", False)

        if complexity_score > 0.7:
            # High complexity agents prefer powerful providers
            preferred_providers = ["openai", "azure_openai", "gemini"]
            fallback_providers = ["openrouter", "xai"]
        elif complexity_score > 0.4:
            # Medium complexity agents can use mid-tier providers
            preferred_providers = ["openrouter", "gemini", "openai"]
            fallback_providers = ["xai", "nvidia"]
        else:
            # Simple agents can use any provider
            preferred_providers = ["openrouter", "huggingface", "xai"]
            fallback_providers = ["nvidia", "openai"]

        # Adjust urgency based on agent type
        urgency = "medium"
        if "consensus" in capabilities or "orchestrate" in capabilities:
            urgency = "high"
        elif "validate" in capabilities or "trace" in capabilities:
            urgency = "low"

        # Determine if agent can batch requests
        can_batch = not ("consensus" in capabilities or urgency == "high")

        # Concurrent request limits
        max_concurrent = 3 if complexity_score > 0.6 else 1

        return AgentQuotaRequirement(
            agent_name=agent_name,
            estimated_tokens_per_request=estimated_tokens,
            preferred_providers=preferred_providers,
            fallback_providers=fallback_providers,
            urgency=urgency,
            can_batch=can_batch,
            max_concurrent=max_concurrent
        )

    def select_optimal_provider(self, agent_name: str, context: Dict[str, Any] = None) -> Tuple[str, float]:
        """Select optimal provider for an agent based on current quota status"""

        if agent_name not in self.agent_requirements:
            # Default to first healthy provider
            return self._select_fallback_provider()

        requirements = self.agent_requirements[agent_name]
        context = context or {}

        # Score all providers
        provider_scores = {}

        all_providers = requirements.preferred_providers + requirements.fallback_providers
        for provider_name in all_providers:
            if provider_name not in self.quota_limits:
                continue

            score = self._calculate_provider_score(provider_name, requirements, context)
            if score > 0:
                provider_scores[provider_name] = score

        if not provider_scores:
            return self._select_fallback_provider()

        # Select highest scoring provider
        best_provider = max(provider_scores.items(), key=lambda x: x[1])
        return best_provider[0], best_provider[1]

    def _calculate_provider_score(self, provider_name: str, requirements: AgentQuotaRequirement,
                                 context: Dict[str, Any]) -> float:
        """Calculate score for a provider based on quota availability and suitability"""

        score = 0.0

        # Base score from provider health
        health = self.provider_health.get(provider_name, {})
        health_score = health.get("health_score", 0.5)
        score += health_score * 0.4

        # Provider preference bonus
        if provider_name in requirements.preferred_providers:
            score += 0.3
        elif provider_name in requirements.fallback_providers:
            score += 0.1

        # Quota availability score
        quota_score = self._calculate_quota_availability(provider_name, requirements)
        score += quota_score * 0.3

        return score

    def _calculate_quota_availability(self, provider_name: str, requirements: AgentQuotaRequirement) -> float:
        """Calculate how much quota is available for a provider"""

        limits = self.quota_limits.get(provider_name)
        usage = self.quota_usage.get(provider_name)

        if not limits or not usage:
            return 0.5  # Neutral score if data unavailable

        # Update usage counters if needed
        self._reset_usage_counters(provider_name)

        availability_scores = []

        # Check requests per minute availability
        if limits.requests_per_minute:
            rpm_available = (limits.requests_per_minute - usage.requests_used_minute) / limits.requests_per_minute
            availability_scores.append(max(0.0, rpm_available))

        # Check tokens per minute availability
        if limits.tokens_per_minute:
            tpm_needed = requirements.estimated_tokens_per_request
            tpm_available = (limits.tokens_per_minute - usage.tokens_used_minute) / limits.tokens_per_minute
            if tpm_needed <= (limits.tokens_per_minute - usage.tokens_used_minute):
                availability_scores.append(max(0.0, tpm_available))
            else:
                availability_scores.append(0.0)  # Not enough tokens available

        # Check concurrent request availability
        if limits.concurrent_requests:
            concurrent_available = (limits.concurrent_requests - usage.current_concurrent) / limits.concurrent_requests
            availability_scores.append(max(0.0, concurrent_available))

        return min(availability_scores) if availability_scores else 0.5

    def _reset_usage_counters(self, provider_name: str) -> None:
        """Reset usage counters if time windows have elapsed"""
        usage = self.quota_usage[provider_name]
        now = datetime.now()

        # Reset minute counters
        if usage.last_reset_minute and (now - usage.last_reset_minute).total_seconds() >= 60:
            usage.requests_used_minute = 0
            usage.tokens_used_minute = 0
            usage.last_reset_minute = now

        # Reset day counters
        if usage.last_reset_day and (now - usage.last_reset_day).total_seconds() >= 86400:
            usage.requests_used_day = 0
            usage.tokens_used_day = 0
            usage.cost_used_day = 0.0
            usage.last_reset_day = now

    def _select_fallback_provider(self) -> Tuple[str, float]:
        """Select a fallback provider when no optimal choice is available"""
        if not self.provider_health:
            return "openai", 0.5  # Ultimate fallback

        # Select healthiest provider
        best_provider = max(self.provider_health.items(),
                          key=lambda x: x[1].get("health_score", 0))
        return best_provider[0], best_provider[1].get("health_score", 0.5)

    def record_usage(self, provider_name: str, agent_name: str,
                    tokens_used: int, success: bool) -> None:
        """Record quota usage for a provider"""

        if provider_name not in self.quota_usage:
            self._initialize_quota_tracking(provider_name)

        usage = self.quota_usage[provider_name]
        limits = self.quota_limits.get(provider_name)

        # Update counters
        usage.requests_used_minute += 1
        usage.requests_used_day += 1
        usage.tokens_used_minute += tokens_used
        usage.tokens_used_day += tokens_used

        # Update cost tracking
        if limits and limits.cost_per_thousand_tokens:
            cost = (tokens_used / 1000.0) * limits.cost_per_thousand_tokens
            usage.cost_used_day += cost

        # Update provider health based on success
        if provider_name in self.provider_health:
            health = self.provider_health[provider_name]
            current_score = health.get("health_score", 1.0)

            if success:
                # Slight health improvement on success
                health["health_score"] = min(1.0, current_score + 0.01)
            else:
                # Health degradation on failure
                health["health_score"] = max(0.0, current_score - 0.05)

    def get_quota_status(self) -> Dict[str, Any]:
        """Get current quota status across all providers"""

        status = {
            "providers": {},
            "total_cost_today": 0.0,
            "healthiest_provider": None,
            "quota_warnings": []
        }

        healthiest_score = 0.0
        total_cost = 0.0

        for provider_name in self.quota_limits.keys():
            self._reset_usage_counters(provider_name)

            limits = self.quota_limits[provider_name]
            usage = self.quota_usage[provider_name]
            health = self.provider_health.get(provider_name, {})

            provider_status = {
                "health_score": health.get("health_score", 0.5),
                "requests_remaining_minute": limits.requests_per_minute - usage.requests_used_minute if limits.requests_per_minute else None,
                "tokens_remaining_minute": limits.tokens_per_minute - usage.tokens_used_minute if limits.tokens_per_minute else None,
                "concurrent_available": limits.concurrent_requests - usage.current_concurrent if limits.concurrent_requests else None,
                "cost_used_today": usage.cost_used_day,
                "status": health.get("status", "unknown")
            }

            status["providers"][provider_name] = provider_status
            total_cost += usage.cost_used_day

            # Track healthiest provider
            health_score = health.get("health_score", 0.0)
            if health_score > healthiest_score:
                healthiest_score = health_score
                status["healthiest_provider"] = provider_name

            # Generate warnings
            if limits.requests_per_minute and usage.requests_used_minute / limits.requests_per_minute > 0.8:
                status["quota_warnings"].append(f"{provider_name}: approaching request limit")

            if limits.tokens_per_minute and usage.tokens_used_minute / limits.tokens_per_minute > 0.8:
                status["quota_warnings"].append(f"{provider_name}: approaching token limit")

        status["total_cost_today"] = total_cost
        return status

    def export_quota_configuration(self, filepath: str) -> None:
        """Export complete quota configuration"""
        config_data = {
            "quota_limits": {k: asdict(v) for k, v in self.quota_limits.items()},
            "quota_usage": {k: asdict(v) for k, v in self.quota_usage.items()},
            "agent_requirements": {k: asdict(v) for k, v in self.agent_requirements.items()},
            "provider_health": self.provider_health,
            "export_timestamp": datetime.now().isoformat(),
            "system_version": "flexible_quota_manager_v1"
        }

        with open(filepath, 'w') as f:
            json.dump(config_data, f, indent=2, default=str)

def main():
    """Demonstrate flexible quota management system"""

    print("🚀 Initializing Flexible Quota Management System...")
    quota_manager = FlexibleQuotaManager()

    # Discover infrastructure
    print("\n🔍 Discovering quota infrastructure...")
    discovery = quota_manager.discover_quota_infrastructure(".")

    # Show quota status
    print("\n📊 Current quota status:")
    status = quota_manager.get_quota_status()

    for provider, info in status["providers"].items():
        print(f"  {provider}:")
        print(f"    Health: {info['health_score']:.2f} ({info['status']})")
        print(f"    Requests remaining (minute): {info['requests_remaining_minute']}")
        print(f"    Tokens remaining (minute): {info['tokens_remaining_minute']}")
        print(f"    Cost today: ${info['cost_used_today']:.4f}")

    print(f"\nHealthiest provider: {status['healthiest_provider']}")
    print(f"Total cost today: ${status['total_cost_today']:.4f}")

    if status["quota_warnings"]:
        print(f"⚠️  Quota warnings:")
        for warning in status["quota_warnings"]:
            print(f"    {warning}")

    # Test agent provider selection
    print("\n🎯 Testing agent provider selection...")
    if quota_manager.agent_requirements:
        for agent_name in list(quota_manager.agent_requirements.keys())[:3]:
            provider, confidence = quota_manager.select_optimal_provider(agent_name)
            print(f"  {agent_name} -> {provider} (confidence: {confidence:.2f})")

    # Export configuration
    quota_manager.export_quota_configuration("quota_configuration.json")
    print(f"\n💾 Quota configuration exported to quota_configuration.json")

if __name__ == "__main__":
    main()
