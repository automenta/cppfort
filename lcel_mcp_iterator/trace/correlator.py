from typing import List, Dict, Any
from .schemas import TraceUnit, CorrelationResult

class TraceCorrelator:
    """Correlator for traces, supporting Cpp2 field matching."""
    def __init__(self, min_correlation_score: float = 0.5):
        self.min_correlation_score = min_correlation_score

    def correlate_traces(self, traces: List[TraceUnit], correlation_key: str) -> CorrelationResult:
        """Correlate traces by key, including Cpp2 field similarity."""
        correlated = []
        matched_keys = []
        total_score = 0.0
        count = 0

        for trace in traces:
            if correlation_key in trace.correlation_keys:
                score = self._calculate_correlation_score(trace, correlation_key)
                if score >= self.min_correlation_score:
                    correlated.append(trace)
                    matched_keys.append(correlation_key)
                    total_score += score
                    count += 1

        avg_score = total_score / count if count > 0 else 0.0
        return CorrelationResult(
            correlated_traces=correlated,
            correlation_score=avg_score,
            matched_keys=matched_keys
        )

    def _calculate_correlation_score(self, trace: TraceUnit, key: str) -> float:
        """Calculate correlation score, boosting for Cpp2 fields."""
        base_score = 1.0 if key in trace.correlation_keys else 0.0
        
        # Boost for Cpp2 fields presence
        cpp2_boost = 0.0
        if trace.tokens:
            cpp2_boost += 0.2
        if trace.ast_nodes:
            cpp2_boost += 0.2
        if trace.emissions:
            cpp2_boost += 0.2
        if trace.merkle_hashes:
            cpp2_boost += 0.2
        
        # Metadata similarity (simple for now)
        if 'cpp2_stage' in trace.metadata:
            cpp2_boost += 0.1
        
        return min(base_score + cpp2_boost, 1.0)

    def find_related_traces(self, target_trace: TraceUnit, all_traces: List[TraceUnit]) -> List[TraceUnit]:
        """Find related traces based on shared keys and Cpp2 similarity."""
        related = []
        for trace in all_traces:
            if trace.trace_id == target_trace.trace_id:
                continue
            shared_keys = set(target_trace.correlation_keys) & set(trace.correlation_keys)
            if shared_keys:
                score = len(shared_keys) / max(len(target_trace.correlation_keys), 1)
                # Cpp2 similarity boost
                if self._has_similar_cpp2_fields(target_trace, trace):
                    score += 0.3
                if score >= self.min_correlation_score:
                    related.append(trace)
        
        # Sort by score
        related.sort(key=lambda t: self._calculate_correlation_score(t, list(set(target_trace.correlation_keys))[0]) if target_trace.correlation_keys else 0, reverse=True)
        return related

    def _has_similar_cpp2_fields(self, trace1: TraceUnit, trace2: TraceUnit) -> bool:
        """Check if traces have similar Cpp2 fields (e.g., same stage)."""
        if trace1.merkle_hashes and trace2.merkle_hashes:
            shared_stages = set(trace1.merkle_hashes.keys()) & set(trace2.merkle_hashes.keys())
            if shared_stages:
                return True
        if trace1.tokens and trace2.tokens and len(trace1.tokens) > 0 and len(trace2.tokens) > 0:
            # Simple check: same token types
            types1 = {t.get('type') for t in trace1.tokens}
            types2 = {t.get('type') for t in trace2.tokens}
            if types1 & types2:
                return True
        return False

    def generate_correlation_report(self, correlations: Dict[str, CorrelationResult]) -> Dict[str, Any]:
        """Generate a report from correlations."""
        report = {
            'total_correlations': len(correlations),
            'high_confidence': sum(1 for r in correlations.values() if r.correlation_score >= 0.8),
            'cpp2_enhanced': sum(1 for r in correlations.values() if any(t.tokens or t.ast_nodes for t in r.correlated_traces)),
            'summary': {k: {'count': len(r.correlated_traces), 'score': r.correlation_score} for k, r in correlations.items()}
        }
        return report