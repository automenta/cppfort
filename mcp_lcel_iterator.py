#!/usr/bin/env python3
"""MCP <-> LCEL iterator and analysis core

Provides small, testable classes:
- MCPClient: basic MCP turn-taking via subprocess
- LCELAnalyzer: wraps local LangChain usage or HTTP fallback
- LCELIterator: orchestrates runs (tests -> MCP -> LCEL -> results)

Designed to integrate with existing scripts in the repository and to be
callable from CI or other harnesses. Uses structured logging and includes
robust error handling for subprocess and HTTP failures.
"""
from __future__ import annotations

import json
import logging
import os
import shlex
import subprocess
import sys
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

try:
    import requests
except Exception:  # pragma: no cover - fallback handled in code
    requests = None

LOG_PATH = os.path.join("build", "mcp_lcel_iterator.log")
os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    handlers=[logging.FileHandler(LOG_PATH), logging.StreamHandler(sys.stderr)],
)
logger = logging.getLogger("mcp_lcel_iterator")


@dataclass
class MCPResponse:
    raw_lines: List[str] = field(default_factory=list)
    json_objects: List[Dict[str, Any]] = field(default_factory=list)


class MCPClient:
    """Simple MCP protocol client that invokes an MCP debug server binary
    and sends line-delimited JSON commands on stdin and collects stdout.
    """

    def __init__(self, server_path: str, timeout: int = 30):
        self.server_path = server_path
        self.timeout = timeout

    def run_commands(self, commands: List[str]) -> MCPResponse:
        """Run a sequence of MCP commands (already JSON-encoded strings).

        Returns MCPResponse with raw stdout lines and parsed JSON objects.
        """
        input_data = "\n".join(commands) + "\n"
        logger.info("Running MCP server %s with %d commands", self.server_path, len(commands))

        try:
            proc = subprocess.run(
                [self.server_path],
                input=input_data,
                text=True,
                capture_output=True,
                timeout=self.timeout,
            )
        except subprocess.TimeoutExpired as e:
            logger.error("MCP subprocess timed out: %s", e)
            raise
        except FileNotFoundError as e:
            logger.error("MCP server binary not found: %s", e)
            raise

        stdout = proc.stdout or ""
        stderr = proc.stderr or ""
        if stderr:
            logger.debug("MCP stderr: %s", stderr[:1000])

        lines = [l for l in stdout.splitlines() if l.strip()]
        json_objs = []
        for ln in lines:
            try:
                json_objs.append(json.loads(ln))
            except json.JSONDecodeError:
                # keep raw line but continue
                logger.debug("Non-JSON MCP line: %s", ln[:200])
        return MCPResponse(raw_lines=lines, json_objects=json_objs)


class LCELAnalyzer:
    """Wraps LCEL-style analysis: attempts langchain-local usage and falls
    back to a configurable HTTP endpoint (NVIDIA LCEL endpoint) via requests.
    """

    def __init__(self, api_key: Optional[str] = None, endpoint: Optional[str] = None):
        self.api_key = api_key or os.getenv("NVIDIA_API_KEY")
        self.endpoint = endpoint or "https://integrate.api.nvidia.com/v1/chat/completions"
        # Indicate whether a local LangChain-based pipeline is available
        self._local_available = False
        try:
            # Import lazily to avoid hard dependency in tests
            from langchain.prompts import PromptTemplate  # type: ignore
            self._local_available = True
            logger.info("LangChain runtime available for LCELAnalyzer")
        except Exception:
            logger.info("LangChain not available, LCELAnalyzer will use HTTP fallback")

    def analyze_text_http(self, prompt: str, timeout: int = 30) -> Dict[str, Any]:
        if requests is None:
            raise RuntimeError("requests not installed, cannot use HTTP fallback")

        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        payload = {
            "model": "moonshotai/kimi-k2-instruct-0905",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.2,
            "max_tokens": 1024,
        }

        try:
            resp = requests.post(self.endpoint, headers=headers, json=payload, timeout=timeout)
            resp.raise_for_status()
            data = resp.json()
            # Attempt to extract content
            content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
            try:
                return json.loads(content)
            except Exception:
                return {"raw": content}
        except Exception as e:
            logger.exception("HTTP LCEL analysis failed: %s", e)
            return {"error": str(e)}

    def analyze_failure(self, target: str, error_log: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """High-level analyze API used by iterator. Returns structured dict.
        This implementation uses HTTP fallback to keep the module lightweight.
        """
        context = context or {}
        prompt = f"C++2 Grammar Improvement Analysis:\n\nTARGET: {target}\n\nERROR_LOG:\n{error_log[:2000]}\n\nCONTEXT:\n{json.dumps(context)}\n\nReturn JSON with grammar_fixes, ast_improvements, tokenizer_changes, priority, next_steps."
        if self._local_available:
            # In a real deployment we would run LCEL chains here; for now fallback to HTTP
            logger.debug("Local LCEL available but invoking HTTP fallback for analysis")

        return self.analyze_text_http(prompt)


class LCELIterator:
    """Orchestrates testing -> MCP conversation -> LCEL analysis flow.

    Example usage:
        iterator = LCELIterator(mcp_bin)
        res = iterator.run_analysis_for_log("build.log")
    """

    def __init__(self, mcp_server_path: str, analyzer: Optional[LCELAnalyzer] = None):
        self.mcp = MCPClient(mcp_server_path)
        self.analyzer = analyzer or LCELAnalyzer()

    def run_mcp_agenda_once(self, session_id: Optional[str] = None) -> MCPResponse:
        sid = session_id or f"mcp-{int(time.time())}"
        commands = [
            '{"cmd":"init"}',
            f'{{"cmd":"build_agenda","sess":"{sid}"}}',
            f'{{"cmd":"build_next","sess":"{sid}"}}',
            f'{{"cmd":"teardown","sess":"{sid}"}}',
        ]
        return self.mcp.run_commands(commands)

    def extract_failures_from_mcp(self, resp: MCPResponse) -> List[Dict[str, Any]]:
        failures = []
        for obj in resp.json_objects:
            # Expect responses to contain status and build_output per existing scripts
            try:
                if obj.get("status") in ("failed", "error") or "build_output" in obj:
                    failures.append(obj)
            except Exception:
                continue
        logger.info("Extracted %d potential failures from MCP output", len(failures))
        return failures

    def run_analysis_for_logfile(self, logfile_path: str) -> Dict[str, Any]:
        logger.info("Running analysis for logfile: %s", logfile_path)
        try:
            with open(logfile_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
        except Exception as e:
            logger.exception("Failed to read logfile %s: %s", logfile_path, e)
            return {"error": f"failed_to_read_log: {e}"}

        # Simple target extraction from filename
        target = os.path.splitext(os.path.basename(logfile_path))[0]
        analysis = self.analyzer.analyze_failure(target, content, {"source": logfile_path})
        return {"target": target, "analysis": analysis}

    def run_full_cycle(self, session_id: Optional[str] = None) -> Dict[str, Any]:
        """Runs MCP agenda once, extracts failures and runs LCEL analysis on each."""
        resp = self.run_mcp_agenda_once(session_id)
        failures = self.extract_failures_from_mcp(resp)
        analyses = []
        for f in failures:
            target = f.get("target") or f.get("build_target") or "unknown"
            build_output = f.get("build_output", {}).get("output", "") if isinstance(f.get("build_output"), dict) else f.get("build_output", "")
            res = self.analyzer.analyze_failure(target, build_output, {"mcp_obj": f})
            analyses.append({"mcp_obj": f, "lcel_analysis": res})

        return {"mcp_responses": resp.json_objects, "analyses": analyses}


def main(argv: List[str] = None) -> int:
    argv = argv or sys.argv[1:]
    mcp_bin = "./src/main/cpp2/stage1/parts/mcp_debug_server/build/mcp_debug_server"
    iterator = LCELIterator(mcp_bin)

    if not argv:
        logger.info("No arguments provided, running one MCP cycle and reporting results")
        out = iterator.run_full_cycle()
        print(json.dumps(out, indent=2))
        return 0

    # Support analyzing a single log file
    if argv[0].endswith('.log') and os.path.exists(argv[0]):
        res = iterator.run_analysis_for_logfile(argv[0])
        print(json.dumps(res, indent=2))
        return 0

    logger.error("Unknown invocation: %s", argv)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
