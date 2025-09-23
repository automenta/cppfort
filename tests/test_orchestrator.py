"""Tests for MCP Orchestrator with agent sequencing."""

import pytest
from unittest.mock import AsyncMock, patch
from lcel_mcp_iterator.mcp.orchestrator import Cpp2Orchestrator
from lcel_mcp_iterator.mcp.session import MCPSession
from lcel_mcp_iterator.trace.schemas import TraceUnit, TraceType
from lcel_mcp_iterator.agents.regression_agent import RegressionHypothesis
import asyncio

@pytest.fixture
def session():
    """Fixture for session."""
    return MCPSession("test_session", cpp2_mode=True)

@pytest.fixture
def orchestrator(session):
    """Fixture for orchestrator."""
    return Cpp2Orchestrator(session)

@pytest.fixture
def mock_trace():
    """Mock trace."""
    return TraceUnit(
        session_id="test",
        agent_id="mock",
        trace_type=TraceType.ANALYSIS,
        content="Mock trace",
        cpp2_tokens=[{"type": "MOCK"}],
        cpp2_ast={"mock": "ast"},
        cpp2_emissions=["mock emission"],
        cpp2_hashes={"mock": "hash"}
    )

class TestCpp2Orchestrator:
    """Tests for Cpp2Orchestrator."""
    @pytest.mark.asyncio
    async def test_run_sequence(self, orchestrator, mock_trace):
        """Test running a sequence."""
        with patch.object(orchestrator, '_run_agent', new_callable=AsyncMock) as mock_run:
            mock_run.side_effect = [
                [{"issue": "test"} ],  # parser
                [{"fix": "test"} ],    # emitter
                [RegressionHypothesis(regression_id="test", confidence=0.9, suggested_fix="fix")]  # regression
            ]
            
            outputs = await orchestrator.run_sequence('regression_flow', mock_trace, "test_reg")
            assert len(outputs) == 3
            assert 'parser' in outputs
            assert 'regression' in outputs
            mock_run.assert_called()

    @pytest.mark.asyncio
    async def test_run_full_regression_flow(self, orchestrator):
        """Test full regression flow."""
        with patch.object(orchestrator, 'run_sequence', new_callable=AsyncMock) as mock_sequence:
            mock_sequence.return_value = {"regression": [RegressionHypothesis(confidence=0.8)]}
            
            outputs = await orchestrator.run_full_regression_flow("full_reg")
            assert "regression" in outputs
            mock_sequence.assert_called_with('full_debug', ANY, "full_reg")

    @pytest.mark.asyncio
    async def test_run_validation(self, orchestrator, mock_trace):
        """Test validation run."""
        hypotheses = [RegressionHypothesis(regression_id="val", confidence=0.9)]
        
        with patch.object(orchestrator.regression_agent, 'test_hypotheses', new_callable=AsyncMock) as mock_test:
            mock_test.return_value = [{"validation": {"success": True}}]
            
            await orchestrator._run_validation(hypotheses, mock_trace)
            assert "validation_results" in mock_trace.metadata
            mock_test.assert_called_once()

    def test_get_available_sequences(self, orchestrator):
        """Test getting sequences."""
        sequences = orchestrator.get_available_sequences()
        assert 'regression_flow' in sequences
        assert len(sequences['regression_flow']) == 3
        assert 'full_debug' in sequences

    def test_error_handling(self, orchestrator):
        """Test error handling in sequence."""
        with pytest.raises(ValueError):
            orchestrator.get_agent("unknown")  # From _run_agent

        # Test sequence error
        with patch.object(orchestrator, '_run_agent', side_effect=Exception("Agent error")):
            with pytest.raises(Exception):
                asyncio.run(orchestrator.run_sequence('ast_diagnosis'))

    @pytest.mark.asyncio
    async def test_persistence(self, orchestrator, mock_trace):
        """Test state persistence after sequence."""
        with patch.object(orchestrator, '_run_agent', new_callable=AsyncMock) as mock_run:
            mock_run.return_value = [{"test_output": "data"}]
            
            outputs = await orchestrator.run_sequence('ast_diagnosis', mock_trace)
            # Check session state updated
            assert 'agent_outputs' in orchestrator.session.state
            assert 'parser' in orchestrator.session.state['agent_outputs']
            assert len(orchestrator.session.state['traces']) > 0

# Integration test placeholder (requires real LLM)
@pytest.mark.skip("Requires API keys for full integration")
@pytest.mark.asyncio
async def test_full_integration(orchestrator):
    """Full integration test (skipped)."""
    pass

if __name__ == "__main__":
    pytest.main([__file__, "-v"])