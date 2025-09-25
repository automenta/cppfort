"""Performance tests for trace collection system."""

import asyncio
import time
from datetime import datetime, timedelta
import pytest
from unittest.mock import AsyncMock

from lcel_mcp_iterator.trace.schemas import TraceUnit
from lcel_mcp_iterator.trace.collector import TraceCollector


@pytest.mark.asyncio
class TestTracePerformance:
    """Performance benchmarks for trace operations."""
    
    @pytest.fixture
    def collector(self):
        """Collector with small buffer for performance testing."""
        return TraceCollector(session_id="perf_session", max_buffer_size=100)
    
    @pytest.mark.asyncio
    async def test_trace_creation_performance(self, collector):
        """Benchmark trace unit creation time."""
        start_time = time.time()
        
        # Create 1000 trace units
        tasks = []
        for i in range(1000):
            task = collector.create_trace_unit(
                agent_id=f"perf_agent_{i}",
                trace_type="performance_test",
                metadata={"iteration": i},
                confidence_score=0.5 + (i % 10) * 0.05
            )
            tasks.append(task)
        
        traces = await asyncio.gather(*tasks)
        
        end_time = time.time()
        total_time = end_time - start_time
        avg_time = total_time / 1000
        
        assert len(traces) == 1000
        assert avg_time < 0.005  # <5ms per creation
        print(f"Average creation time: {avg_time * 1000:.2f} ms")
    
    @pytest.mark.asyncio
    async def test_trace_collection_performance(self, collector):
        """Benchmark trace collection time."""
        # Create 500 traces first
        create_tasks = []
        for i in range(500):
            task = collector.create_trace_unit(
                agent_id="collect_perf",
                trace_type="collection_test",
                correlation_keys=[f"key_{i}"],
                confidence_score=0.8
            )
            create_tasks.append(task)
        
        traces = await asyncio.gather(*create_tasks)
        
        # Now collect them
        start_time = time.time()
        collect_tasks = [collector.collect_trace(trace) for trace in traces]
        collected_ids = await asyncio.gather(*collect_tasks)
        end_time = time.time()
        
        total_time = end_time - start_time
        avg_time = total_time / 500
        
        assert len(collected_ids) == 500
        assert all(isinstance(cid, str) for cid in collected_ids)
        assert avg_time < 0.003  # <3ms per collection
        print(f"Average collection time: {avg_time * 1000:.2f} ms")
    
    @pytest.mark.asyncio
    async def test_buffer_operations_performance(self, collector):
        """Benchmark buffer operations with deque."""
        # Fill buffer to max
        fill_tasks = []
        for i in range(150):  # Overfill to test maxlen
            task = collector.create_trace_unit(
                agent_id="buffer_perf",
                trace_type="buffer_test",
                metadata={"size_test": i}
            )
            fill_tasks.append(task)
        
        await asyncio.gather(*fill_tasks)
        
        # Check buffer size
        assert len(collector.trace_buffer) == 100  # Max size
        
        # Add more to test eviction
        start_time = time.time()
        eviction_tasks = []
        for i in range(50):
            task = collector.create_trace_unit(
                agent_id="eviction_perf",
                trace_type="eviction_test"
            )
            eviction_tasks.append(task)
        
        await asyncio.gather(*eviction_tasks)
        end_time = time.time()
        
        eviction_time = end_time - start_time
        avg_eviction = eviction_time / 50
        
        assert len(collector.trace_buffer) == 100  # Still max size, oldest evicted
        assert avg_eviction < 0.001  # <1ms per eviction operation
        print(f"Average eviction time: {avg_eviction * 1000:.2f} ms")
    
    @pytest.mark.asyncio
    async def test_correlation_retrieval_performance(self, collector):
        """Benchmark correlation key retrieval."""
        # Create traces with shared correlation
        shared_key = "shared_perf_key"
        create_tasks = []
        for i in range(200):
            key = [shared_key] if i % 2 == 0 else [f"unique_{i}"]
            task = collector.create_trace_unit(
                agent_id="corr_perf",
                trace_type="correlation_test",
                correlation_keys=key
            )
            create_tasks.append(task)
        
        traces = await asyncio.gather(*create_tasks)
        for trace in traces:
            await collector.collect_trace(trace)
        
        # Retrieve by shared key
        start_time = time.time()
        shared_traces = await collector.get_traces_by_correlation(shared_key)
        end_time = time.time()
        
        retrieval_time = end_time - start_time
        
        assert len(shared_traces) == 100  # Half have shared key
        assert retrieval_time < 0.010  # <10ms for 200 traces
        print(f"Correlation retrieval time: {retrieval_time * 1000:.2f} ms for {len(shared_traces)} traces")
    
    @pytest.mark.asyncio
    async def test_session_traces_retrieval(self, collector):
        """Benchmark full session traces retrieval."""
        # Create 1000 traces
        create_tasks = []
        for i in range(1000):
            task = collector.create_trace_unit(
                agent_id="session_perf",
                trace_type="session_test",
                metadata={"large_session": i}
            )
            create_tasks.append(task)
        
        traces = await asyncio.gather(*create_tasks)
        for trace in traces:
            await collector.collect_trace(trace)
        
        # Get all session traces
        start_time = time.time()
        all_traces = await collector.get_session_traces()
        end_time = time.time()
        
        retrieval_time = end_time - start_time
        
        assert len(all_traces) == 1000
        assert retrieval_time < 0.050  # <50ms for 1000 traces
        print(f"Session retrieval time: {retrieval_time * 1000:.2f} ms for {len(all_traces)} traces")
    
    def test_sync_operations_performance(self):
        """Benchmark sync operations for comparison."""
        collector = TraceCollector("sync_perf", max_buffer_size=1000)
        
        start_time = time.time()
        for i in range(1000):
            # Sync trace creation (without await)
            trace = TraceUnit(
                session_id="sync_session",
                agent_id="sync_agent",
                trace_type="sync_test",
                metadata={"sync": i}
            )
            # Simulate collection without async
            collector.trace_buffer.append(trace)
            collector.trace_index[trace.trace_id] = trace
        end_time = time.time()
        
        sync_time = end_time - start_time
        avg_sync = sync_time / 1000
        
        assert avg_sync < 0.001  # <1ms per sync operation
        print(f"Average sync operation time: {avg_sync * 1000:.2f} ms")