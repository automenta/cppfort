"""Hook-based flow control extracted from Dan's claude-code-hooks-mastery repository.

Copyright (C) 2025 CppFort Trustless Compiler Project

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU Affero General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU Affero General Public License for more details.

You should have received a copy of the GNU Affero General Public License
along with this program.  If not, see <https://www.gnu.org/licenses/>.
"""

import json
import sys
import subprocess
from pathlib import Path
from typing import Dict, Any, Optional, Tuple, List
from dataclasses import dataclass, asdict
import time


@dataclass
class HookResult:
    """Result from hook execution."""
    exit_code: int  # 0=proceed, 2=block, other=error
    message: str
    data: Optional[Dict[str, Any]] = None


class AgentHookManager:
    """Manages hook-based flow control for agent coordination."""

    def __init__(self, hooks_dir: str = None):
        if hooks_dir is None:
            hooks_dir = ".target/share/autonomous_agents/hooks"

        self.hooks_dir = Path(hooks_dir)
        self.hooks_dir.mkdir(parents=True, exist_ok=True)

        # Hook execution log
        self.logs_dir = Path(".target/logs")
        self.logs_dir.mkdir(parents=True, exist_ok=True)

    def _log_hook_execution(self, hook_name: str, result: HookResult,
                           input_data: Dict[str, Any]) -> None:
        """Log hook execution for debugging (Dan's pattern)."""
        log_entry = {
            "timestamp": time.time(),
            "hook_name": hook_name,
            "exit_code": result.exit_code,
            "message": result.message,
            "input_data": input_data,
            "result_data": result.data
        }

        log_file = self.logs_dir / f"{hook_name}_executions.json"

        # Append to log file
        if log_file.exists():
            with open(log_file, 'r') as f:
                logs = json.load(f)
        else:
            logs = []

        logs.append(log_entry)

        with open(log_file, 'w') as f:
            json.dump(logs, f, indent=2)

    def validate_agent_task(self, agent_type: str, task_prompt: str,
                          context_data: Dict[str, Any]) -> HookResult:
        """Validate agent task before execution (like user_prompt_submit)."""

        # Check for blocked patterns (Dan's validation strategy)
        blocked_patterns = [
            "rm -rf",
            "sudo",
            "format",
            "> /dev/null",  # Suspicious redirects
        ]

        task_lower = task_prompt.lower()
        for pattern in blocked_patterns:
            if pattern in task_lower:
                result = HookResult(
                    exit_code=2,  # Block execution
                    message=f"Blocked dangerous pattern: {pattern}",
                    data={"blocked_pattern": pattern}
                )
                self._log_hook_execution("validate_agent_task", result, {
                    "agent_type": agent_type,
                    "task_prompt": task_prompt
                })
                return result

        # Validate agent is registered and tools are allowed
        if not self._validate_agent_permissions(agent_type, context_data):
            result = HookResult(
                exit_code=2,
                message=f"Agent {agent_type} lacks required permissions",
                data={"agent_type": agent_type}
            )
            self._log_hook_execution("validate_agent_task", result, {
                "agent_type": agent_type,
                "task_prompt": task_prompt
            })
            return result

        # Task validated - proceed
        result = HookResult(
            exit_code=0,
            message=f"Task validated for {agent_type}",
            data={"validation_passed": True}
        )
        self._log_hook_execution("validate_agent_task", result, {
            "agent_type": agent_type,
            "task_prompt": task_prompt
        })
        return result

    def pre_tool_use_validation(self, agent_type: str, tool_name: str,
                              tool_args: Dict[str, Any]) -> HookResult:
        """Validate tool use before execution (Dan's pre_tool_use pattern)."""

        # Define dangerous tools that need special validation
        dangerous_tools = {
            "file_delete": ["source_files"],  # Never delete source files
            "bash_command": ["rm", "sudo", "format"],  # Dangerous commands
            "file_write": ["src/", "build.ninja"]  # Protect source tree
        }

        if tool_name in dangerous_tools:
            danger_patterns = dangerous_tools[tool_name]

            # Check tool arguments for dangerous patterns
            args_str = str(tool_args).lower()
            for pattern in danger_patterns:
                if pattern in args_str:
                    result = HookResult(
                        exit_code=2,
                        message=f"Blocked dangerous {tool_name} with pattern: {pattern}",
                        data={
                            "tool_name": tool_name,
                            "blocked_pattern": pattern,
                            "tool_args": tool_args
                        }
                    )
                    self._log_hook_execution("pre_tool_use", result, {
                        "agent_type": agent_type,
                        "tool_name": tool_name
                    })
                    return result

        # Special validation for file operations
        if tool_name == "file_write":
            file_path = tool_args.get("file_path", "")
            if not self._validate_write_path(file_path):
                result = HookResult(
                    exit_code=2,
                    message=f"Write blocked to protected path: {file_path}",
                    data={"blocked_path": file_path}
                )
                self._log_hook_execution("pre_tool_use", result, {
                    "agent_type": agent_type,
                    "tool_name": tool_name,
                    "file_path": file_path
                })
                return result

        # Tool use validated
        result = HookResult(
            exit_code=0,
            message=f"Tool {tool_name} validated for {agent_type}",
            data={"validation_passed": True}
        )
        self._log_hook_execution("pre_tool_use", result, {
            "agent_type": agent_type,
            "tool_name": tool_name
        })
        return result

    def post_tool_use_logging(self, agent_type: str, tool_name: str,
                            tool_result: Any, success: bool) -> HookResult:
        """Log tool execution results (Dan's post_tool_use pattern)."""

        log_entry = {
            "timestamp": time.time(),
            "agent_type": agent_type,
            "tool_name": tool_name,
            "success": success,
            "result_summary": str(tool_result)[:500] if tool_result else None
        }

        # Log to agent-specific file
        tool_log_file = self.logs_dir / f"{agent_type}_tool_usage.json"

        if tool_log_file.exists():
            with open(tool_log_file, 'r') as f:
                tool_logs = json.load(f)
        else:
            tool_logs = []

        tool_logs.append(log_entry)

        with open(tool_log_file, 'w') as f:
            json.dump(tool_logs, f, indent=2)

        result = HookResult(
            exit_code=0,
            message=f"Tool {tool_name} execution logged",
            data={"logged": True}
        )
        return result

    def agent_completion_handler(self, agent_type: str, context_id: str,
                               completion_result: Dict[str, Any],
                               enable_tts: bool = False) -> HookResult:
        """Handle agent completion (Dan's subagent_stop pattern)."""

        # Log completion
        completion_log = {
            "timestamp": time.time(),
            "agent_type": agent_type,
            "context_id": context_id,
            "completion_result": completion_result,
            "session_id": self._get_session_id()
        }

        completion_log_file = self.logs_dir / "agent_completions.json"

        if completion_log_file.exists():
            with open(completion_log_file, 'r') as f:
                completions = json.load(f)
        else:
            completions = []

        completions.append(completion_log)

        with open(completion_log_file, 'w') as f:
            json.dump(completions, f, indent=2)

        # Optional TTS feedback (Dan's fallback pattern)
        if enable_tts:
            self._try_tts_feedback(agent_type, completion_result)

        result = HookResult(
            exit_code=0,
            message=f"Agent {agent_type} completion handled",
            data={"completion_logged": True, "context_id": context_id}
        )
        return result

    def _validate_agent_permissions(self, agent_type: str,
                                  context_data: Dict[str, Any]) -> bool:
        """Validate agent has required permissions."""
        # Simple permission check - could be expanded
        allowed_agents = {
            "pattern_analyzer": ["ast_parser", "file_reader"],
            "specialization_detector": ["state_manager", "metrics_tracker"],
            "test_runner": ["agent_orchestrator", "report_generator"]
        }

        return agent_type in allowed_agents

    def _validate_write_path(self, file_path: str) -> bool:
        """Validate file write path (protect source tree)."""
        file_path = str(file_path)

        # Block writes to source directories
        blocked_paths = [
            "src/",
            "build.ninja",
            ".git/",
            "autonomous_agents/autonomous_agents/"  # Protect our source
        ]

        for blocked in blocked_paths:
            if blocked in file_path:
                return False

        # Allow writes to .target/
        if file_path.startswith(".target/") or file_path.startswith("/.target/"):
            return True

        # Allow temporary files
        if "/tmp/" in file_path or file_path.startswith("/tmp/"):
            return True

        # Default: block unknown paths
        return False

    def _try_tts_feedback(self, agent_type: str, result: Dict[str, Any]) -> None:
        """Try TTS feedback with fallback chain (Dan's pattern)."""

        message = f"{agent_type} agent completed successfully"
        if "message" in result:
            message = result["message"]

        # Try TTS services with fallbacks (simplified)
        try:
            # Could integrate with ElevenLabs, OpenAI TTS, or pyttsx3
            # For now, just log the attempt
            tts_log = {
                "timestamp": time.time(),
                "agent_type": agent_type,
                "message": message,
                "tts_attempted": True
            }

            tts_log_file = self.logs_dir / "tts_attempts.json"

            if tts_log_file.exists():
                with open(tts_log_file, 'r') as f:
                    logs = json.load(f)
            else:
                logs = []

            logs.append(tts_log)

            with open(tts_log_file, 'w') as f:
                json.dump(logs, f, indent=2)

        except Exception:
            # Silent failure (Dan's pattern)
            pass

    def _get_session_id(self) -> str:
        """Get or create session ID."""
        session_file = self.logs_dir / "current_session.json"

        if session_file.exists():
            with open(session_file, 'r') as f:
                session_data = json.load(f)
            return session_data.get("session_id", f"session_{int(time.time())}")
        else:
            session_id = f"specialization_session_{int(time.time())}"
            session_data = {
                "session_id": session_id,
                "created_at": time.time()
            }
            with open(session_file, 'w') as f:
                json.dump(session_data, f, indent=2)
            return session_id

    def get_hook_logs_summary(self) -> Dict[str, Any]:
        """Get summary of hook execution logs."""
        log_files = list(self.logs_dir.glob("*.json"))

        summary = {
            "logs_directory": str(self.logs_dir),
            "log_files": len(log_files),
            "log_file_names": [f.name for f in log_files],
            "session_id": self._get_session_id()
        }

        return summary