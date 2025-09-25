# Copyright (C) 2025 CppFort Trustless Compiler Project
# 
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
# 
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
# 
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

# Hooks Flow Control - Orchestration for Sub-Agent Chaining
# Implements primary agent delegation to sub-agents based on transcript concepts
# Supports chaining: primary -> sub1 -> primary -> sub2 -> user report
# Integrates with existing specialization framework

import json
import os
from typing import Dict, List, Callable, Any
from .agent_lifecycle_hooks import AgentLifecycleHooks  # Assume exists or stub
from .claude_agent_mapping import ClaudeAgentMapping  # Assume exists or stub

class HooksFlowControl:
    def __init__(self, agents_dir: str = "agents"):
        self.agents_dir = agents_dir
        self.agent_mapping = ClaudeAgentMapping()  # Loads agent configs
        self.lifecycle_hooks = AgentLifecycleHooks()
        self.chain_log = []  # For debugging multi-agent flows

    def orchestrate_chain(self, primary_prompt: str, chain_steps: List[Dict[str, str]]) -> Dict[str, Any]:
        """
        Orchestrate a chain of sub-agents.
        :param primary_prompt: Initial user prompt to primary agent.
        :param chain_steps: List of steps, e.g., [{'agent': 'meta-agent', 'input': 'build summary'}, ...]
        :return: Final results dict with chain log.
        """
        context = {"primary_prompt": primary_prompt, "current_step": 0}
        results = {}

        for step in chain_steps:
            agent_name = step['agent']
            agent_input = step.get('input', context)

            # Delegate to sub-agent (simulate call)
            sub_result = self._delegate_to_sub_agent(agent_name, agent_input)
            results[agent_name] = sub_result

            # Update context for next step
            context.update({"previous_result": sub_result, "current_step": context["current_step"] + 1})

            # Log chain
            self.chain_log.append({
                "step": context["current_step"],
                "agent": agent_name,
                "input": agent_input,
                "output": sub_result
            })

            # Lifecycle hook: post-sub-agent
            self.lifecycle_hooks.post_sub_agent(agent_name, sub_result)

        # Final report to user via primary
        final_report = self._generate_primary_report(results)
        return {"results": results, "chain_log": self.chain_log, "report": final_report}

    def _delegate_to_sub_agent(self, agent_name: str, agent_input: Any) -> Dict[str, Any]:
        """
        Simulate delegation to sub-agent (in real: call Claude API with system prompt).
        Loads config and executes.
        """
        config_path = os.path.join(self.agents_dir, f"{agent_name}.json")
        if not os.path.exists(config_path):
            raise FileNotFoundError(f"Sub-agent config not found: {config_path}")

        with open(config_path, 'r') as f:
            config = json.load(f)

        # Simulate execution: Use config prompt to "process" input
        # In real impl: Send to Claude with system_prompt = config['prompt']
        simulated_output = {
            "processed": f"Summary of {agent_input} using {agent_name}",
            "key_findings": ["Task completed", "No errors"],
            "next_steps": "Proceed to next agent or user"
        }

        # Lifecycle hook: pre-sub-agent (for logging)
        self.lifecycle_hooks.pre_sub_agent(agent_name, agent_input)

        return simulated_output

    def _generate_primary_report(self, results: Dict[str, Any]) -> str:
        """
        Generate structured report from chain results for primary agent to user.
        Matches transcript's Report format.
        """
        report = "Claude, provide this chain summary to the user:\n\n"
        for agent, res in results.items():
            report += f"- {agent}: {res.get('processed', 'No output')}\n"
        report += "\nChain complete. All steps successful."
        return report

    def load_agent_configs(self) -> Dict[str, Dict]:
        """Load all sub-agent configs from agents_dir."""
        configs = {}
        for file in os.listdir(self.agents_dir):
            if file.endswith('.json'):
                with open(os.path.join(self.agents_dir, file), 'r') as f:
                    name = file[:-5]
                    configs[name] = json.load(f)
        return configs

# Example usage / Integration with specialization_detector
if __name__ == "__main__":
    flow = HooksFlowControl()
    chain = [
        {"agent": "meta-agent", "input": "build summary agent"},
        {"agent": "summary-agent", "input": "summarize chain results"}
    ]
    result = flow.orchestrate_chain("User: Create and test a summary workflow", chain)
    print(json.dumps(result, indent=2))