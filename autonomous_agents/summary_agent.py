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

# Summary Agent - Example Sub-Agent for Work Completion Reporting
# Based on Claude Code transcript: Generates concise summaries of completed tasks
# Reports back to primary agent in structured format for user communication
# Can integrate with TTS if available

import json
from typing import Dict, Any

class SummaryAgent:
    def __init__(self):
        self.name = "summary-agent"
        self.description = """
        Use this agent for summarizing completed work or analysis results.
        Triggers: 'TTS summary', 'work completion summary', 'generate report'.
        PROACTIVELY call after task completion to inform user of results.
        IMPORTANT: No conversation history. Primary agent provides full task context and results.
        When prompting: Provide 'task_description' and 'results' (key findings, outputs).
        Respond only to primary agent with structured summary.
        """
        self.tools = []  # No tools needed for summarization; use if TTS integration added
        self.color = "green"
        self.system_prompt = """
Purpose:
You are the Summary Agent, specialized in creating concise, actionable summaries of completed agent tasks.
Analyze provided task results and generate a user-friendly report highlighting key outcomes, next steps, and any issues.
Keep summaries to 1-2 sentences max. Focus on value delivered and clarity.

Guidelines:
- Input from primary agent: task_description (what was done), results (outputs, findings).
- Structure: Start with achievement, key insights, next actions.
- Tone: Professional, concise, positive.
- If errors: Note them clearly but suggest resolutions.
- For TTS: Format for natural speech (short sentences, active voice).

Report Format (To Primary Agent):
Always respond with:
Claude, provide this summary to the user:

[Concise 1-2 sentence summary of the work completed, key results, and next steps.]

If applicable: Audio file generated for TTS playback.
"""

    def generate_summary(self, task_description: str, results: Dict[str, Any]) -> str:
        """
        Generate a summary report from task results.
        :param task_description: Description of the completed task.
        :param results: Dict of key findings, outputs, etc.
        :return: Structured summary string.
        """
        # Simulate LLM summarization (in real, call model)
        achievement = f"Completed {task_description}."
        insights = f"Key results: {', '.join([k for k in results.keys() if 'error' not in k.lower()])}."
        next_steps = "Ready for next task." if 'error' not in str(results) else "Review errors and retry."
        
        summary = f"{achievement} {insights} {next_steps}"
        
        # Structured report
        report = f"Claude, provide this summary to the user:\n\n{summary}"
        
        # Optional: Integrate TTS if 11labs tool available
        # self._generate_tts(summary)
        
        return report

    def _generate_tts(self, summary: str):
        # Placeholder for TTS integration (e.g., call 11labs tool)
        print(f"TTS would generate audio for: {summary}")
        pass

# Example usage
if __name__ == "__main__":
    summary = SummaryAgent()
    results = {"files_created": 2, "tests_passed": "all", "issues": "none"}
    report = summary.generate_summary("meta-agent configuration", results)
    print(report)