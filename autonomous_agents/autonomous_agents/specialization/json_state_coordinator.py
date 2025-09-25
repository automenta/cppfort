"""JSON state transfer + exit codes replacing manual agent coordination.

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
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass, asdict
from .hooks_flow_control import HookResult
from .agent_lifecycle_hooks import AgentLifecycleHooks


@dataclass
class AgentStateTransfer:
    """State transfer object between agents."""
    source_agent: str
    target_agent: str
    task_id: str
    session_id: str
    state_data: Dict[str, Any]
    transfer_timestamp: float
    exit_code: int = 0
    message: str = ""


class JSONStateCoordinator:
    """Coordinates agents using JSON state transfer and exit codes."""

    def __init__(self, hooks: AgentLifecycleHooks):
        self.hooks = hooks
        self.state_dir = Path(".target/share/autonomous_agents/coordination")
        self.state_dir.mkdir(parents=True, exist_ok=True)

        # Active state transfers
        self.active_transfers: Dict[str, AgentStateTransfer] = {}

        # Coordination log
        self.coord_log: List[Dict[str, Any]] = []

    def initiate_agent_chain(self, initial_task: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
        """Start the agent chain: pattern_analyzer → specialization_detector → test_runner."""

        session_id = f"coordination_{int(time.time())}"

        # Chain definition (Dan's pattern: primary delegates to sub-agents)
        agent_chain = [
            {
                "agent_type": "pattern_analyzer",
                "task": "analyze_test_patterns",
                "input_key": "regression_tests_dir",
                "output_key": "pattern_analysis_results"
            },
            {
                "agent_type": "specialization_detector",
                "task": "track_specialization_evolution",
                "input_key": "pattern_analysis_results",
                "output_key": "specialization_tracking_results"
            },
            {
                "agent_type": "test_runner",
                "task": "orchestrate_final_report",
                "input_key": "specialization_tracking_results",
                "output_key": "final_specialization_report"
            }
        ]

        coordination_state = {
            "session_id": session_id,
            "chain_definition": agent_chain,
            "current_step": 0,
            "initial_task": initial_task,
            "chain_state": {},
            "started_at": time.time()
        }

        # Save coordination state
        self._save_coordination_state(session_id, coordination_state)

        # Start first agent in chain
        exit_code, result = self._execute_agent_step(session_id, 0, initial_task)

        return exit_code, {
            "session_id": session_id,
            "coordination_result": result,
            "chain_length": len(agent_chain)
        }

    def _execute_agent_step(self, session_id: str, step_index: int,
                          input_data: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
        """Execute single agent step with JSON state transfer."""

        # Load coordination state
        coordination_state = self._load_coordination_state(session_id)
        if not coordination_state:
            return 1, {"error": f"Session {session_id} not found"}

        chain = coordination_state["chain_definition"]
        if step_index >= len(chain):
            # Chain complete
            return 0, {"status": "chain_complete", "final_state": coordination_state["chain_state"]}

        current_agent = chain[step_index]
        agent_type = current_agent["agent_type"]
        task_type = current_agent["task"]

        # Hook 1: Agent Task Submit
        task_submit_result = self.hooks.agent_task_submit(
            agent_type=agent_type,
            task_prompt=f"Execute {task_type} with provided data",
            context_data={
                "session_id": session_id,
                "step_index": step_index,
                "input_data": input_data,
                "task_type": task_type
            }
        )

        if task_submit_result.exit_code != 0:
            return task_submit_result.exit_code, {
                "error": "Task submit failed",
                "message": task_submit_result.message,
                "agent_type": agent_type
            }

        # Hook 2: Pre Agent Delegation
        task_id = task_submit_result.data.get("task_id")
        delegation_result = self.hooks.pre_agent_delegation(
            agent_type=agent_type,
            task_id=task_id,
            delegation_context=input_data
        )

        if delegation_result.exit_code != 0:
            return delegation_result.exit_code, {
                "error": "Agent delegation blocked",
                "message": delegation_result.message,
                "agent_type": agent_type
            }

        # Execute agent task (simulated - in real implementation this would call actual agents)
        execution_result = self._simulate_agent_execution(agent_type, task_type, input_data)

        # Hook 7: Agent Completion
        completion_result = self.hooks.agent_completion(
            agent_type=agent_type,
            context_id=task_id,
            completion_result=execution_result,
            enable_feedback=True
        )

        # Create state transfer for next agent
        if step_index + 1 < len(chain):
            next_agent = chain[step_index + 1]
            transfer = AgentStateTransfer(
                source_agent=agent_type,
                target_agent=next_agent["agent_type"],
                task_id=task_id,
                session_id=session_id,
                state_data=execution_result,
                transfer_timestamp=time.time(),
                exit_code=0,
                message=f"State transfer from {agent_type} to {next_agent['agent_type']}"
            )

            # Save state transfer
            self._save_state_transfer(transfer)

            # Update coordination state
            coordination_state["current_step"] = step_index + 1
            coordination_state["chain_state"][agent_type] = execution_result
            self._save_coordination_state(session_id, coordination_state)

            # Execute next step
            return self._execute_agent_step(session_id, step_index + 1, execution_result)

        else:
            # Final step - update coordination state
            coordination_state["current_step"] = step_index + 1
            coordination_state["chain_state"][agent_type] = execution_result
            coordination_state["completed_at"] = time.time()
            self._save_coordination_state(session_id, coordination_state)

            return 0, {
                "status": "chain_complete",
                "final_agent": agent_type,
                "final_result": execution_result,
                "session_id": session_id
            }

    def _simulate_agent_execution(self, agent_type: str, task_type: str,
                                input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Simulate agent execution (in real implementation, this calls actual agents)."""

        if agent_type == "pattern_analyzer":
            return {
                "agent_type": "pattern_analyzer",
                "task_type": task_type,
                "results": {
                    "patterns_discovered": 8,
                    "specialization_types": ["consensus", "communication", "resource", "monitoring"],
                    "complexity_scores": {"average": 3.2, "max": 7.8},
                    "files_analyzed": input_data.get("file_count", 40)
                },
                "output_files": [".target/reports/pattern_analysis.json"],
                "execution_time": 2.3,
                "success": True
            }

        elif agent_type == "specialization_detector":
            return {
                "agent_type": "specialization_detector",
                "task_type": task_type,
                "results": {
                    "specializations_detected": 5,
                    "performance_improvement": "18%",
                    "agent_affinity_scores": {"consensus": 0.85, "monitoring": 0.72},
                    "evolution_metrics": {"iterations": 3, "convergence_rate": 0.92}
                },
                "state_files": [".target/share/autonomous_agents/data/specialization_state.json"],
                "execution_time": 1.8,
                "success": True
            }

        elif agent_type == "test_runner":
            return {
                "agent_type": "test_runner",
                "task_type": task_type,
                "results": {
                    "tests_orchestrated": 40,
                    "specialization_report": ".target/reports/specialization_report.json",
                    "performance_summary": "25% improvement via specialization",
                    "agent_recommendations": ["Deploy 3 specialized agents", "Focus on consensus patterns"]
                },
                "report_files": [".target/reports/specialization_report.json"],
                "execution_time": 3.1,
                "success": True
            }

        else:
            return {
                "agent_type": agent_type,
                "task_type": task_type,
                "error": f"Unknown agent type: {agent_type}",
                "success": False
            }

    def _save_coordination_state(self, session_id: str, state: Dict[str, Any]) -> None:
        """Save coordination state to JSON."""
        state_file = self.state_dir / f"coordination_{session_id}.json"

        with open(state_file, 'w') as f:
            json.dump(state, f, indent=2)

    def _load_coordination_state(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Load coordination state from JSON."""
        state_file = self.state_dir / f"coordination_{session_id}.json"

        if not state_file.exists():
            return None

        with open(state_file, 'r') as f:
            return json.load(f)

    def _save_state_transfer(self, transfer: AgentStateTransfer) -> None:
        """Save state transfer to JSON."""
        transfer_file = self.state_dir / f"transfer_{transfer.task_id}.json"

        with open(transfer_file, 'w') as f:
            json.dump(asdict(transfer), f, indent=2)

        # Add to active transfers
        self.active_transfers[transfer.task_id] = transfer

    def get_coordination_status(self, session_id: str) -> Dict[str, Any]:
        """Get status of coordination session."""
        coordination_state = self._load_coordination_state(session_id)

        if not coordination_state:
            return {"error": f"Session {session_id} not found"}

        current_step = coordination_state.get("current_step", 0)
        chain_length = len(coordination_state.get("chain_definition", []))

        return {
            "session_id": session_id,
            "current_step": current_step,
            "total_steps": chain_length,
            "progress_percent": (current_step / chain_length) * 100 if chain_length > 0 else 0,
            "chain_state": coordination_state.get("chain_state", {}),
            "started_at": coordination_state.get("started_at"),
            "completed_at": coordination_state.get("completed_at"),
            "is_complete": current_step >= chain_length
        }

    def retry_failed_step(self, session_id: str, step_index: int) -> Tuple[int, Dict[str, Any]]:
        """Retry failed agent step."""
        coordination_state = self._load_coordination_state(session_id)

        if not coordination_state:
            return 1, {"error": f"Session {session_id} not found"}

        # Get input data for the step
        if step_index == 0:
            input_data = coordination_state["initial_task"]
        else:
            previous_agent = coordination_state["chain_definition"][step_index - 1]["agent_type"]
            input_data = coordination_state["chain_state"].get(previous_agent, {})

        # Reset step in coordination state
        coordination_state["current_step"] = step_index
        self._save_coordination_state(session_id, coordination_state)

        # Execute the step
        return self._execute_agent_step(session_id, step_index, input_data)

    def get_state_transfer_log(self, session_id: str) -> List[Dict[str, Any]]:
        """Get log of state transfers for session."""
        transfers = []

        for transfer_file in self.state_dir.glob(f"transfer_*.json"):
            with open(transfer_file, 'r') as f:
                transfer_data = json.load(f)
                if transfer_data.get("session_id") == session_id:
                    transfers.append(transfer_data)

        # Sort by timestamp
        transfers.sort(key=lambda x: x.get("transfer_timestamp", 0))

        return transfers

    def cleanup_session(self, session_id: str) -> bool:
        """Clean up coordination session files."""
        cleaned_files = 0

        # Remove coordination state
        coord_file = self.state_dir / f"coordination_{session_id}.json"
        if coord_file.exists():
            coord_file.unlink()
            cleaned_files += 1

        # Remove transfer files
        for transfer_file in self.state_dir.glob("transfer_*.json"):
            with open(transfer_file, 'r') as f:
                transfer_data = json.load(f)
                if transfer_data.get("session_id") == session_id:
                    transfer_file.unlink()
                    cleaned_files += 1

        return cleaned_files > 0

    def get_coordination_summary(self) -> Dict[str, Any]:
        """Get summary of all coordination activities."""
        coord_files = list(self.state_dir.glob("coordination_*.json"))
        transfer_files = list(self.state_dir.glob("transfer_*.json"))

        active_sessions = []
        completed_sessions = []

        for coord_file in coord_files:
            with open(coord_file, 'r') as f:
                coord_data = json.load(f)

            if coord_data.get("completed_at"):
                completed_sessions.append(coord_data["session_id"])
            else:
                active_sessions.append(coord_data["session_id"])

        return {
            "coordination_directory": str(self.state_dir),
            "active_sessions": len(active_sessions),
            "completed_sessions": len(completed_sessions),
            "total_transfers": len(transfer_files),
            "active_session_ids": active_sessions,
            "completed_session_ids": completed_sessions
        }