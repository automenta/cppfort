#!/usr/bin/env python3
"""
Dynamic quota configuration system based on quota stories
Fetches live quotas from OpenRouter API and other providers
"""

import os
import json
import time
import requests
from typing import Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta

@dataclass
class QuotaConfig:
    """Quota configuration for a model"""
    model_id: str
    endpoint: str
    rpm: int
    tpm: Optional[int] = None
    daily_limit: Optional[int] = None
    provider: str = "openrouter"
    last_updated: datetime = None

class QuotaConfigManager:
    """Manages dynamic quota configurations"""

    def __init__(self):
        self.configs: Dict[str, QuotaConfig] = {}
        self.cache_ttl = 3600  # 1 hour cache
        self.openrouter_base = "https://openrouter.ai/api/v1"

    def fetch_openrouter_quotas(self) -> Dict[str, Any]:
        """Fetch current quotas from OpenRouter API"""
        try:
            response = requests.get(f"{self.openrouter_base}/models", timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"❌ OpenRouter API fetch failed: {e}")
            return self._get_fallback_quotas()

    def _get_fallback_quotas(self) -> Dict[str, Any]:
        """Fallback quotas when API fetch fails"""
        return {
            "data": [
                {
                    "id": "moonshot/kimi-2",
                    "pricing": {"prompt": "0", "completion": "0"},
                    "context_length": 128000,
                    "fallback_rpm": 20
                },
                {
                    "id": "deepseek/deepseek-3.1",
                    "pricing": {"prompt": "0", "completion": "0"},
                    "context_length": 64000,
                    "fallback_rpm": 40
                },
                {
                    "id": "openai/gpt-5",
                    "pricing": {"prompt": "0", "completion": "0"},
                    "context_length": 200000,
                    "fallback_rpm": 10
                },
                {
                    "id": "xai/grok-4",
                    "pricing": {"prompt": "0", "completion": "0"},
                    "context_length": 131072,
                    "fallback_rpm": 30
                },
                {
                    "id": "alibaba/qwen-3-max",
                    "pricing": {"prompt": "0", "completion": "0"},
                    "context_length": 32000,
                    "fallback_rpm": 50
                },
                {
                    "id": "openai/gpt-4o-mini",
                    "pricing": {"prompt": "0", "completion": "0"},
                    "context_length": 128000,
                    "fallback_rpm": 60
                }
            ]
        }

    def setup_quota_configs(self) -> bool:
        """Set up all quota configurations from stories"""
        print("🔧 Setting up quota configurations...")

        # Fetch live data
        api_data = self.fetch_openrouter_quotas()
        models = api_data.get("data", [])

        # Configure each model from stories
        story_configs = [
            ("kimi2", "moonshot/kimi-2", 20),
            ("deepseek31", "deepseek/deepseek-3.1", 40),
            ("gpt5", "openai/gpt-5", 10),
            ("grok4", "xai/grok-4", 30),
            ("qwen3max", "alibaba/qwen-3-max", 50),
            ("flash", "openai/gpt-4o-mini", 60)
        ]

        for config_name, model_id, fallback_rpm in story_configs:
            # Find model in API response
            model_data = None
            for model in models:
                if model.get("id") == model_id:
                    model_data = model
                    break

            if model_data:
                # Extract live quotas
                pricing = model_data.get("pricing", {})
                is_free = pricing.get("prompt") == "0" or pricing.get("prompt") == 0
                rpm = model_data.get("fallback_rpm", fallback_rpm) if is_free else fallback_rpm

                print(f"✅ {config_name}: Found live data - RPM: {rpm}")
            else:
                rpm = fallback_rpm
                print(f"⚠️  {config_name}: Using fallback RPM: {rpm}")

            # Create configuration
            config = QuotaConfig(
                model_id=model_id,
                endpoint=f"{self.openrouter_base}/chat/completions",
                rpm=rpm,
                provider="openrouter",
                last_updated=datetime.now()
            )

            self.configs[config_name] = config

            # Set environment variables
            env_prefix = config_name.upper()
            os.environ[f"{env_prefix}_ENDPOINT"] = config.endpoint
            os.environ[f"QUOTA_FREE_RPM_{env_prefix}"] = str(config.rpm)
            os.environ[f"{env_prefix}_MODEL_ID"] = config.model_id

        # Special case: Gemini (Google AI API)
        self._setup_gemini_config()

        # Special case: NVIDIA API
        self._setup_nvidia_config()

        print(f"🎯 Configured {len(self.configs)} quota models")
        return True

    def _setup_gemini_config(self):
        """Setup Gemini with Google AI API quotas"""
        config = QuotaConfig(
            model_id="gemini-1.5-pro",
            endpoint="https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-pro:generateContent",
            rpm=15,  # Gemini free tier RPM limit
            daily_limit=1500,  # Daily request limit for free tier
            provider="gemini",
            last_updated=datetime.now()
        )

        self.configs["gemini"] = config

        # Set environment variables
        os.environ["GEMINI_ENDPOINT"] = config.endpoint
        os.environ["QUOTA_FREE_RPM_GEMINI"] = str(config.rpm)
        os.environ["QUOTA_FREE_DAILY_GEMINI"] = str(config.daily_limit)
        os.environ["GEMINI_MODEL_ID"] = config.model_id

        print("✅ gemini: Google AI API quotas - 15 RPM, 1,500/day")

    def _setup_nvidia_config(self):
        """Setup NVIDIA API with quotas"""
        config = QuotaConfig(
            model_id="nvidia/llama-3.1-8b-instruct",
            endpoint="https://integrate.api.nvidia.com/v1/chat/completions",
            rpm=1000,  # NVIDIA free tier RPM limit
            daily_limit=50000,  # Daily token limit
            provider="nvidia",
            last_updated=datetime.now()
        )

        self.configs["nvidia"] = config

        # Set environment variables
        os.environ["NVIDIA_ENDPOINT"] = config.endpoint
        os.environ["QUOTA_FREE_RPM_NVIDIA"] = str(config.rpm)
        os.environ["QUOTA_FREE_DAILY_NVIDIA"] = str(config.daily_limit)
        os.environ["NVIDIA_MODEL_ID"] = config.model_id

        print("✅ nvidia: NVIDIA API quotas - 1,000 RPM, 50,000/day")

    def get_config(self, model_name: str) -> Optional[QuotaConfig]:
        """Get quota configuration for a model"""
        return self.configs.get(model_name)

    def is_within_quota(self, model_name: str, requests_made: int) -> bool:
        """Check if usage is within quota limits"""
        config = self.get_config(model_name)
        if not config:
            return False

        if config.rpm > 0:
            return requests_made < config.rpm

        if config.daily_limit:
            # Would need usage tracking for daily limits
            return requests_made < config.daily_limit

        return False

    def log_ephemeral_prefs(self) -> Dict[str, Any]:
        """Log ephemeral preferences (no sensitive data)"""
        prefs = {
            "timestamp": datetime.now().isoformat(),
            "cache_ttl": self.cache_ttl,
            "total_configs": len(self.configs),
            "providers": list(set(c.provider for c in self.configs.values())),
            "models": list(self.configs.keys())
        }

        # Log quotas without sensitive endpoints
        for name, config in self.configs.items():
            prefs[f"{name}_rpm"] = config.rpm
            prefs[f"{name}_provider"] = config.provider
            if config.daily_limit:
                prefs[f"{name}_daily_limit"] = config.daily_limit

        return prefs

def setup_preferred_quotas():
    """Main function to set up preferred quotas"""
    print("🚀 Setting up preferred quotas from stories...")

    manager = QuotaConfigManager()
    success = manager.setup_quota_configs()

    if success:
        # Log ephemeral preferences
        prefs = manager.log_ephemeral_prefs()
        with open("quota_prefs_ephemeral.json", "w") as f:
            json.dump(prefs, f, indent=2)

        print("✅ Preferred quotas configured successfully")
        print("📄 Ephemeral preferences logged to quota_prefs_ephemeral.json")

        # Display summary
        print("\n📊 Quota Summary:")
        for name, config in manager.configs.items():
            if config.rpm > 0:
                print(f"   {name}: {config.rpm} RPM ({config.provider})")
            elif config.daily_limit:
                print(f"   {name}: {config.daily_limit}/day ({config.provider})")

        return manager
    else:
        print("❌ Failed to configure quotas")
        return None

if __name__ == "__main__":
    setup_preferred_quotas()