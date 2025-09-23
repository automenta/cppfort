"""Trace collector for atomic trace unit management and collection."""

import asyncio
from collections import deque
from datetime import datetime
from typing import List, Optional
import uuid

from .schemas import TraceUnit, AnalysisResult, CorrelationResult, LearningResult


class TraceCollector:
    """Manages atomic trace unit collection with buffering and correlation."""
    
    def __init__(self, session_id: str, max_buffer_size: int = 1000):
        self.session_id = session_id
        self.max_buffer_size = max_buffer_size
        self.trace_buffer: deque[TraceUnit] = deque(maxlen=max_buffer_size)
        self.trace_index: dict[str, TraceUnit] = {}
        self.lock = asyncio.Lock()
        
    async def create_trace_unit(
        self,
        agent_id: str,
        trace_type: str,
        metadata: dict = None,
        correlation_keys: List[str] = None,
        confidence_score: float = 0.0
    ) -> TraceUnit:
        """Create a new atomic trace unit."""
        async with self.lock:
            trace_unit = TraceUnit(
                session_id=self.session_id,
                agent_id=agent_id,
                trace_type=trace_type,
                metadata=metadata or {},
                correlation_keys=correlation_keys or [],
                confidence_score=confidence_score
            )
            self.trace_buffer.append(trace_unit)
            self.trace_index[trace_unit.trace_id] = trace_unit
            return trace_unit
    
    async def collect_trace(self, trace_unit: TraceUnit) -> str:
        """Collect and store a trace unit, returning its ID."""
        async with self.lock:
            # Update duration if started trace
            if trace_unit.duration == 0.0:
                start_time = trace_unit.timestamp
                trace_unit.duration = (datetime.utcnow() - start_time).total_seconds()
            
            # Validate and store
            trace_unit.validation_status = 'validated'
            self.trace_buffer.append(trace_unit)
            self.trace_index[trace_unit.trace_id] = trace_unit
            
            # Basic correlation if keys provided
            if trace_unit.correlation_keys:
                await self._update_correlations(trace_unit)
            
            return trace_unit.trace_id
    
    async def _update_correlations(self, trace_unit: TraceUnit):
        """Update correlations for the trace unit."""
        # Simple correlation update - extend for full correlator integration
        for key in trace_unit.correlation_keys:
            if key not in self.trace_index:
                continue
            # Basic linking logic - to be enhanced in WP-003
            pass
    
    async def get_traces_by_correlation(self, correlation_key: str) -> List[TraceUnit]:
        """Retrieve traces by correlation key."""
        async with self.lock:
            return [t for t in self.trace_buffer if correlation_key in t.correlation_keys]
    
    async def get_session_traces(self) -> List[TraceUnit]:
        """Get all traces for the current session."""
        async with self.lock:
            return list(self.trace_buffer)
    
    async def clear_buffer(self):
        """Clear the trace buffer."""
        async with self.lock:
            self.trace_buffer.clear()
            self.trace_index.clear()
    
    def get_buffer_stats(self) -> dict:
        """Get current buffer statistics."""
        return {
            'session_id': self.session_id,
            'buffer_size': len(self.trace_buffer),
            'max_size': self.max_buffer_size,
            'unique_traces': len(self.trace_index)
        }


# Basic integration example for testing
async def example_trace_collection(session_id: str):
    """Example usage of trace collection."""
    collector = TraceCollector(session_id)
    
    # Create and collect traces
    trace1 = await collector.create_trace_unit(
        agent_id="parser_agent",
        trace_type="error",
        metadata={"error_type": "template_syntax"},
        correlation_keys=["template_error"],
        confidence_score=0.85
    )
    
    await asyncio.sleep(0.1)  # Simulate work
    await collector.collect_trace(trace1)
    
    # Get session traces
    traces = await collector.get_session_traces()
    return traces