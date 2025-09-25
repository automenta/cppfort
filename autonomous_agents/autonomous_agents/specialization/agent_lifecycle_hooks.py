"""8 lifecycle hooks adapted from Dan's architecture for agent coordination.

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
import time
from pathlib import Path
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from .hooks_flow_control import HookResult, AgentHookManager
from .regional_isolation_bridge import RegionalIsolationBridge


class AgentLifecycleHooks:
    """Implements 8 lifecycle hooks adapted for autonomous agent coordination."""

    def __init__(self, hook_manager: AgentHookManager):
        self.hook_manager = hook_manager
        self.session_data = {}
        # Initialize bridge to existing C++ regional isolation system
        self.regional_bridge = RegionalIsolationBridge()

    def agent_task_submit(self, agent_type: str, task_prompt: str,
                         context_data: Dict[str, Any]) -> HookResult:
        """Hook 1: AgentTaskSubmit - Validates and enhances tasks before delegation."""

        # Store session data for later hooks
        task_id = f"{agent_type}_{int(time.time())}"
        self.session_data[task_id] = {
            "agent_type": agent_type,
            "task_prompt": task_prompt,
            "context_data": context_data,
            "submitted_at": time.time()
        }

        # Validate the task using hook manager
        validation_result = self.hook_manager.validate_agent_task(
            agent_type, task_prompt, context_data
        )

        if validation_result.exit_code != 0:
            return validation_result

        # Enhance task with session tracking
        enhanced_context = context_data.copy()
        enhanced_context.update({
            "task_id": task_id,
            "session_id": self.hook_manager._get_session_id(),
            "enhanced_by_hook": True
        })

        return HookResult(
            exit_code=0,
            message=f"Task validated and enhanced for {agent_type}",
            data={
                "task_id": task_id,
                "enhanced_context": enhanced_context,
                "original_task": task_prompt
            }
        )

    def pre_agent_delegation(self, agent_type: str, task_id: str,
                           delegation_context: Dict[str, Any]) -> HookResult:
        """Hook 2: PreAgentDelegation - Validates before agent receives task."""

        # Check if agent is in good state for delegation
        agent_state = self._get_agent_state(agent_type)

        if agent_state.get("busy", False):
            return HookResult(
                exit_code=2,
                message=f"Agent {agent_type} is busy, delegation blocked",
                data={"agent_state": agent_state}
            )

        # Check resource availability
        if not self._check_resource_availability(agent_type):
            return HookResult(
                exit_code=2,
                message=f"Insufficient resources for {agent_type}",
                data={"resource_check_failed": True}
            )

        # Log delegation attempt
        self._log_delegation_attempt(agent_type, task_id, delegation_context)

        return HookResult(
            exit_code=0,
            message=f"Agent {agent_type} ready for delegation",
            data={"delegation_approved": True, "task_id": task_id}
        )

    def pre_tool_use(self, agent_type: str, tool_name: str,
                    tool_args: Dict[str, Any], context: Dict[str, Any]) -> HookResult:
        """Hook 3: PreToolUse - Validates tool use before execution."""

        # Use hook manager's validation
        validation_result = self.hook_manager.pre_tool_use_validation(
            agent_type, tool_name, tool_args
        )

        if validation_result.exit_code != 0:
            return validation_result

        # Integrate with existing C++ regional isolation system
        if tool_name in ["file_write", "file_edit", "multi_edit"]:
            file_path = tool_args.get("file_path", "")
            if file_path and not file_path.startswith(".target/"):
                # Validate file using existing SystemsCodeRegion boundaries
                boundary_result = self.regional_bridge.validate_regional_boundaries(file_path)
                if boundary_result.exit_code != 0:
                    return HookResult(
                        exit_code=2,
                        message=f"Regional boundary validation failed: {boundary_result.message}",
                        data={
                            "boundary_validation": boundary_result.data,
                            "file_path": file_path
                        }
                    )

                # Check for protected mature patterns
                pattern_result = self.regional_bridge.detect_protected_patterns(file_path)
                if pattern_result.exit_code == 2:  # Protected patterns detected
                    return HookResult(
                        exit_code=2,
                        message=f"Protected patterns detected - operation blocked: {pattern_result.message}",
                        data={
                            "protected_patterns": pattern_result.data,
                            "file_path": file_path
                        }
                    )

                # Check for assumption fraying
                fraying_result = self.regional_bridge.check_assumption_fraying(file_path)
                if fraying_result.exit_code == 2:  # Assumption fraying detected
                    return HookResult(
                        exit_code=2,
                        message=f"Assumption fraying detected - operation blocked: {fraying_result.message}",
                        data={
                            "assumption_fraying": fraying_result.data,
                            "file_path": file_path
                        }
                    )

        # Additional agent-specific validations
        if agent_type == "pattern_analyzer" and tool_name == "file_write":
            # Pattern analyzer should only write to .target/
            file_path = tool_args.get("file_path", "")
            if not file_path.startswith(".target/"):
                return HookResult(
                    exit_code=2,
                    message="Pattern analyzer blocked from writing outside .target/",
                    data={"blocked_path": file_path}
                )

        if agent_type == "test_runner" and tool_name == "bash_command":
            # Test runner needs ninja build validation
            command = tool_args.get("command", "")
            if "ninja" in command and not self._validate_ninja_safety(command):
                return HookResult(
                    exit_code=2,
                    message="Unsafe ninja command blocked",
                    data={"blocked_command": command}
                )

        return validation_result

    def post_tool_use(self, agent_type: str, tool_name: str, tool_result: Any,
                     success: bool, context: Dict[str, Any]) -> HookResult:
        """Hook 4: PostToolUse - Logs and validates tool execution results."""

        # Use hook manager's logging
        log_result = self.hook_manager.post_tool_use_logging(
            agent_type, tool_name, tool_result, success
        )

        # Additional post-processing for specific tools
        if tool_name == "file_write" and success:
            file_path = context.get("tool_args", {}).get("file_path", "")
            self._track_file_creation(agent_type, file_path)

        if tool_name == "bash_command" and not success:
            # Log failed bash commands for debugging
            self._log_command_failure(agent_type, context.get("tool_args", {}), tool_result)

        return log_result

    def agent_notification(self, agent_type: str, notification_type: str,
                          message: str, data: Dict[str, Any]) -> HookResult:
        """Hook 5: AgentNotification - Handles agent notifications and alerts."""

        notification_log = {
            "timestamp": time.time(),
            "agent_type": agent_type,
            "notification_type": notification_type,
            "message": message,
            "data": data,
            "session_id": self.hook_manager._get_session_id()
        }

        # Log notification
        notifications_file = self.hook_manager.logs_dir / "agent_notifications.json"

        if notifications_file.exists():
            with open(notifications_file, 'r') as f:
                notifications = json.load(f)
        else:
            notifications = []

        notifications.append(notification_log)

        with open(notifications_file, 'w') as f:
            json.dump(notifications, f, indent=2)

        # Handle critical notifications
        if notification_type == "error":
            self._handle_error_notification(agent_type, message, data)
        elif notification_type == "warning":
            self._handle_warning_notification(agent_type, message, data)

        return HookResult(
            exit_code=0,
            message=f"Notification logged for {agent_type}",
            data={"notification_logged": True}
        )

    def agent_task_stop(self, agent_type: str, task_id: str,
                       completion_reason: str, context: Dict[str, Any]) -> HookResult:
        """Hook 6: AgentTaskStop - Controls when agent tasks should stop."""

        # Check if task should be allowed to stop
        if completion_reason == "error" and agent_type == "test_runner":
            # Test runner errors might need retry
            if self._should_retry_task(task_id, context):
                return HookResult(
                    exit_code=2,  # Block stopping, retry instead
                    message="Task retry recommended instead of stopping",
                    data={"retry_recommended": True, "task_id": task_id}
                )

        # Log task stopping
        stop_log = {
            "timestamp": time.time(),
            "agent_type": agent_type,
            "task_id": task_id,
            "completion_reason": completion_reason,
            "context_summary": self._summarize_context(context)
        }

        stop_file = self.hook_manager.logs_dir / "agent_task_stops.json"

        if stop_file.exists():
            with open(stop_file, 'r') as f:
                stops = json.load(f)
        else:
            stops = []

        stops.append(stop_log)

        with open(stop_file, 'w') as f:
            json.dump(stops, f, indent=2)

        return HookResult(
            exit_code=0,
            message=f"Task stop approved for {agent_type}",
            data={"stop_approved": True, "task_id": task_id}
        )

    def agent_completion(self, agent_type: str, context_id: str,
                        completion_result: Dict[str, Any],
                        enable_feedback: bool = True) -> HookResult:
        """Hook 7: AgentCompletion - Handles agent task completion (like subagent_stop)."""

        # Use hook manager's completion handler
        completion_result_hook = self.hook_manager.agent_completion_handler(
            agent_type, context_id, completion_result, enable_tts=enable_feedback
        )

        # Additional completion processing
        self._process_completion_artifacts(agent_type, completion_result)

        # Check if completion triggers next agent
        next_agent = self._get_next_agent_in_chain(agent_type, completion_result)
        if next_agent:
            self._queue_next_agent_task(next_agent, completion_result)

        return completion_result_hook

    def pre_transcript_compact(self, agent_type: str, transcript_data: Dict[str, Any],
                             compaction_config: Dict[str, Any]) -> HookResult:
        """Hook 8: PreTranscriptCompact - Handles conversation transcript management."""

        # Validate transcript data before compaction
        if not transcript_data or not isinstance(transcript_data, dict):
            return HookResult(
                exit_code=2,
                message="Invalid transcript data for compaction",
                data={"transcript_invalid": True}
            )

        # Check if important data would be lost
        important_keys = ["specialization_results", "performance_metrics", "error_logs"]
        for key in important_keys:
            if key in transcript_data:
                # Backup important data before compaction
                self._backup_important_data(agent_type, key, transcript_data[key])

        # Log compaction attempt
        compaction_log = {
            "timestamp": time.time(),
            "agent_type": agent_type,
            "transcript_size": len(str(transcript_data)),
            "compaction_config": compaction_config
        }

        compaction_file = self.hook_manager.logs_dir / "transcript_compactions.json"

        if compaction_file.exists():
            with open(compaction_file, 'r') as f:
                compactions = json.load(f)
        else:
            compactions = []

        compactions.append(compaction_log)

        with open(compaction_file, 'w') as f:
            json.dump(compactions, f, indent=2)

        return HookResult(
            exit_code=0,
            message=f"Transcript compaction approved for {agent_type}",
            data={"compaction_approved": True, "backup_created": True}
        )

    # Helper methods
    def _get_agent_state(self, agent_type: str) -> Dict[str, Any]:
        """Get current state of agent."""
        state_file = self.hook_manager.logs_dir / f"{agent_type}_state.json"

        if state_file.exists():
            with open(state_file, 'r') as f:
                return json.load(f)

        return {"busy": False, "last_activity": time.time()}

    def _check_resource_availability(self, agent_type: str) -> bool:
        """Check if resources are available for agent."""
        # Simple resource check - could be enhanced
        return True

    def _log_delegation_attempt(self, agent_type: str, task_id: str,
                              context: Dict[str, Any]) -> None:
        """Log delegation attempt."""
        delegation_log = {
            "timestamp": time.time(),
            "agent_type": agent_type,
            "task_id": task_id,
            "context_size": len(str(context))
        }

        log_file = self.hook_manager.logs_dir / "delegation_attempts.json"

        if log_file.exists():
            with open(log_file, 'r') as f:
                logs = json.load(f)
        else:
            logs = []

        logs.append(delegation_log)

        with open(log_file, 'w') as f:
            json.dump(logs, f, indent=2)

    def _validate_ninja_safety(self, command: str) -> bool:
        """Validate ninja command safety."""
        # Allow safe ninja commands
        safe_patterns = ["ninja autonomous_agents", "ninja install_target", "ninja test_specialization"]

        for pattern in safe_patterns:
            if pattern in command:
                return True

        return False

    def _track_file_creation(self, agent_type: str, file_path: str) -> None:
        """Track files created by agents."""
        creation_log = {
            "timestamp": time.time(),
            "agent_type": agent_type,
            "file_path": file_path
        }

        file_tracking = self.hook_manager.logs_dir / "file_creations.json"

        if file_tracking.exists():
            with open(file_tracking, 'r') as f:
                logs = json.load(f)
        else:
            logs = []

        logs.append(creation_log)

        with open(file_tracking, 'w') as f:
            json.dump(logs, f, indent=2)

    def _log_command_failure(self, agent_type: str, tool_args: Dict[str, Any],
                           result: Any) -> None:
        """Log failed bash commands."""
        failure_log = {
            "timestamp": time.time(),
            "agent_type": agent_type,
            "command": tool_args.get("command", ""),
            "result": str(result)[:200]  # Truncate long results
        }

        failure_file = self.hook_manager.logs_dir / "command_failures.json"

        if failure_file.exists():
            with open(failure_file, 'r') as f:
                failures = json.load(f)
        else:
            failures = []

        failures.append(failure_log)

        with open(failure_file, 'w') as f:
            json.dump(failures, f, indent=2)

    def _handle_error_notification(self, agent_type: str, message: str,
                                 data: Dict[str, Any]) -> None:
        """Handle error notifications."""
        # Could implement error escalation, retries, etc.
        pass

    def _handle_warning_notification(self, agent_type: str, message: str,
                                   data: Dict[str, Any]) -> None:
        """Handle warning notifications."""
        # Could implement warning tracking, thresholds, etc.
        pass

    def _should_retry_task(self, task_id: str, context: Dict[str, Any]) -> bool:
        """Determine if task should be retried."""
        # Simple retry logic - could be enhanced
        retry_count = context.get("retry_count", 0)
        return retry_count < 3

    def _summarize_context(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Create summary of context for logging."""
        return {
            "keys": list(context.keys()),
            "size": len(str(context)),
            "has_results": "results" in context
        }

    def _process_completion_artifacts(self, agent_type: str,
                                    completion_result: Dict[str, Any]) -> None:
        """Process artifacts from agent completion."""
        # Could handle file outputs, reports, etc.
        pass

    def _get_next_agent_in_chain(self, agent_type: str,
                               completion_result: Dict[str, Any]) -> Optional[str]:
        """Get next agent in processing chain."""
        chain = {
            "pattern_analyzer": "specialization_detector",
            "specialization_detector": "test_runner",
            "test_runner": None  # End of chain
        }
        return chain.get(agent_type)

    def _queue_next_agent_task(self, next_agent: str,
                             previous_result: Dict[str, Any]) -> None:
        """Queue task for next agent in chain."""
        # Could implement task queueing
        pass

    def _backup_important_data(self, agent_type: str, data_key: str,
                             data_value: Any) -> None:
        """Backup important data before transcript compaction."""
        backup_dir = self.hook_manager.logs_dir / "backups"
        backup_dir.mkdir(exist_ok=True)

        backup_file = backup_dir / f"{agent_type}_{data_key}_{int(time.time())}.json"

        with open(backup_file, 'w') as f:
            json.dump({
                "agent_type": agent_type,
                "data_key": data_key,
                "data_value": data_value,
                "backed_up_at": time.time()
            }, f, indent=2)