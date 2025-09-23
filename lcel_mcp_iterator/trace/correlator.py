"""Cross-agent trace correlation engine."""

import asyncio
from typing import List, Dict, Any, Optional
from collections import defaultdict
from dataclasses import dataclass
from datetime import timedelta

from .schemas import TraceUnit, CorrelationResult
from .collector import TraceCollector


@dataclass
class CorrelationLink:
    """Individual correlation link between traces."""
    trace_id_a: str
    trace_id_b: str
    correlation_key: str
    link_type: str  # 'session', 'error', 'pattern', 'agent_sequence'
    confidence: float
    timestamp: float = field(default_factory=time.time)


class TraceCorrelator:
    """Multi-agent trace correlation with confidence scoring."""
    
    def __init__(self, collector: TraceCollector, min_confidence: float = 0.5):
        self.collector = collector
        self.min_confidence = min_confidence
        self.correlation_cache: Dict[str, List[CorrelationLink]] = defaultdict(list)
        self.lock = asyncio.Lock()
    
    async def correlate_traces(self, traces: List[TraceUnit]) -> CorrelationResult:
        """Correlate a list of traces and return correlation result."""
        async with self.lock:
            correlations = []
            confidence = 0.0
            
            # Group traces by correlation keys
            key_groups = await self._group_by_correlation_keys(traces)
            
            # Calculate correlations for each group
            for key, group_traces in key_groups.items():
                if len(group_traces) < 2:
                    continue
                
                group_correlations, group_confidence = await self._correlate_group(group_traces, key)
                correlations.extend(group_correlations)
                confidence += group_confidence * len(group_traces) / len(traces)
            
            # Overall confidence
            overall_confidence = confidence if correlations else 0.0
            
            # Filter by minimum confidence
            valid_correlations = [
                corr for corr in correlations if corr.confidence >= self.min_confidence
            ]
            
            result = CorrelationResult(
                correlations=[corr.__dict__ for corr in valid_correlations],
                confidence=overall_confidence,
                correlation_type="multi_key_correlation",
                agents_involved=list(set(t.agent_id for t in traces))
            )
            
            # Cache results
            await self._cache_correlations(result)
            
            return result
    
    async def _group_by_correlation_keys(self, traces: List[TraceUnit]) -> Dict[str, List[TraceUnit]]:
        """Group traces by their correlation keys."""
        groups = defaultdict(list)
        for trace in traces:
            for key in trace.correlation_keys:
                groups[key].append(trace)
        return groups
    
    async def _correlate_group(self, traces: List[TraceUnit], key: str) -> tuple[List[CorrelationLink], float]:
        """Correlate traces within a group sharing the same key."""
        correlations = []
        group_confidence = 0.0
        
        # Sort by timestamp for sequence correlation
        traces.sort(key=lambda t: t.timestamp)
        
        # Calculate pairwise correlations
        for i in range(len(traces)):
            for j in range(i + 1, len(traces)):
                link = await self._create_link(traces[i], traces[j], key)
                if link:
                    correlations.append(link)
                    group_confidence += link.confidence
        
        # Average confidence for group
        avg_confidence = group_confidence / max(len(correlations), 1)
        
        return correlations, avg_confidence
    
    async def _create_link(
        self,
        trace_a: TraceUnit,
        trace_b: TraceUnit,
        shared_key: str
    ) -> Optional[CorrelationLink]:
        """Create correlation link between two traces."""
        # Time proximity check
        time_diff = abs((trace_b.timestamp - trace_a.timestamp).total_seconds())
        if time_diff > 300:  # 5 minutes threshold
            return None
        
        # Agent sequence check (avoid same agent immediate correlation)
        if trace_a.agent_id == trace_b.agent_id and time_diff < 10:
            return None
        
        # Confidence calculation based on factors
        base_confidence = 0.5
        
        # Time proximity bonus
        if time_diff < 60:
            base_confidence += 0.2
        elif time_diff < 300:
            base_confidence += 0.1
        
        # Trace type compatibility
        type_compatibility = self._get_type_compatibility(trace_a.trace_type, trace_b.trace_type)
        base_confidence += type_compatibility * 0.3
        
        # Metadata similarity
        metadata_sim = self._calculate_metadata_similarity(trace_a.metadata, trace_b.metadata)
        base_confidence += metadata_sim * 0.2
        
        # Confidence bounds
        confidence = min(1.0, max(0.0, base_confidence))
        
        if confidence < self.min_confidence:
            return None
        
        # Determine link type
        link_type = self._determine_link_type(trace_a, trace_b, shared_key)
        
        link = CorrelationLink(
            trace_id_a=trace_a.trace_id,
            trace_id_b=trace_b.trace_id,
            correlation_key=shared_key,
            link_type=link_type,
            confidence=confidence,
            timestamp=time.time()
        )
        
        return link
    
    def _get_type_compatibility(self, type_a: str, type_b: str) -> float:
        """Get compatibility score between trace types."""
        compatible_pairs = {
            ('error', 'analysis'): 0.8,
            ('analysis', 'decision'): 0.7,
            ('decision', 'recommendation'): 0.9,
            ('error', 'decision'): 0.6,
            # Add more pairs as needed
        }
        return compatible_pairs.get((type_a, type_b), 0.3)
    
    def _calculate_metadata_similarity(self, meta_a: Dict, meta_b: Dict) -> float:
        """Calculate similarity between metadata dictionaries."""
        if not meta_a or not meta_b:
            return 0.0
        
        common_keys = set(meta_a.keys()) & set(meta_b.keys())
        if not common_keys:
            return 0.0
        
        similarity = 0.0
        for key in common_keys:
            if isinstance(meta_a[key], (str, int, float)) and isinstance(meta_b[key], (str, int, float)):
                if meta_a[key] == meta_b[key]:
                    similarity += 1.0 / len(common_keys)
        
        return min(1.0, similarity)
    
    def _determine_link_type(self, trace_a: TraceUnit, trace_b: TraceUnit, key: str) -> str:
        """Determine the type of correlation link."""
        # Simple heuristic - extend with more sophisticated logic
        if 'error' in key:
            return 'error_propagation'
        elif 'session' in key:
            return 'session_sequence'
        elif 'pattern' in key:
            return 'pattern_match'
        else:
            return 'agent_sequence'
    
    async def _cache_correlations(self, result: CorrelationResult):
        """Cache correlation results for performance."""
        async with self.lock:
            cache_key = f"{result.correlation_type}_{len(result.correlations)}"
            self.correlation_cache[cache_key].append(result)
            
            # Limit cache size
            if len(self.correlation_cache[cache_key]) > 100:
                self.correlation_cache[cache_key] = self.correlation_cache[cache_key][-50:]
    
    async def get_cached_correlations(self, correlation_type: str, limit: int = 10) -> List[CorrelationResult]:
        """Get cached correlations by type."""
        async with self.lock:
            cached = self.correlation_cache.get(correlation_type, [])
            return cached[-limit:] if limit else cached
    
    async def clear_cache(self):
        """Clear correlation cache."""
        async with self.lock:
            self.correlation_cache.clear()


# Example usage for testing
async def example_correlation(session_id: str):
    """Example correlation usage."""
    collector = TraceCollector(session_id)
    correlator = TraceCorrelator(collector)
    
    # Create sample traces
    trace1 = await collector.create_trace_unit(
        agent_id="parser",
        trace_type="error",
        correlation_keys=["template_error"],
        confidence_score=0.85
    )
    trace2 = await collector.create_trace_unit(
        agent_id="semantic",
        trace_type="analysis",
        correlation_keys=["template_error"],
        confidence_score=0.9
    )
    trace3 = await collector.create_trace_unit(
        agent_id="orchestrator",
        trace_type="decision",
        correlation_keys=["template_error"],
        confidence_score=0.95
    )
    
    # Collect traces
    await collector.collect_trace(trace1)
    await collector.collect_trace(trace2)
    await collector.collect_trace(trace3)
    
    # Correlate
    traces = await collector.get_session_traces()
    result = await correlator.correlate_traces(traces)
    
    return result