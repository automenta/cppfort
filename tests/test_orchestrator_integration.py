"""Integration tests for Cpp2Orchestrator full flow."""

import pytest
import asyncio
from unittest.mock import AsyncMock, patch
from lcel_mcp_iterator.mcp.orchestrator import Cpp2Orchestrator
from lcel_mcp_iterator.mcp.session import MCPSession
from lcel_mcp_iterator.trace.schemas import TraceUnit, TraceType
from lcel_mcp_iterator.agents.regression_agent import RegressionHypothesis, ValidationResult
from lcel_mcp_iterator.trace.collector import TraceCollector

@pytest.fixture
def session():
    """Session fixture."""
    return MCPSession("integration_test", cpp2_mode=True)

@pytest.fixture
def orchestrator(session):
    """Orchestrator fixture."""
    return Cpp2Orchestrator(session)

@pytest.fixture
def sample_regression_json():
    """Sample regression data."""
    return {
        "id": "sample_reg_001",
        "delta": "Namespace parsing fail in test_ns.cpp2",
        "failing_tests": ["test_namespace_decl", "test_inner_parse"],
        "compile_status": "fail",
        "passes": 65,
        "fails": 10
    }

class TestOrchestratorIntegration:
    """Integration tests for full orchestrator flow."""
    @pytest.mark.asyncio
    async def test_full_regression_flow_integration(self, orchestrator, sample_regression_json):
        """Test full regression flow with mocks."""
        # Mock agent outputs
        with patch('lcel_mcp_iterator.mcp.orchestrator.registry.sequence_agents', new_callable=AsyncMock) as mock_sequence:
            mock_sequence.return_value = {
                'parser': [{"issue_type": "namespace_mismatch", "confidence": 0.9}],
                'emitter': [{"mismatch_type": "brace_missing", "confidence": 0.8}],
                'regression': [RegressionHypothesis(regression_id="sample_reg_001", confidence=0.85, suggested_fix="Add braces in ns_decl.cpp2")]
            }
            
            with patch.object(orchestrator.regression_agent, 'test_hypotheses', new_callable=AsyncMock) as mock_test:
                mock_test.return_value = [{
                    "hypothesis": RegressionHypothesis(regression_id="sample_reg_001", confidence=0.85),
                    "validation": ValidationResult(before_passes=65, after_passes=75, delta=10, success=True)
                }]
                
                outputs = await orchestrator.run_full_regression_flow("sample_reg_001")
                
                assert len(outputs) == 3
                assert 'regression' in outputs
                assert outputs['regression'][0].confidence == 0.85
                mock_sequence.assert_called_once()
                mock_test.assert_called_once()

    @pytest.mark.asyncio
    async def test_persistence_after_flow(self, orchestrator):
        """Test state persistence after full flow."""
        with patch('lcel_mcp_iterator.mcp.orchestrator.registry.sequence_agents', new_callable=AsyncMock) as mock_sequence:
            mock_sequence.return_value = {'parser': [{"test": "output"}]}
            
            await orchestrator.run_sequence('ast_diagnosis')
            
            state = orchestrator.session.get_state()
            assert 'agent_outputs' in state
            assert 'parser' in state['agent_outputs']
            assert len(state['traces']) > 0
            assert state['mode'] == 'cpp2'

    @pytest.mark.asyncio
    async def test_validation_integration(self, orchestrator):
        """Test validation in flow."""
        hyp = RegressionHypothesis(regression_id="val_test", confidence=0.9, suggested_fix="test_fix")
        trace = TraceUnit(session_id="test", agent_id="test", trace_type=TraceType.REGRESSION)
        
        with patch.object(orchestrator.regression_agent, 'test_hypotheses', new_callable=AsyncMock) as mock_test:
            mock_test.return_value = [{"validation": {"success": True, "delta": 5}}]
            
            await orchestrator._run_validation([hyp], trace)
            
            assert "validation_results" in trace.metadata
            assert trace.metadata["validation_results"][0]["validation"]["success"] is True
            mock_test.assert_called_once()

    def test_sequence_config(self, orchestrator):
        """Test available sequences."""
        sequences = orchestrator.get_available_sequences()
        assert 'full_debug' in sequences
        assert len(sequences['regression_flow']) == 3
        assert 'regression' in sequences['regression_flow']

# Note: For real E2E, would require actual LLM and harness; these use mocks for determinism