"""
QuotaManager for multi-LLM provider handling.

This module manages quota across multiple LLM providers with intelligent
selection strategies that prioritize free models like DeepSeek v3.1 and Qwen-3-Max
when available. It implements quota-aware rotation strategies, fallback mechanisms,
and comprehensive monitoring of provider usage statistics.

Key Features:
- Free model prioritization (DeepSeek v3.1, Qwen-3-Max)
- Quota-aware rotation strategies
- Automatic quota reset handling
- Fallback mechanisms for failed providers
- Detailed usage statistics and reporting
"""
import asyncio
import time
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass, field
from enum import Enum
import random
import json
from datetime import datetime

from langchain.chat_models import ChatOpenAI, ChatAnthropic
from langchain.llms import OpenAI

from ..config.logging import get_logger
from ..config.settings import get_settings


class ProviderStatus(str, Enum):
    """Provider availability status."""
    AVAILABLE = "available"
    QUOTA_EXCEEDED = "quota_exceeded"
    ERROR = "error"
    DISABLED = "disabled"


@dataclass
class ProviderStats:
    """Statistics for a provider."""
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    last_request_time: float = 0
    last_error_time: float = 0
    last_error: Optional[str] = None
    quota_reset_time: Optional[float] = None
    requests_per_minute: int = 0
    requests_per_hour: int = 0
    success_rate: float = 0.0


@dataclass
class LLMProvider:
    """Configuration for an LLM provider."""
    name: str
    provider_type: str  # "openai", "anthropic", "nvidia", etc.
    api_key: Optional[str]
    model: str
    max_tokens: int = 4000
    temperature: float = 0.3
    timeout: float = 30.0
    priority: int = 1  # Higher priority = preferred
    status: ProviderStatus = ProviderStatus.AVAILABLE
    stats: ProviderStats = field(default_factory=ProviderStats)
    rate_limit_per_minute: int = 60
    rate_limit_per_hour: int = 3600
    is_free: bool = False  # Indicates if this is a free model
    quota_reset_interval: int = 86400  # Default 24 hours in seconds


class QuotaManager:
    """
    Manages quota across multiple LLM providers with intelligent selection strategies.
    
    This class implements several strategies for maximizing quota utilization:
    1. Free model prioritization - Prefers free models like DeepSeek v3.1 and Qwen-3-Max
    2. Quota-aware rotation - Distributes requests across providers while respecting rate limits
    3. Automatic quota reset handling - Automatically resets providers when quota reset time passes
    4. Fallback mechanisms - Provides alternative providers when preferred ones fail
    5. Detailed monitoring - Tracks and reports provider usage statistics
    
    The QuotaManager automatically initializes providers based on available API keys
    in the settings and supports both priority-based and round-robin selection strategies.
    """

    def __init__(self, settings=None):
        self.settings = settings or get_settings()
        self.logger = get_logger("lcel_mcp_iterator.lcel.quota")

        # Provider configuration
        self.providers: Dict[str, LLMProvider] = {}
        self.current_provider_index = 0
        self.fallback_enabled = self.settings.llm.fallback_enabled
        self.quota_rotation = self.settings.llm.quota_rotation

        # Rate limiting
        self._request_times: Dict[str, List[float]] = {}
        self._lock = asyncio.Lock()

        # Quota optimization settings
        self.free_model_preference = getattr(self.settings.llm, 'free_model_preference', True)
        self.quota_aware_rotation = getattr(self.settings.llm, 'quota_aware_rotation', True)

        # Initialize providers
        self._initialize_providers()

    def _initialize_providers(self) -> None:
        """Initialize available LLM providers."""
        # OpenAI providers
        if self.settings.llm.openai_api_key:
            self.providers["openai_gpt4"] = LLMProvider(
                name="openai_gpt4",
                provider_type="openai",
                api_key=self.settings.llm.openai_api_key,
                model="gpt-4",
                max_tokens=4000,
                temperature=0.3,
                priority=3,
                rate_limit_per_minute=40,
                rate_limit_per_hour=2000,
            )

            self.providers["openai_gpt35"] = LLMProvider(
                name="openai_gpt35",
                provider_type="openai",
                api_key=self.settings.llm.openai_api_key,
                model="gpt-3.5-turbo",
                max_tokens=4000,
                temperature=0.3,
                priority=2,
                rate_limit_per_minute=60,
                rate_limit_per_hour=3600,
            )

        # Anthropic providers
        if self.settings.llm.anthropic_api_key:
            self.providers["anthropic_claude"] = LLMProvider(
                name="anthropic_claude",
                provider_type="anthropic",
                api_key=self.settings.llm.anthropic_api_key,
                model="claude-3-opus-20240229",
                max_tokens=4000,
                temperature=0.3,
                priority=3,
                rate_limit_per_minute=30,
                rate_limit_per_hour=1000,
            )

        # NVIDIA NIM providers
        if self.settings.llm.nvidia_api_key:
            self.providers["nvidia_llama"] = LLMProvider(
                name="nvidia_llama",
                provider_type="nvidia",
                api_key=self.settings.llm.nvidia_api_key,
                model="nvidia/llama3-70b-instruct",
                max_tokens=4000,
                temperature=0.3,
                priority=2,
                rate_limit_per_minute=30,
                rate_limit_per_hour=1000,
            )

        # OpenRouter providers
        if self.settings.llm.openrouter_api_key:
            # Free models with higher priority
            self.providers["deepseek_v3_1_free"] = LLMProvider(
                name="deepseek_v3_1_free",
                provider_type="openrouter",
                api_key=self.settings.llm.openrouter_api_key,
                model="deepseek/deepseek-chat-v3.1:free",
                max_tokens=163840,  # Large context window
                temperature=0.3,
                priority=5,  # Higher priority for free models
                rate_limit_per_minute=60,
                rate_limit_per_hour=3600,
                is_free=True,
            )
            
            self.providers["qwen3_max_free"] = LLMProvider(
                name="qwen3_max_free",
                provider_type="openrouter",
                api_key=self.settings.llm.openrouter_api_key,
                model="qwen/qwen-3-max:free",
                max_tokens=32768,
                temperature=0.3,
                priority=5,  # Higher priority for free models
                rate_limit_per_minute=60,
                rate_limit_per_hour=3600,
                is_free=True,
            )
            
            self.providers["openrouter_auto"] = LLMProvider(
                name="openrouter_auto",
                provider_type="openrouter",
                api_key=self.settings.llm.openrouter_api_key,
                model="openrouter/auto",
                max_tokens=4000,
                temperature=0.3,
                priority=1,
                rate_limit_per_minute=60,
                rate_limit_per_hour=3600,
            )

        # Sort providers by priority (higher first)
        sorted_providers = sorted(
            self.providers.items(),
            key=lambda x: (-x[1].priority, x[0])
        )
        self.providers = dict(sorted_providers)

        available_count = len([p for p in self.providers.values() if p.status == ProviderStatus.AVAILABLE])
        self.logger.info(
            "Initialized LLM providers",
            total_providers=len(self.providers),
            available_providers=available_count,
            provider_names=list(self.providers.keys())
        )

    async def get_available_provider(self, prefer_provider: Optional[str] = None) -> Optional[LLMProvider]:
        """Get an available provider, preferring the specified one if available."""
        async with self._lock:
            # If specific provider requested and available
            if prefer_provider and prefer_provider in self.providers:
                provider = self.providers[prefer_provider]
                if await self._is_provider_available(provider):
                    return provider

            # Find best available provider
            available_providers = []
            free_providers = []
            
            for provider in self.providers.values():
                if await self._is_provider_available(provider):
                    available_providers.append(provider)
                    if provider.is_free:
                        free_providers.append(provider)

            if not available_providers:
                self.logger.warning("No LLM providers available")
                return None

            # Selection strategy
            if self.quota_rotation and self.quota_aware_rotation:
                # Round-robin with rate limit consideration
                return self._select_round_robin(available_providers)
            else:
                # Priority-based selection with free model preference
                # If we have free providers available, prioritize them
                if free_providers and self.free_model_preference:
                    return max(free_providers, key=lambda p: p.priority)
                else:
                    # Fallback to general priority-based selection
                    return max(available_providers, key=lambda p: p.priority)

    def _select_round_robin(self, providers: List[LLMProvider]) -> LLMProvider:
        """Select provider using round-robin strategy with quota awareness."""
        if not providers:
            raise ValueError("No providers available for round-robin selection")
            
        # Filter out providers that are near their rate limits
        available_providers = []
        free_providers = []
        
        current_time = time.time()
        for provider in providers:
            provider_name = provider.name
            if provider_name not in self._request_times:
                self._request_times[provider_name] = []
                
            request_times = self._request_times[provider_name]
            
            # Check if provider is near rate limits (using 90% of limit as threshold)
            minute_cutoff = current_time - 60
            recent_requests = [t for t in request_times if t > minute_cutoff]
            if len(recent_requests) < (provider.rate_limit_per_minute * 0.9):
                available_providers.append(provider)
                if provider.is_free:
                    free_providers.append(provider)
        
        # If we have free providers not near their limits, prioritize them
        if free_providers:
            # Use round-robin among free providers
            if self.current_provider_index >= len(free_providers):
                self.current_provider_index = 0
                
            provider = free_providers[self.current_provider_index]
            self.current_provider_index = (self.current_provider_index + 1) % len(free_providers)
            return provider
        elif available_providers:
            # Use round-robin among all available providers
            if self.current_provider_index >= len(available_providers):
                self.current_provider_index = 0
                
            provider = available_providers[self.current_provider_index]
            self.current_provider_index = (self.current_provider_index + 1) % len(available_providers)
            return provider
        else:
            # Fallback to simple round-robin if all providers are near limits
            if self.current_provider_index >= len(providers):
                self.current_provider_index = 0
                
            provider = providers[self.current_provider_index]
            self.current_provider_index = (self.current_provider_index + 1) % len(providers)
            return provider

    async def _is_provider_available(self, provider: LLMProvider) -> bool:
        """Check if provider is available considering rate limits and status."""
        if provider.status != ProviderStatus.AVAILABLE:
            # Check if provider is quota exceeded but reset time has passed
            if provider.status == ProviderStatus.QUOTA_EXCEEDED and provider.stats.quota_reset_time:
                current_time = time.time()
                if current_time >= provider.stats.quota_reset_time:
                    # Reset provider status as quota reset time has passed
                    provider.status = ProviderStatus.AVAILABLE
                    provider.stats.quota_reset_time = None
                    self.logger.info("Provider quota reset", provider=provider.name)
                    # Continue with availability check
                else:
                    return False

        # Check rate limits
        current_time = time.time()
        provider_name = provider.name

        if provider_name not in self._request_times:
            self._request_times[provider_name] = []

        request_times = self._request_times[provider_name]

        # Remove old requests (older than 1 hour)
        cutoff_time = current_time - 3600
        request_times[:] = [t for t in request_times if t > cutoff_time]

        # Check hourly limit
        if len(request_times) >= provider.rate_limit_per_hour:
            self.logger.debug(
                "Provider at hourly rate limit",
                provider=provider_name,
                requests_this_hour=len(request_times),
                limit=provider.rate_limit_per_hour
            )
            return False

        # Check minute limit
        minute_cutoff = current_time - 60
        recent_requests = [t for t in request_times if t > minute_cutoff]
        if len(recent_requests) >= provider.rate_limit_per_minute:
            self.logger.debug(
                "Provider at minute rate limit",
                provider=provider_name,
                requests_this_minute=len(recent_requests),
                limit=provider.rate_limit_per_minute
            )
            return False

        return True

    async def record_request(self, provider_name: str, success: bool, error: Optional[str] = None) -> None:
        """Record a request for rate limiting and statistics."""
        async with self._lock:
            current_time = time.time()

            if provider_name not in self._request_times:
                self._request_times[provider_name] = []

            self._request_times[provider_name].append(current_time)

            # Update provider stats
            if provider_name in self.providers:
                provider = self.providers[provider_name]
                provider.stats.total_requests += 1
                provider.stats.last_request_time = current_time

                if success:
                    provider.stats.successful_requests += 1
                    # Reset status if it was in error
                    if provider.status == ProviderStatus.ERROR:
                        provider.status = ProviderStatus.AVAILABLE
                        self.logger.info("Provider recovered from error", provider=provider_name)
                else:
                    provider.stats.failed_requests += 1
                    provider.stats.last_error_time = current_time
                    provider.stats.last_error = error

                    # Handle quota exceeded errors
                    if error and "quota" in error.lower():
                        provider.status = ProviderStatus.QUOTA_EXCEEDED
                        # Use provider-specific quota reset interval or default to 24 hours
                        reset_interval = getattr(provider, 'quota_reset_interval', 86400)
                        provider.stats.quota_reset_time = current_time + reset_interval
                        self.logger.warning(
                            "Provider quota exceeded",
                            provider=provider_name,
                            estimated_reset=provider.stats.quota_reset_time,
                            reset_interval=reset_interval
                        )

                    # Handle other errors
                    elif not success:
                        # If multiple consecutive failures, mark as error
                        failure_rate = provider.stats.failed_requests / max(1, provider.stats.total_requests)
                        if failure_rate > 0.5 and provider.stats.total_requests >= 3:
                            provider.status = ProviderStatus.ERROR
                            self.logger.warning(
                                "Provider marked as error due to high failure rate",
                                provider=provider_name,
                                failure_rate=failure_rate
                            )
                
                # Update success rate
                if provider.stats.total_requests > 0:
                    provider.stats.success_rate = provider.stats.successful_requests / provider.stats.total_requests
                    
                # Update request rates
                if provider_name in self._request_times:
                    request_times = self._request_times[provider_name]
                    # Requests in the last minute
                    minute_cutoff = current_time - 60
                    provider.stats.requests_per_minute = len([t for t in request_times if t > minute_cutoff])
                    
                    # Requests in the last hour
                    hour_cutoff = current_time - 3600
                    provider.stats.requests_per_hour = len([t for t in request_times if t > hour_cutoff])

    async def get_fallback_provider(self, failed_provider: LLMProvider) -> Optional[LLMProvider]:
        """Get a fallback provider when the preferred provider fails."""
        async with self._lock:
            # If fallback is disabled, return None
            if not self.fallback_enabled:
                return None

            # Get all available providers except the failed one
            available_providers = []
            free_providers = []
            
            for provider in self.providers.values():
                # Skip the failed provider
                if provider.name == failed_provider.name:
                    continue
                    
                # Check if provider is available
                if await self._is_provider_available(provider):
                    available_providers.append(provider)
                    if provider.is_free:
                        free_providers.append(provider)

            # Selection strategy for fallback
            if free_providers:
                # Prefer free providers for fallback
                return max(free_providers, key=lambda p: p.priority)
            elif available_providers:
                # Use any available provider
                return max(available_providers, key=lambda p: p.priority)
            else:
                # No fallback available
                return None

    async def create_llm(self, provider: LLMProvider, **kwargs) -> Any:
        """Create LangChain LLM instance for the provider."""
        params = {
            "temperature": kwargs.get("temperature", provider.temperature),
            "max_tokens": kwargs.get("max_tokens", provider.max_tokens),
            "request_timeout": kwargs.get("timeout", provider.timeout),
        }

        if provider.provider_type == "openai":
            return ChatOpenAI(
                openai_api_key=provider.api_key,
                model_name=provider.model,
                **params
            )
        elif provider.provider_type == "anthropic":
            return ChatAnthropic(
                anthropic_api_key=provider.api_key,
                model=provider.model,
                **params
            )
        elif provider.provider_type == "nvidia":
            # NVIDIA uses OpenAI-compatible interface
            return ChatOpenAI(
                openai_api_key=provider.api_key,
                openai_api_base="https://integrate.api.nvidia.com/v1",
                model_name=provider.model,
                **params
            )
        elif provider.provider_type == "openrouter":
            return ChatOpenAI(
                openai_api_key=provider.api_key,
                openai_api_base="https://openrouter.ai/api/v1",
                model_name=provider.model,
                **params
            )
        else:
            raise ValueError(f"Unsupported provider type: {provider.provider_type}")

    def get_provider_stats(self) -> Dict[str, Dict[str, Any]]:
        """Get statistics for all providers."""
        stats = {}
        current_time = time.time()
        
        for name, provider in self.providers.items():
            # Calculate additional metrics
            success_rate = (
                provider.stats.successful_requests / max(1, provider.stats.total_requests)
            )
            
            # Calculate requests per minute and per hour
            requests_last_minute = 0
            requests_last_hour = 0
            
            if name in self._request_times:
                request_times = self._request_times[name]
                # Requests in the last minute
                minute_cutoff = current_time - 60
                requests_last_minute = len([t for t in request_times if t > minute_cutoff])
                
                # Requests in the last hour
                hour_cutoff = current_time - 3600
                requests_last_hour = len([t for t in request_times if t > hour_cutoff])
            
            stats[name] = {
                "status": provider.status,
                "priority": provider.priority,
                "model": provider.model,
                "is_free": provider.is_free,
                "total_requests": provider.stats.total_requests,
                "successful_requests": provider.stats.successful_requests,
                "failed_requests": provider.stats.failed_requests,
                "success_rate": success_rate,
                "requests_per_minute": requests_last_minute,
                "requests_per_hour": requests_last_hour,
                "last_request_time": provider.stats.last_request_time,
                "last_error": provider.stats.last_error,
                "rate_limit_per_minute": provider.rate_limit_per_minute,
                "rate_limit_per_hour": provider.rate_limit_per_hour,
                "quota_reset_time": provider.stats.quota_reset_time,
            }
        return stats

    def get_quota_utilization_report(self) -> Dict[str, Any]:
        """Generate a detailed quota utilization report."""
        report = {
            "timestamp": time.time(),
            "providers": {},
            "summary": {}
        }
        
        total_requests = 0
        total_success = 0
        free_model_requests = 0
        free_model_success = 0
        
        for name, provider in self.providers.items():
            # Calculate utilization percentages
            minute_utilization = (provider.stats.requests_per_minute / provider.rate_limit_per_minute) * 100 if provider.rate_limit_per_minute > 0 else 0
            hour_utilization = (provider.stats.requests_per_hour / provider.rate_limit_per_hour) * 100 if provider.rate_limit_per_hour > 0 else 0
            
            report["providers"][name] = {
                "model": provider.model,
                "is_free": provider.is_free,
                "status": provider.status,
                "total_requests": provider.stats.total_requests,
                "success_rate": provider.stats.success_rate,
                "minute_utilization_percent": minute_utilization,
                "hour_utilization_percent": hour_utilization,
                "rate_limit_per_minute": provider.rate_limit_per_minute,
                "rate_limit_per_hour": provider.rate_limit_per_hour,
            }
            
            # Update totals
            total_requests += provider.stats.total_requests
            total_success += provider.stats.successful_requests
            
            if provider.is_free:
                free_model_requests += provider.stats.total_requests
                free_model_success += provider.stats.successful_requests
        
        # Summary statistics
        report["summary"] = {
            "total_requests": total_requests,
            "total_success_rate": (total_success / max(1, total_requests)) * 100,
            "free_model_requests": free_model_requests,
            "free_model_success_rate": (free_model_success / max(1, free_model_requests)) * 100 if free_model_requests > 0 else 0,
            "free_model_request_percentage": (free_model_requests / max(1, total_requests)) * 100 if total_requests > 0 else 0,
        }
        
        return report

    async def reset_provider_status(self, provider_name: str) -> None:
        """Reset provider status to available."""
        async with self._lock:
            if provider_name in self.providers:
                provider = self.providers[provider_name]
                provider.status = ProviderStatus.AVAILABLE
                provider.stats.quota_reset_time = None  # Clear quota reset time
                self.logger.info("Provider status reset", provider=provider_name)

    async def reset_all_quota_exceeded_providers(self) -> None:
        """Reset all providers that are marked as quota exceeded if their reset time has passed."""
        async with self._lock:
            current_time = time.time()
            reset_count = 0
            
            for provider in self.providers.values():
                if (provider.status == ProviderStatus.QUOTA_EXCEEDED and 
                    provider.stats.quota_reset_time and 
                    current_time >= provider.stats.quota_reset_time):
                    provider.status = ProviderStatus.AVAILABLE
                    provider.stats.quota_reset_time = None
                    reset_count += 1
                    self.logger.info("Provider quota automatically reset", provider=provider.name)
                    
            if reset_count > 0:
                self.logger.info(f"Reset {reset_count} providers whose quota reset time had passed")

    def export_provider_stats(self, filepath: str) -> None:
        """Export provider statistics to a JSON file."""
        stats = self.get_provider_stats()
        report = self.get_quota_utilization_report()
        
        export_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "provider_stats": stats,
            "quota_report": report
        }
        
        try:
            with open(filepath, 'w') as f:
                json.dump(export_data, f, indent=2)
            self.logger.info(f"Provider statistics exported to {filepath}")
        except Exception as e:
            self.logger.error(f"Failed to export provider statistics: {e}")

    async def disable_provider(self, provider_name: str) -> None:
        """Disable a specific provider."""
        async with self._lock:
            if provider_name in self.providers:
                self.providers[provider_name].status = ProviderStatus.DISABLED
                self.logger.info("Provider disabled", provider=provider_name)
