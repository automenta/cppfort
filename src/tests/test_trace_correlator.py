"""Unit tests for trace correlator."""

import pytest
from datetime import datetime, timedelta
import asyncio
from unittest.mock import AsyncMock, patch

from lcel_mcp_iterator.trace.schemas import TraceUnit
from lcel_mcp_iterator.trace.collector import TraceCollector
from lcel_mcp_iterator.trace.correlator import TraceCorrelator, CorrelationLink


@pytest.fixture
def collector():
    """Sample collector for correlator testing."""
    return TraceCollector(session_id="corr_session", max_buffer_size=100)


@pytest.fixture
def correlator(collector):
    """Sample correlator."""
    return TraceCorrelator(collector, min_confidence=0.3)


class TestTraceCorrelator:
    """Tests for TraceCorrelator."""
    
    @pytest.mark.asyncio
    async def test_correlate_traces_basic(self, correlator):
        """Test basic trace correlation."""
        # Create sample traces with shared key
        trace1 = TraceUnit(
            session_id="test",
            agent_id="agent1",
            trace_type="error",
            correlation_keys=["shared_key"],
            confidence_score=0.8,
            timestamp=datetime.utcnow()
        )
        trace2 = TraceUnit(
            session_id="test",
            agent_id="agent2",
            trace_type="analysis",
            correlation_keys=["shared_key"],
            confidence_score=0.9,
            timestamp=datetime.utcnow() + timedelta(seconds=10)
        )
        
        # Collect traces
        await correlator.collector.collect_trace(trace1)
        await correlator.collector.collect_trace(trace2)
        
        # Correlate
        traces = await correlator.collector.get_session_traces()
        result = await correlator.correlate_traces(traces)
        
        assert len(result.correlations) >= 1
        assert result.confidence > 0.5
        assert result.correlation_type == "multi_key_correlation"
        assert len(result.agents_involved) == 2
    
    @pytest.mark.asyncio
    async def test_correlate_traces_no_correlation(self, correlator):
        """Test correlation with no shared keys."""
        trace1 = TraceUnit(
            session_id="no_corr",
            agent_id="agent1",
            trace_type="error",
            correlation_keys=["unique1"],
            confidence_score=0.7
        )
        trace2 = TraceUnit(
            session_id="no_corr",
            agent_id="agent2",
            trace_type="decision",
            correlation_keys=["unique2"],
            confidence_score=0.8
        )
        
        await correlator.collector.collect_trace(trace1)
        await correlator.collector.collect_trace(trace2)
        
        traces = await correlator.collector.get_session_traces()
        result = await correlator.correlate_traces(traces)
        
        assert len(result.correlations) == 0
        assert result.confidence == 0.0
    
    @pytest.mark.asyncio
    async def test_correlate_traces_time_proximity(self, correlator):
        """Test time proximity filtering."""
        # Close in time
        trace_close1 = TraceUnit(
            session_id="time_test",
            agent_id="close1",
            trace_type="error",
            correlation_keys=["time_key"],
            timestamp=datetime.utcnow()
        )
        trace_close2 = TraceUnit(
            session_id="time_test",
            agent_id="close2",
            trace_type="analysis",
            correlation_keys=["time_key"],
            timestamp=datetime.utcnow() + timedelta(seconds=30)
        )
        
        # Far apart in time (>5 min)
        trace_far1 = TraceUnit(
            session_id="time_test",
            agent_id="far1",
            trace_type="decision",
            correlation_keys=["time_key"],
            timestamp=datetime.utcnow() - timedelta(minutes=6)
        )
        trace_far2 = TraceUnit(
            session_id="time_test",
            agent_id="far2",
            trace_type="recommendation",
            correlation_keys=["time_key"],
            timestamp=datetime.utcnow()
        )
        
        await correlator.collector.collect_trace(trace_close1)
        await correlator.collector.collect_trace(trace_close2)
        await correlator.collector.collect_trace(trace_far1)
        await correlator.collector.collect_trace(trace_far2)
        
        traces = await correlator.collector.get_session_traces()
        result = await correlator.correlate_traces(traces)
        
        # Should correlate close traces but not far ones
        assert len(result.correlations) == 1  # Only close pair
        close_link = result.correlations[0]
        assert close_link['trace_id_a'] in [trace_close1.trace_id, trace_close2.trace_id]
        assert close_link['trace_id_b'] in [trace_close1.trace_id, trace_close2.trace_id]
        assert close_link['confidence'] > 0.6  # Time proximity bonus
    
    @pytest.mark.asyncio
    async def test_correlate_traces_same_agent(self, correlator):
        """Test same-agent filtering."""
        trace1 = TraceUnit(
            session_id="same_agent",
            agent_id="same_agent",
            trace_type="error",
            correlation_keys=["same_key"],
            timestamp=datetime.utcnow()
        )
        trace2 = TraceUnit(
            session_id="same_agent",
            agent_id="same_agent",
            trace_type="analysis",
            correlation_keys=["same_key"],
            timestamp=datetime.utcnow() + timedelta(seconds=5)  # Close in time
        )
        
        await correlator.collector.collect_trace(trace1)
        await correlator.collector.collect_trace(trace2)
        
        traces = await correlator.collector.get_session_traces()
        result = await correlator.correlate_traces(traces)
        
        # Should not correlate same agent within 10s
        assert len(result.correlations) == 0
    
    @pytest.mark.asyncio
    async def test_correlate_traces_type_compatibility(self, correlator):
        """Test trace type compatibility scoring."""
        # Compatible types: error -> analysis
        trace_error = TraceUnit(
            session_id="type_compat",
            agent_id="error_agent",
            trace_type="error",
            correlation_keys=["compat_key"],
            timestamp=datetime.utcnow()
        )
        trace_analysis = TraceUnit(
            session_id="type_compat",
            agent_id="analysis_agent",
            trace_type="analysis",
            correlation_keys=["compat_key"],
            timestamp=datetime.utcnow() + timedelta(seconds=20)
        )
        
        # Less compatible: error -> decision
        trace_decision = TraceUnit(
            session_id="type_compat",
            agent_id="decision_agent",
            trace_type="decision",
            correlation_keys=["compat_key"],
            timestamp=datetime.utcnow() + timedelta(seconds=40)
        )
        
        await correlator.collector.collect_trace(trace_error)
        await correlator.collector.collect_trace(trace_analysis)
        await correlator.collector.collect_trace(trace_decision)
        
        traces = await correlator.collector.get_session_traces()
        result = await correlator.correlate_traces(traces)
        
        assert len(result.correlations) == 2  # Both pairs should correlate
        # Error-analysis should have higher confidence
        confidences = [c['confidence'] for c in result.correlations]
        assert max(confidences) > 0.7  # Error-analysis compatibility bonus
        assert min(confidences) < 0.7  # Error-decision lower compatibility
    
    @pytest.mark.asyncio
    async def test_correlate_traces_metadata_similarity(self, correlator):
        """Test metadata similarity scoring."""
        # High similarity
        trace_similar1 = TraceUnit(
            session_id="meta_sim",
            agent_id="similar1",
            trace_type="error",
            correlation_keys=["meta_key"],
            metadata={"error_code": 404, "file": "parser.cpp"},
            timestamp=datetime.utcnow()
        )
        trace_similar2 = TraceUnit(
            session_id="meta_sim",
            agent_id="similar2",
            trace_type="analysis",
            correlation_keys=["meta_key"],
            metadata={"error_code": 404, "file": "parser.cpp"},
            timestamp=datetime.utcnow() + timedelta(seconds=15)
        )
        
        # Low similarity
        trace_different = TraceUnit(
            session_id="meta_sim",
            agent_id="different",
            trace_type="decision",
            correlation_keys=["meta_key"],
            metadata={"error_code": 500, "file": "lexer.cpp"},
            timestamp=datetime.utcnow() + timedelta(seconds=30)
        )
        
        await correlator.collector.collect_trace(trace_similar1)
        await correlator.collector.collect_trace(trace_similar2)
        await correlator.collector.collect_trace(trace_different)
        
        traces = await correlator.collector.get_session_traces()
        result = await correlator.correlate_traces(traces)
        
        assert len(result.correlations) == 2
        confidences = [c['confidence'] for c in result.correlations]
        # Similar metadata should boost confidence
        assert confidences[0] > confidences[1]  # similar1-similar2 > similar*-different
    
    @pytest.mark.asyncio
    async def test_correlation_cache(self, correlator):
        """Test correlation caching."""
        # First correlation
        traces1 = [
            TraceUnit(session_id="cache_test", agent_id="cache1", trace_type="error", correlation_keys=["cache_key"]),
            TraceUnit(session_id="cache_test", agent_id="cache2", trace_type="analysis", correlation_keys=["cache_key"])
        ]
        await correlator.collector.collect_trace(traces1[0])
        await correlator.collector.collect_trace(traces1[1])
        result1 = await correlator.correlate_traces(traces1)
        
        assert len(result1.correlations) == 1
        
        # Second similar correlation - should use cache
        traces2 = [
            TraceUnit(session_id="cache_test", agent_id="cache3", trace_type="decision", correlation_keys=["cache_key"]),
            TraceUnit(session_id="cache_test", agent_id="cache4", trace_type="recommendation", correlation_keys=["cache_key"])
        ]
        await correlator.collector.collect_trace(traces2[0])
        await correlator.collector.collect_trace(traces2[1])
        result2 = await correlator.correlate_traces(traces2)
        
        # Cache should contain results
        cached = await correlator.get_cached_correlations("multi_key_correlation", limit=2)
        assert len(cached) == 2
    
    @pytest.mark.asyncio
    async def test_min_confidence_filtering(self, collector):
        """Test minimum confidence filtering."""
        correlator = TraceCorrelator(collector, min_confidence=0.8)
        
        # Low confidence correlation
        trace_low1 = TraceUnit(
            session_id="min_conf",
            agent_id="low1",
            trace_type="error",
            correlation_keys=["low_conf"],
            timestamp=datetime.utcnow() - timedelta(minutes=10)  # Old timestamp
        )
        trace_low2 = TraceUnit(
            session_id="min_conf",
            agent_id="low2",
            trace_type="analysis",
            correlation_keys=["low_conf"],
            timestamp=datetime.utcnow()
        )
        
        # High confidence correlation
        trace_high1 = TraceUnit(
            session_id="min_conf",
            agent_id="high1",
            trace_type="error",
            correlation_keys=["high_conf"],
            timestamp=datetime.utcnow()
        )
        trace_high2 = TraceUnit(
            session_id="min_conf",
            agent_id="high2",
            trace_type="analysis",
            correlation_keys=["high_conf"],
            timestamp=datetime.utcnow() + timedelta(seconds=20)
        )
        
        await collector.collect_trace(trace_low1)
        await collector.collect_trace(trace_low2)
        await collector.collect_trace(trace_high1)
        await collector.collect_trace(trace_high2)
        
        all_traces = await collector.get_session_traces()
        result = await correlator.correlate_traces(all_traces)
        
        # Only high confidence should pass filter
        assert len(result.correlations) == 1
        assert result.correlations[0]['correlation_key'] == "high_conf"
        assert result.confidence > 0.8
    
    def test_determine_link_type(self, correlator):
        """Test link type determination."""
        trace_a = TraceUnit(session_id="link_type", agent_id="a", trace_type="error", correlation_keys=["error_key"])
        trace_b = TraceUnit(session_id="link_type", agent_id="b", trace_type="analysis", correlation_keys=["error_key"])
        
        # Mock _create_link to test type determination
        with patch.object(correlator, '_create_link', return_value=None):
            link_type = correlator._determine_link_type(trace_a, trace_b, "error_key")
            assert link_type == "error_propagation"
        
        # Test session key
        link_type_session = correlator._determine_link_type(trace_a, trace_b, "session_key")
        assert link_type_session == "session_sequence"
        
        # Test pattern key
        link_type_pattern = correlator._determine_link_type(trace_a, trace_b, "pattern_key")
        assert link_type_pattern == "pattern_match"
        
        # Default
        link_type_default = correlator._determine_link_type(trace_a, trace_b, "default_key")
        assert link_type_default == "agent_sequence"