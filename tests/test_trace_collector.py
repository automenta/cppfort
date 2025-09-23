"""Unit tests for trace collector and schemas."""

import pytest
from datetime import datetime, timedelta
import asyncio
from unittest.mock import AsyncMock, patch

from lcel_mcp_iterator.trace.schemas import TraceUnit, CorrelationResult, AnalysisResult, LearningResult
from lcel_mcp_iterator.trace.collector import TraceCollector


@pytest.fixture
def sample_trace_unit():
    """Sample trace unit for testing."""
    return TraceUnit(
        session_id="test_session_001",
        agent_id="test_agent",
        trace_type="error",
        metadata={"error_type": "syntax_error"},
        correlation_keys=["test_key"],
        confidence_score=0.85
    )


class TestTraceUnit:
    """Tests for TraceUnit model."""
    
    def test_trace_unit_creation(self, sample_trace_unit):
        """Test basic TraceUnit creation."""
        assert sample_trace_unit.trace_id is not None
        assert sample_trace_unit.session_id == "test_session_001"
        assert sample_trace_unit.agent_id == "test_agent"
        assert sample_trace_unit.trace_type == "error"
        assert isinstance(sample_trace_unit.timestamp, datetime)
        assert sample_trace_unit.duration == 0.0
        assert sample_trace_unit.metadata == {"error_type": "syntax_error"}
        assert sample_trace_unit.correlation_keys == ["test_key"]
        assert sample_trace_unit.confidence_score == 0.85
        assert sample_trace_unit.validation_status == "pending"
    
    def test_trace_unit_validation(self):
        """Test TraceUnit validation."""
        # Valid trace type
        valid_unit = TraceUnit(
            session_id="valid_session",
            agent_id="valid_agent",
            trace_type="decision"
        )
        assert valid_unit.trace_type == "decision"
        
        # Invalid trace type
        with pytest.raises(ValueError):
            TraceUnit(
                session_id="invalid",
                agent_id="invalid_agent",
                trace_type="invalid_type"
            )
        
        # Invalid validation status
        with pytest.raises(ValueError):
            TraceUnit(
                session_id="status_invalid",
                agent_id="agent",
                trace_type="analysis",
                validation_status="invalid_status"
            )
        
        # Confidence score bounds
        with pytest.raises(ValueError):
            TraceUnit(
                session_id="bounds",
                agent_id="agent",
                trace_type="error",
                confidence_score=1.1
            )
    
    def test_trace_unit_serialization(self, sample_trace_unit):
        """Test TraceUnit JSON serialization."""
        json_str = sample_trace_unit.to_json()
        assert isinstance(json_str, str)
        assert '"trace_id"' in json_str
        assert '"session_id": "test_session_001"' in json_str
        
        # Deserialize
        deserialized = TraceUnit.from_json(json_str)
        assert deserialized.trace_id == sample_trace_unit.trace_id
        assert deserialized.session_id == sample_trace_unit.session_id
        assert deserialized.confidence_score == sample_trace_unit.confidence_score


class TestTraceCollector:
    """Tests for TraceCollector."""
    
    @pytest.fixture
    def collector(self):
        """Sample collector for testing."""
        return TraceCollector(session_id="test_session", max_buffer_size=5)
    
    @pytest.mark.asyncio
    async def test_create_trace_unit(self, collector):
        """Test creating a trace unit."""
        trace_unit = await collector.create_trace_unit(
            agent_id="test_agent",
            trace_type="analysis",
            metadata={"test": "data"},
            correlation_keys=["key1"],
            confidence_score=0.9
        )
        
        assert trace_unit.agent_id == "test_agent"
        assert trace_unit.trace_type == "analysis"
        assert trace_unit.metadata == {"test": "data"}
        assert "key1" in trace_unit.correlation_keys
        assert trace_unit.confidence_score == 0.9
        assert trace_unit.validation_status == "pending"
        assert len(collector.trace_buffer) == 1
        assert trace_unit.trace_id in collector.trace_index
    
    @pytest.mark.asyncio
    async def test_collect_trace(self, collector):
        """Test collecting a trace unit."""
        # Create trace
        trace_unit = await collector.create_trace_unit(
            agent_id="collect_agent",
            trace_type="decision"
        )
        
        # Simulate duration
        trace_unit.timestamp = datetime.utcnow() - timedelta(seconds=0.1)
        
        # Collect trace
        collected_id = await collector.collect_trace(trace_unit)
        
        assert collected_id == trace_unit.trace_id
        assert trace_unit.duration > 0.0
        assert trace_unit.validation_status == "validated"
        assert len(collector.trace_buffer) == 1
        assert trace_unit in collector.trace_buffer
    
    @pytest.mark.asyncio
    async def test_get_traces_by_correlation(self, collector):
        """Test retrieving traces by correlation key."""
        # Create traces with correlation
        await collector.create_trace_unit(
            agent_id="corr1",
            trace_type="error",
            correlation_keys=["shared_key"]
        )
        await collector.create_trace_unit(
            agent_id="corr2",
            trace_type="analysis",
            correlation_keys=["shared_key"]
        )
        await collector.create_trace_unit(
            agent_id="no_corr",
            trace_type="decision",
            correlation_keys=["other_key"]
        )
        
        # Collect them
        traces = await collector.get_session_traces()
        for trace in traces:
            await collector.collect_trace(trace)
        
        # Get by correlation
        correlated_traces = await collector.get_traces_by_correlation("shared_key")
        
        assert len(correlated_traces) == 2
        assert all("shared_key" in t.correlation_keys for t in correlated_traces)
        assert len(await collector.get_traces_by_correlation("nonexistent")) == 0
    
    @pytest.mark.asyncio
    async def test_buffer_size_limit(self, collector):
        """Test buffer size limiting."""
        # Create more traces than buffer size
        for i in range(7):
            await collector.create_trace_unit(
                agent_id=f"buffer_agent_{i}",
                trace_type="test"
            )
        
        # Collect them
        traces = await collector.get_session_traces()
        for trace in traces:
            await collector.collect_trace(trace)
        
        # Buffer should be limited to 5
        assert len(collector.trace_buffer) == 5
        assert len(collector.trace_index) == 7  # Index keeps all
    
    def test_buffer_stats(self, collector):
        """Test buffer statistics."""
        stats = collector.get_buffer_stats()
        assert stats['session_id'] == "test_session"
        assert stats['buffer_size'] == 0
        assert stats['max_size'] == 5
        assert stats['unique_traces'] == 0
        
        # Add a trace
        asyncio.run(collector.create_trace_unit("stats_agent", "test"))
        stats = collector.get_buffer_stats()
        assert stats['buffer_size'] == 1
        assert stats['unique_traces'] == 1
    
    @pytest.mark.asyncio
    async def test_clear_buffer(self, collector):
        """Test clearing the buffer."""
        # Add traces
        await collector.create_trace_unit("clear1", "test")
        await collector.create_trace_unit("clear2", "test")
        
        assert len(collector.trace_buffer) == 2
        
        await collector.clear_buffer()
        
        assert len(collector.trace_buffer) == 0
        assert len(collector.trace_index) == 0


class TestExampleUsage:
    """Tests for example trace collection."""
    
    @pytest.mark.asyncio
    async def test_example_trace_collection(self):
        """Test the example trace collection function."""
        traces = await example_trace_collection("example_session")
        
        assert len(traces) == 1
        assert traces[0].session_id == "example_session"
        assert traces[0].agent_id == "parser_agent"
        assert traces[0].trace_type == "error"
        assert traces[0].duration > 0.0
        assert traces[0].validation_status == "validated"