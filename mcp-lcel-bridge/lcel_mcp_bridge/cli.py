"""CLI entrypoint for LCEL MCP Bridge"""
from __future__ import annotations

import sys
import json
import subprocess
from pathlib import Path

PKG_ROOT = Path(__file__).resolve().parents[1]


def _find_repo_bridge_script() -> Path | None:
    """If the repository still contains a legacy script at repo root, prefer it for compatibility."""
    candidate = Path(__file__).resolve().parents[2] / "lcel_mcp_bridge.py"
    if candidate.exists():
        return candidate
    return None


def _run_legacy_script(script_path: Path, args: list[str]) -> int:
    cmd = [sys.executable, str(script_path)] + args
    proc = subprocess.run(cmd, capture_output=False)
    return proc.returncode


def cli() -> int:
    """Console script entrypoint.

    Usage: lcel-mcp-bridge <trace-json>
    If no args are provided, prints an error JSON and exits 1.
    """
    args = sys.argv[1:]
    if not args:
        print(json.dumps({"error": "No trace JSON provided"}))
        return 1

    # If a repo-level script exists, delegate to it for backward compatibility
    legacy = _find_repo_bridge_script()
    if legacy:
        return _run_legacy_script(legacy, args)

    # Otherwise, run the packaged implementation
    try:
        from .impl import main as impl_main
        return impl_main()
    except ImportError as e:
        print(json.dumps({"error": f"Implementation not available: {e}"}))
        return 3


if __name__ == "__main__":
    raise SystemExit(cli())
