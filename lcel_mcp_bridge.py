"""LCEL MCP Bridge shim.

This clean shim prefers an installed package entrypoint, falling back to the
local `_impl_lcel_mcp_bridge.py` script. It supports passing a JSON trace via
`argv[1]` or via `LCEL_MCP_JSON_FILE=/path/to/trace.json` environment variable.

It attempts to suppress the `NotOpenSSLWarning` emitted by `urllib3` when
Python/ssl is linked against LibreSSL (common on macOS CI images).
"""
from __future__ import annotations

import os
# Set PYTHONWARNINGS as early as possible to help suppress interpreter warnings
# originating from modules imported before our runtime code runs.
os.environ.setdefault(
    "PYTHONWARNINGS", "ignore::urllib3.exceptions.NotOpenSSLWarning"
)

import json
import sys
import warnings
from pathlib import Path


def _read_json_from_env_file() -> str | None:
    p = os.environ.get("LCEL_MCP_JSON_FILE")
    if not p:
        return None
    try:
        return Path(p).read_text(encoding="utf-8")
    except Exception:
        return None


def main() -> int:
    # Try a runtime filter as a best-effort (in case urllib3 loads later).
    try:
        # Importing urllib3.exceptions may itself trigger warnings, but with
        # PYTHONWARNINGS set above this is usually a no-op.
        from urllib3.exceptions import NotOpenSSLWarning  # type: ignore

        warnings.filterwarnings("ignore", category=NotOpenSSLWarning)
    except Exception:
        # If urllib3 isn't present or import fails, continue silently.
        pass

    # If operator provided a JSON via env file, synthesize argv so downstream
    # code receives it as argv[1]. This avoids shell quoting issues from callers.
    json_from_file = _read_json_from_env_file()
    if json_from_file is not None:
        sys.argv = [sys.argv[0], json_from_file]

    args = sys.argv[1:]

    # First try to call the installed package entrypoint if available.
    try:
        import lcel_mcp_bridge.cli as cli_mod  # type: ignore

        # Many package entrypoints expose a `cli()` that returns an int exit code.
        return cli_mod.cli()
    except Exception:
        # Fall back to local implementation script in this repository.
        local = Path(__file__).parent / "_impl_lcel_mcp_bridge.py"
        if local.exists():
            from subprocess import run

            return run([sys.executable, str(local)] + args).returncode

    # No package and no local implementation found.
    print(json.dumps({"error": "LCEL MCP Bridge not found (install package or provide implementation)."}))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
