"""Tests for RegressionAgent implementation."""

import pytest
import json
from unittest.mock import AsyncMock, patch, mock_open
from lcel_mcp_iterator.agents.regression_agent import RegressionAgent, RegressionHypothesis, ValidationResult
from lcel_mcp_iterator.trace.schemas import TraceUnit, TraceType
from lcel_mcp_iterator.trace.collector import TraceCollector
import asyncio
import tempfile
import os

@pytest.fixture
def mock_trace():
    """Mock trace for testing."""
    collector = TraceCollector("test_session")
    trace = asyncio.run(collector.create_trace_unit(
        agent_id="test_agent",
        trace_type=TraceType.ANALYSIS,
        content="Mock regression trace",
        cpp2_tokens=[{"type": "ERROR", "value": "delta"}],
        cpp2_ast={"error": "regression"}
    ))
    return trace

class TestRegressionAgent:
    """Tests for RegressionAgent."""
    def setup_method(self):
        self.agent = RegressionAgent(regression_json_path="mock.json", harness_script="mock_harness.sh")

    @pytest.mark.asyncio
    async def test_generate_hypotheses(self, mock_trace):
        """Test hypothesis generation."""
        with patch.object(self.agent, 'load_regression_delta', return_value={"id": "test_reg", "delta": "test delta", "failing_tests": ["test_fail"]}) as mock_load:
            with patch.object(self.agent.llm, 'ainvoke', new_callable=AsyncMock) as mock_llm:
                mock_llm.return_value = [
                    RegressionHypothesis(
                        regression_id="test_reg",
                        delta_summary="Test delta",
                        hypothesized_cause="Test cause",
                        suggested_fix="Fix code",
                        test_validation="Should pass test_fail",
                        confidence=0.9,
                        evidence_sources=["tokens"]
                    )
                ]
                hypotheses = await self.agent.generate_hypotheses("test_reg", mock_trace)
                assert len(hypotheses) == 1
                assert hypotheses[0].regression_id == "test_reg"
                assert hypotheses[0].confidence == 0.9
                assert len(hypotheses) <= 3  # Top 3 limit

    def test_load_regression_delta(self):
        """Test loading delta with mock file."""
        mock_data = '[{"id": "mock_reg", "delta": "mock data", "passes": 65, "fails": 10}]'
        with patch('builtins.open', mock_open(read_data=mock_data)):
            delta = self.agent.load_regression_delta("mock_reg")
            assert delta["id"] == "mock_reg"
            assert delta["passes"] == 65

        # Test missing file fallback
        with patch('builtins.open', side_effect=FileNotFoundError):
            delta = self.agent.load_regression_delta("missing")
            assert delta["id"] == "missing"
            assert "mock delta" in delta["delta"]

    @patch('subprocess.run')
    async def test_apply_hypothesis(self, mock_run):
        """Test applying hypothesis (simplified)."""
        hypothesis = RegressionHypothesis(
            regression_id="test",
            suggested_fix="new_code",
            affected_files=["test.cpp2"]
        )
        
        # Mock temp dir
        with patch('tempfile.TemporaryDirectory') as mock_temp:
            mock_dir = mock_temp.return_value.__enter__.return_value
            mock_dir.name = "/mock/temp"
            
            diff, temp_dir = await self.agent.apply_hypothesis(hypothesis)
            assert diff is not None
            assert temp_dir == "/mock/temp"
            mock_run.assert_not_called()  # No subprocess in apply

    @patch('subprocess.run')
    async def test_validate_hypothesis(self, mock_run):
        """Test validation with mock harness."""
        hypothesis = RegressionHypothesis(regression_id="test")
        temp_dir = "/mock/temp"
        
        mock_output = json.dumps({
            "passes": 70,
            "fails": 5,
            "fixed_tests": ["fixed_test1"],
            "remaining_fails": ["still_fail"]
        })
        mock_run.return_value = type('obj', (object,), {
            'returncode': 0,
            'stdout': mock_output,
            'stderr': ''
        })()
        
        result = await self.agent.validate_hypothesis(hypothesis, temp_dir)
        assert result.after_passes == 70
        assert result.delta == 5  # Assuming before=65 from mock
        assert result.success is True
        mock_run.assert_called_once_with(
            ["mock_harness.sh"],
            cwd=temp_dir,
            capture_output=True,
            text=True,
            timeout=30
        )

        # Test failure
        mock_run.return_value.returncode = 1
        mock_run.return_value.stdout = "{}"
        result = await self.agent.validate_hypothesis(hypothesis, temp_dir)
        assert not result.success

    @pytest.mark.asyncio
    async def test_test_hypotheses(self, mock_trace):
        """Test full hypothesis testing loop."""
        hypotheses = [
            RegressionHypothesis(regression_id="h1", suggested_fix="fix1", affected_files=["file1.cpp2"], confidence=0.9),
            RegressionHypothesis(regression_id="h2", suggested_fix="fix2", affected_files=["file2.cpp2"], confidence=0.8)
        ]
        
        with patch.object(self.agent, 'apply_hypothesis', new_callable=AsyncMock) as mock_apply:
            mock_apply.return_value = ("mock_diff", "/mock/temp")
        with patch.object(self.agent, 'validate_hypothesis', new_callable=AsyncMock) as mock_validate:
            mock_validate.return_value = ValidationResult(before_passes=65, after_passes=70, delta=5, fixed_tests=["test1"], remaining_fails=[], success=True)
            
            results = await self.agent.test_hypotheses(hypotheses, mock_trace)
            assert len(results) == 2
            assert results[0]["validation"].success is True
            # Check trace updated
            assert "hypothesis_results" in mock_trace.metadata
            assert len(mock_trace.metadata["hypothesis_results"]) == 2

    def test_generate_diff(self):
        """Test diff generation."""
        original = ["line1\n", "line2\n", "line3\n"]
        modified = ["line1\n", "new line2\n", "line3\n"]
        
        # Mock files
        with patch('builtins.open') as mock_file:
            mock_file.side_effect = [original, modified]
            diff = self.agent.generate_diff("test.cpp2", ".", "/temp")
            assert "+ new line2" in diff
            assert "@@ " in diff  # Unified diff header

# Run tests with pytest
if __name__ == "__main__":
    pytest.main([__file__, "-v"])