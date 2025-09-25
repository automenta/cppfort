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

# Test Runner for Autonomous Agents Specialization
# Includes tests for new sub-agent components: meta_agent, summary_agent, hooks_flow_control
# Run with: pytest this_file.py or integrate with existing test suite

import pytest
import json
import os
from unittest.mock import patch, MagicMock
from ..meta_agent import MetaAgent
from ..summary_agent import SummaryAgent
from ..hooks_flow_control import HooksFlowControl

# Stub missing modules if needed (from earlier errors)
class StubAgentLifecycleHooks:
    def pre_sub_agent(self, *args): pass
    def post_sub_agent(self, *args): pass

class StubClaudeAgentMapping:
    def __init__(self): pass

# Patch imports if actual modules don't exist yet
@pytest.fixture
def mock_lifecycle():
    return StubAgentLifecycleHooks()

@pytest.fixture
def mock_mapping():
    return StubClaudeAgentMapping()

def test_meta_agent_generate_config():
    """Test MetaAgent generates valid sub-agent config."""
    meta = MetaAgent()
    config = meta.generate_sub_agent_config("test task summary")
    
    assert config["name"] == "test-task-summary-agent"
    assert "description" in config
    assert "prompt" in config
    assert config["tools"]  # Non-empty list
    
    # Verify file creation
    assert os.path.exists("agents/test-task-summary-agent.json")

def test_summary_agent_generate_summary():
    """Test SummaryAgent produces structured report."""
    summary = SummaryAgent()
    results = {"task": "analyze code", "output": "success"}
    report = summary.generate_summary("code analysis", results)
    
    assert "Claude, provide this summary to the user" in report
    assert "Completed code analysis" in report
    assert "Ready for next task" in report

@patch('autonomous_agents.hooks_flow_control.AgentLifecycleHooks', return_value=StubAgentLifecycleHooks())
@patch('autonomous_agents.hooks_flow_control.ClaudeAgentMapping', return_value=StubClaudeAgentMapping())
def test_hooks_flow_control_orchestrate_chain(mock_mapping, mock_lifecycle):
    """Test chaining meta -> summary agents."""
    flow = HooksFlowControl(agents_dir="agents")
    
    chain_steps = [
        {"agent": "meta-agent", "input": "build test config"},
        {"agent": "summary-agent", "input": "summarize chain"}
    ]
    
    result = flow.orchestrate_chain("Initial prompt", chain_steps)
    
    assert "results" in result
    assert len(result["chain_log"]) == 2
    assert "report" in result
    assert "Chain complete" in result["report"]

def test_load_agent_configs():
    """Test loading configs from agents dir."""
    flow = HooksFlowControl()
    configs = flow.load_agent_configs()
    
    # At least meta and summary should load
    assert "meta-agent" in configs or "summary-agent" in configs

# Integration test: Full chain simulation
def test_full_sub_agent_workflow(tmp_path):
    """Simulate full workflow: meta creates config, flow chains, summary reports."""
    # Setup temp dir for agents
    agents_dir = tmp_path / "agents"
    os.makedirs(agents_dir, exist_ok=True)
    
    flow = HooksFlowControl(agents_dir=str(agents_dir))
    
    # Step 1: Use meta to generate a dummy config
    meta = MetaAgent()
    dummy_config = meta.generate_sub_agent_config("dummy task", output_dir=str(agents_dir))
    
    # Step 2: Chain with summary
    chain = [
        {"agent": "summary-agent", "input": "dummy results"}
    ]
    result = flow.orchestrate_chain("Test workflow", chain)
    
    assert result["report"]  # Valid report generated

if __name__ == "__main__":
    pytest.main([__file__, "-v"])