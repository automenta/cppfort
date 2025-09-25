"""
Minimal settings module for the LCEL MCP iterator.

Provides:
- get_settings(): returns a simple settings object.
- reload_settings(): placeholder for compatibility.
"""

from types import SimpleNamespace
from pathlib import Path

def get_settings() -> SimpleNamespace:
    """
    Return a simple settings namespace.

    In a full application this would load configuration from files or
    environment variables. For the iterator we only need a placeholder
    that contains the project root and a flag for cpp2 mode.
    """
    # Project root (directory containing this file)
    project_root = Path(__file__).resolve().parent.parent

    # Example settings – extend as needed
    return SimpleNamespace(
        project_root=project_root,
        cpp2_mode=False,   # default; can be overridden by callers
    )

def reload_settings() -> None:
    """
    Placeholder for a reload operation.

    The original code expects this function to exist; we provide a no‑op
    implementation to keep compatibility.
    """
    # No action needed for the minimal settings.
    return None