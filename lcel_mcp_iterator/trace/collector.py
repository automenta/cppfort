import asyncio
from datetime import datetime
from typing import List, Optional
from contextlib import asynccontextmanager

from .schemas import TraceUnit, TraceType, ValidationStatus

class TraceCollector:
    """Collector for trace units with Cpp2 integration hooks."""
    def __init__(self, session_id: str, max_buffer_size: int = 100):
        self.session_id = session_id
        self.max_buffer_size = max_buffer_size
        self.trace_buffer: List[TraceUnit] = []
        self.trace_index: dict[str, TraceUnit] = {}
        self.cpp2_mode = False  # Flag for Cpp2 tracing

    async def create_trace_unit(
        self,
        agent_id: str,
        trace_type: TraceType,
        content: Optional[str] = None,
        metadata: dict = None,
        correlation_keys: List[str] = None,
        confidence_score: float = 1.0,
        cpp2_tokens: Optional[List[dict]] = None,
        cpp2_ast: Optional[dict] = None,
        cpp2_emissions: Optional[List[str]] = None,
        cpp2_hashes: Optional[dict] = None
    ) -> TraceUnit:
        """Create a new trace unit, optionally with Cpp2 data."""
        start_time = datetime.utcnow()
        trace_unit = TraceUnit(
            session_id=self.session_id,
            agent_id=agent_id,
            trace_type=trace_type,
            content=content,
            metadata=metadata or {},
            correlation_keys=correlation_keys or [],
            confidence_score=confidence_score
        )
        
        # Add Cpp2 fields if provided
        if cpp2_tokens:
            trace_unit.set_tokens(cpp2_tokens)
        if cpp2_ast:
            trace_unit.set_ast_nodes(cpp2_ast)
        if cpp2_emissions:
            for emission in cpp2_emissions:
                trace_unit.add_emission("stage", emission)  # Assume stage in emission
        if cpp2_hashes:
            trace_unit.set_merkle_hashes(cpp2_hashes)
        
        trace_unit.timestamp = start_time
        self.trace_index[trace_unit.trace_id] = trace_unit
        return trace_unit

    async def collect_trace(self, trace_unit: TraceUnit) -> str:
        """Collect and finalize a trace unit."""
        end_time = datetime.utcnow()
        trace_unit.update_duration(end_time)
        trace_unit.set_validation_status(ValidationStatus.VALIDATED)
        
        # Add to buffer if space available
        if len(self.trace_buffer) >= self.max_buffer_size:
            # Remove oldest
            oldest = self.trace_buffer.pop(0)
            del self.trace_index[oldest.trace_id]
        
        self.trace_buffer.append(trace_unit)
        return trace_unit.trace_id

    async def get_session_traces(self) -> List[TraceUnit]:
        """Get all traces for the session."""
        return list(self.trace_buffer)

    async def get_traces_by_correlation(self, key: str) -> List[TraceUnit]:
        """Get traces by correlation key."""
        return [t for t in self.trace_buffer if key in t.correlation_keys]

    def get_buffer_stats(self) -> dict:
        """Get buffer statistics."""
        unique_agents = len(set(t.agent_id for t in self.trace_buffer))
        return {
            'session_id': self.session_id,
            'buffer_size': len(self.trace_buffer),
            'max_size': self.max_buffer_size,
            'unique_traces': len(self.trace_index),
            'unique_agents': unique_agents
        }

    async def clear_buffer(self):
        """Clear the trace buffer."""
        self.trace_buffer.clear()
        self.trace_index.clear()

    @asynccontextmanager
    async def trace_context(
        self,
        agent_id: str,
        trace_type: TraceType,
        correlation_keys: List[str] = None,
        cpp2_context: bool = False
    ):
        """Context manager for tracing with optional Cpp2 support."""
        if cpp2_context:
            self.cpp2_mode = True
        trace_unit = await self.create_trace_unit(
            agent_id=agent_id,
            trace_type=trace_type,
            correlation_keys=correlation_keys or []
        )
        start_time = datetime.utcnow()
        
        try:
            yield trace_unit
        finally:
            end_time = datetime.utcnow()
            trace_unit.update_duration(end_time)
            await self.collect_trace(trace_unit)
            if cpp2_context:
                self.cpp2_mode = False

    # Cpp2 specific integration
    async def collect_cpp2_trace(
        self,
        agent_id: str,
        stage: str,
        tokens: List[dict],
        ast: dict,
        emission: str,
        merkle_hash: str,
        error: Optional[str] = None
    ) -> TraceUnit:
        """Collect a Cpp2-specific trace from transpiler stage."""
        trace_type = TraceType.ERROR if error else TraceType.OBSERVATION
        content = error or f"Cpp2 stage {stage} completed"
        
        trace_unit = await self.create_trace_unit(
            agent_id=agent_id,
            trace_type=trace_type,
            content=content,
            cpp2_tokens=tokens,
            cpp2_ast=ast,
            cpp2_emissions=[emission],
            cpp2_hashes={stage: merkle_hash}
        )
        
        await self.collect_trace(trace_unit)
        return trace_unit

# Example usage function for testing
async def example_trace_collection(session_id: str) -> List[TraceUnit]:
    """Example trace collection for testing."""
    collector = TraceCollector(session_id)
    
    # General trace
    trace1 = await collector.create_trace_unit(
        agent_id="parser_agent",
        trace_type=TraceType.ANALYSIS,
        content="Parsing namespace declaration"
    )
    await collector.collect_trace(trace1)
    
    # Cpp2 trace example
    trace2 = await collector.create_trace_unit(
        agent_id="cpp2_lexer",
        trace_type=TraceType.OBSERVATION,
        content="Lexer tokens collected",
        cpp2_tokens=[{"type": "IDENT", "value": "namespace", "line": 1}]
    )
    await collector.collect_trace(trace2)
    
    return await collector.get_session_traces()