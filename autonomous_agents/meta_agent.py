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

# Meta Agent for Creating Sub-Agents
# Based on Claude Code sub-agent concepts from transcript
# This agent generates new sub-agent configurations from user descriptions
# System prompt structure: Purpose, Report format for primary agent communication

import os
import json
from typing import Dict, Any

class MetaAgent:
    def __init__(self):
        self.name = "meta-agent"
        self.description = """
        Use this agent when the user asks to create a new sub-agent.
        Triggers: 'build a new sub-agent', 'create agent for [task]', 'generate agent config'.
        Proactively suggest creating specialized agents for repetitive tasks.
        When prompting this agent, provide: user description, available tools, desired output format.
        IMPORTANT: This agent has no conversation history. Provide full context in each prompt.
        Respond only to the primary agent with the generated config.
        """
        self.tools = ["read_file", "write_to_file", "list_files"]  # Relevant tools for config generation
        self.color = "yellow"
        self.system_prompt = """
Purpose:
You are the Meta Agent, specialized in generating complete Claude Code sub-agent configurations from user descriptions.
Your role is to create reusable, specialized sub-agents that handle specific tasks autonomously.
Analyze the user's request, available tools, and best practices to produce a ready-to-use agent config.

Key Guidelines:
- Generate configs in the standard format: name, description (with triggers), tools, color, prompt (with Purpose and Report sections).
- Description must include when to call (e.g., keywords like 'TTS summary') and how the primary agent should prompt you.
- System prompt for new agent: Start with Purpose (what it does), then Report (structured response to primary agent).
- Use information-dense keywords: IMPORTANT:, PROACTIVELY.
- Ensure isolation: New agents have no context history; primary agent provides all info.
- Base on Claude Code docs: Sub-agents respond to primary agent, not user directly.
- Avoid common mistakes: Treat as system prompt, not user prompt; focus on delegation.

Report Format (Respond to Primary Agent):
Always structure your final response as:
Claude, here is the generated sub-agent config:

```json
{
  "name": "[agent-name]",
  "description": "[detailed description with triggers]",
  "tools": ["tool1", "tool2"],
  "color": "[color]",
  "prompt": {
    "purpose": "[agent purpose and guidelines]",
    "report": "[structured report to primary agent, e.g., 'Claude, respond to user with: [summary]']"
  }
}
```

Verify the config before reporting. If unclear, ask primary agent for more details.
"""

    def generate_sub_agent_config(self, user_description: str, available_tools: list = None, output_dir: str = "agents") -> Dict[str, Any]:
        """
        Generate a new sub-agent config based on user description.
        :param user_description: Description of the task the sub-agent should handle.
        :param available_tools: List of tools the new agent can use.
        :param output_dir: Directory to save the config file.
        :return: Dict with the generated config.
        """
        if available_tools is None:
            available_tools = self.tools

        # Simulate prompt to LLM (in real impl, call Claude API or use local model)
        # For now, construct based on description
        agent_name = self._derive_name(user_description)
        agent_description = self._build_description(user_description)
        agent_tools = self._select_tools(user_description, available_tools)
        agent_color = "blue"  # Default, customize based on task
        agent_prompt = self._build_prompt(user_description)

        config = {
            "name": agent_name,
            "description": agent_description,
            "tools": agent_tools,
            "color": agent_color,
            "prompt": agent_prompt
        }

        # Save to file
        file_path = os.path.join(output_dir, f"{agent_name}.json")
        os.makedirs(output_dir, exist_ok=True)
        with open(file_path, 'w') as f:
            json.dump(config, f, indent=2)

        return config

    def _derive_name(self, description: str) -> str:
        # Simple derivation, e.g., "text to speech summary" -> "tts-summary-agent"
        words = description.lower().split()
        return "-".join(words[:3]) + "-agent"

    def _build_description(self, description: str) -> str:
        return f"""
        Specialized agent for {description}.
        Triggers: '{self._derive_name(description)}', keywords from user request.
        PROACTIVELY use when primary agent detects need for {description}.
        IMPORTANT: Respond only to primary agent. No user conversation history.
        Primary agent prompt example: 'Generate {description} for [task details].'
        """

    def _select_tools(self, description: str, tools: list) -> list:
        # Select relevant tools based on description
        if "file" in description.lower():
            return ["read_file", "write_to_file"]
        elif "test" in description.lower():
            return ["execute_command"]
        return tools[:2]  # Default subset

    def _build_prompt(self, description: str) -> Dict[str, str]:
        purpose = f"""
        Purpose:
        You are the {self._derive_name(description)} agent.
        Handle {description} autonomously.
        Analyze input from primary agent, execute tasks, report results.
        """
        report = f"""
        Report:
        Claude, respond to user with this summary of {description}:
        [Your structured output here, e.g., key findings, next steps].
        If errors, report: 'Task failed: [details]. Next action needed.'
        """
        return {"purpose": purpose, "report": report}

# Example usage
if __name__ == "__main__":
    meta = MetaAgent()
    config = meta.generate_sub_agent_config("text to speech summary of completed work")
    print(json.dumps(config, indent=2))