"""Configuration/settings for LCEL MCP Iterator."""
import os
from typing import List, Optional, Dict, Any
from pathlib import Path
from pydantic import BaseSettings, Field
from pydantic_settings import SettingsConfigDict


class MCPSettings(BaseSettings):
    """MCP Server configuration."""
    server_path: str = Field(
        default="src/main/cpp2/stage1/parts/mcp_debug_server/build/mcp_debug_server",
        description="Path to MCP debug server executable"
    )
    timeout: int = Field(default=30, description="MCP operation timeout in seconds")
    trace_dir: str = Field(default="build/debug_traces", description="MCP trace directory")
    max_retries: int = Field(default=3, description="Maximum retry attempts")


class LLMProviderSettings(BaseSettings):
    """LLM Provider configuration."""
    openai_api_key: Optional[str] = Field(default=None, env="OPENAI_API_KEY")
    anthropic_api_key: Optional[str] = Field(default=None, env="ANTHROPIC_API_KEY")
    nvidia_api_key: Optional[str] = Field(default=None, env="NVIDIA_API_KEY")
    openrouter_api_key: Optional[str] = Field(default=None, env="OPENROUTER_API_KEY")

    # Provider preferences
    preferred_providers: List[str] = Field(
        default=["openai", "anthropic", "nvidia"],
        description="Ordered list of preferred LLM providers"
    )
    fallback_enabled: bool = Field(default=True, description="Enable provider fallback")
    quota_rotation: bool = Field(default=True, description="Rotate providers to manage quotas")


class BuildSettings(BaseSettings):
    """Build system configuration."""
    build_dir: str = Field(default="build", description="Build directory")
    build_system: str = Field(default="ninja", description="Build system (ninja, make, etc.)")
    max_parallel_jobs: int = Field(default=4, description="Maximum parallel build jobs")
    timeout: int = Field(default=300, description="Build timeout in seconds")

    # Adaptive strategy settings
    max_iterations: int = Field(default=10, description="Maximum build iteration attempts")
    strategy_timeout: int = Field(default=60, description="Strategy decision timeout")
    enable_lcel_decisions: bool = Field(default=True, description="Use LCEL for strategy decisions")


class LoggingSettings(BaseSettings):
    """Logging configuration."""
    level: str = Field(default="INFO", description="Log level")
    format: str = Field(
        default="%(asctime)s %(levelname)s %(name)s: %(message)s",
        description="Log format"
    )
    file_enabled: bool = Field(default=True, description="Enable file logging")
    file_path: str = Field(default="build/lcel_mcp_iterator.log", description="Log file path")
    max_file_size: int = Field(default=10_000_000, description="Max log file size in bytes")
    backup_count: int = Field(default=5, description="Number of log file backups")

    # Structured logging
    structured: bool = Field(default=True, description="Use structured logging")
    json_format: bool = Field(default=False, description="Output logs in JSON format")


class SessionSettings(BaseSettings):
    """Session management configuration."""
    persistence_enabled: bool = Field(default=True, description="Enable session persistence")
    storage_dir: str = Field(default="build/sessions", description="Session storage directory")
    max_sessions: int = Field(default=100, description="Maximum concurrent sessions")
    session_timeout: int = Field(default=3600, description="Session timeout in seconds")
    cleanup_interval: int = Field(default=300, description="Session cleanup interval in seconds")


class Settings(BaseSettings):
    """Main application settings."""
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_nested_delimiter="__",
        case_sensitive=False
    )

    # Core settings
    debug: bool = Field(default=False, description="Enable debug mode")
    project_root: Path = Field(default_factory=lambda: Path.cwd())

    # Component settings
    mcp: MCPSettings = Field(default_factory=MCPSettings)
    llm: LLMProviderSettings = Field(default_factory=LLMProviderSettings)
    build: BuildSettings = Field(default_factory=BuildSettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)
    session: SessionSettings = Field(default_factory=SessionSettings)

    # Performance settings
    max_concurrent_operations: int = Field(default=10, description="Max concurrent async operations")
    memory_limit_mb: int = Field(default=1024, description="Memory limit in MB")

    def ensure_directories(self) -> None:
        """Ensure all required directories exist."""
        dirs_to_create = [
            self.mcp.trace_dir,
            self.build.build_dir,
            self.session.storage_dir,
            Path(self.logging.file_path).parent,
        ]

        for dir_path in dirs_to_create:
            Path(dir_path).mkdir(parents=True, exist_ok=True)


# Global settings instance
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """Get the global settings instance."""
    global _settings
    if _settings is None:
        _settings = Settings()
        _settings.ensure_directories()
    return _settings


def reload_settings() -> Settings:
    """Reload settings from environment/files."""
    global _settings
    _settings = None
    return get_settings()
