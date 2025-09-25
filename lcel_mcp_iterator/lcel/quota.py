"""Quota management for LCEL MCP Iterator - Simplified single model version."""

from typing import Dict, Any
from ..quota_config import SimpleModelManager, SingleModelConfig

class QuotaManager:
    """Simplified quota manager for single OpenRouter model compatibility"""

    def __init__(self, settings=None):
        self.settings = settings
        self.manager = SimpleModelManager()

    def get_provider_stats(self) -> Dict[str, Dict[str, Any]]:
        """Get provider statistics"""
        return self.manager.get_provider_stats()

    async def reset_provider_status(self, provider_name: str):
        """Reset provider status"""
        await self.manager.reset_provider_status(provider_name)

    def get_model_config(self) -> SingleModelConfig:
        """Get single model configuration"""
        return self.manager.get_model_config()