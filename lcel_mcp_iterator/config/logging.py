"""
Simple logging configuration for the LCEL MCP iterator.

The original code expects a `setup_logging(settings)` function that
returns a logger instance. We provide a minimal implementation using
Python's built‑in `logging` module.
"""

import logging
from .settings import get_settings

def setup_logging(settings) -> logging.Logger:
    """
    Configure and return a logger.

    Parameters
    ----------
    settings : Any
        Settings object (unused in this minimal implementation).

    Returns
    -------
    logging.Logger
        Configured logger instance.
    """
    logger = logging.getLogger("lcel_mcp_iterator")
    if not logger.handlers:
        # Configure only once
        logger.setLevel(logging.INFO)
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            fmt="%(asctime)s %(levelname)s %(name)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    return logger