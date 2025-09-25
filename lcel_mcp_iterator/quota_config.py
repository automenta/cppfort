#!/usr/bin/env python3
"""
Single OpenRouter model configuration using Cerebras routing
Replaced complex quota system with direct openai/gpt-oss-120b model
"""

import os
from typing import Dict, Any
from dataclasses import dataclass

@dataclass
class SingleModelConfig:
    """Single model configuration for OpenRouter"""
    model_id: str = "openai/gpt-oss-120b"
    endpoint: str = "https://openrouter.ai/api/v1/chat/completions"
    provider: str = "openrouter"

    def get_headers(self) -> Dict[str, str]:
        """Get headers for OpenRouter API"""
        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key:
            raise ValueError("OPENROUTER_API_KEY environment variable is required")

        return {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
            "HTTP-Referer": "https://github.com/your-repo",  # Optional
            "X-Title": "LCEL MCP Iterator"  # Optional
        }

class SimpleModelManager:
    """Simplified model manager for single OpenRouter model"""

    def __init__(self):
        self.config = SingleModelConfig()
        print("🔧 Using single OpenRouter model: openai/gpt-oss-120b")

    def get_model_config(self) -> SingleModelConfig:
        """Get the single model configuration"""
        return self.config

    def get_provider_stats(self) -> Dict[str, Dict[str, Any]]:
        """Get provider statistics for compatibility"""
        return {
            "openrouter_gpt_oss_120b": {
                "status": "available",
                "model": self.config.model_id,
                "success_rate": 1.0,
                "total_requests": 0
            }
        }

    async def reset_provider_status(self, provider_name: str):
        """Reset provider status (no-op for single model)"""
        print(f"✅ Provider {provider_name} status reset (single model mode)")

def setup_single_model():
    """Set up single OpenRouter model"""
    print("🚀 Setting up single OpenRouter model...")

    manager = SimpleModelManager()

    # Set environment variables for compatibility
    os.environ["OPENROUTER_ENDPOINT"] = manager.config.endpoint
    os.environ["OPENROUTER_MODEL_ID"] = manager.config.model_id

    print("✅ Single model configured successfully")
    print(f"📄 Model: {manager.config.model_id}")
    print(f"📄 Endpoint: {manager.config.endpoint}")

    return manager

if __name__ == "__main__":
    setup_single_model()