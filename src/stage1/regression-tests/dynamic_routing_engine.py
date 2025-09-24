#!/usr/bin/env python3
"""
Dynamic Agent Routing Engine - Pattern-Based Agent Selection

Creates dynamic routing tables from discovered agent patterns and provides
intelligent agent selection based on failure patterns, capabilities, and context.
"""

import json
import re
from typing import Dict, List, Any, Set, Optional, Tuple
from pathlib import Path
from collections import defaultdict, Counter
from dataclasses import dataclass
from enum import Enum
import math

try:
    from flexible_agent_registry import FlexibleAgentRegistry
    REGISTRY_AVAILABLE = True
except ImportError:
    REGISTRY_AVAILABLE = False

class RoutingStrategy(str, Enum):
    """Different strategies for agent routing"""
    CAPABILITY_MATCH = "capability_match"
    PATTERN_SIMILARITY = "pattern_similarity"
    HYBRID_SCORING = "hybrid_scoring"
    CONFIDENCE_WEIGHTED = "confidence_weighted"
    DYNAMIC_LEARNING = "dynamic_learning"

@dataclass
class RoutingContext:
    """Context for routing decisions"""
    failure_patterns: List[str]
    error_messages: List[str]
    domain_context: List[str]
    complexity_hint: str  # 'simple', 'moderate', 'complex'
    urgency: str         # 'low', 'medium', 'high'
    resource_constraints: Dict[str, Any]

@dataclass
class RoutingResult:
    """Result of agent routing with confidence scores"""
    selected_agents: List[str]
    confidence_scores: Dict[str, float]
    routing_rationale: Dict[str, str]
    fallback_options: List[str]
    estimated_success_probability: float

class DynamicRoutingEngine:
    """
    Dynamic routing engine that selects optimal agents based on discovered patterns.
    Uses flexible registry to make intelligent routing decisions without hardcoded rules.
    """

    def __init__(self, registry_path: Optional[str] = None):
        self.agents_registry: Dict[str, Any] = {}
        self.routing_table: Dict[str, Any] = {}
        self.pattern_weights: Dict[str, float] = {}
        self.routing_history: List[Dict[str, Any]] = []
        self.success_metrics: Dict[str, Dict[str, float]] = defaultdict(lambda: defaultdict(float))

        if registry_path and Path(registry_path).exists():
            self._load_registry(registry_path)
        elif REGISTRY_AVAILABLE:
            self._build_registry_from_scan()

    def _load_registry(self, registry_path: str) -> None:
        """Load flexible registry from JSON"""
        with open(registry_path, 'r') as f:
            registry_data = json.load(f)

        self.agents_registry = registry_data
        self.routing_table = registry_data.get('routing_table', {})
        self._initialize_pattern_weights()

    def _build_registry_from_scan(self) -> None:
        """Build registry by scanning current directory"""
        registry = FlexibleAgentRegistry()
        registry.scan_directory(".")

        self.agents_registry = {
            'agents': registry.agents,
            'dynamic_types': registry.dynamic_types,
            'routing_table': registry.get_dynamic_routing_table()
        }
        self.routing_table = self.agents_registry['routing_table']
        self._initialize_pattern_weights()

    def _initialize_pattern_weights(self) -> None:
        """Initialize pattern weights based on agent capabilities and history"""
        # Base weights for different pattern types
        self.pattern_weights = {
            'template': 0.9,     # High confidence for template issues
            'parsing': 0.85,     # High confidence for parsing issues
            'compilation': 0.8,   # Good confidence for compilation issues
            'namespace': 0.75,    # Moderate confidence for namespace issues
            'mutation': 0.7,      # Moderate confidence for mutation issues
            'consensus': 0.65,    # Lower confidence for consensus issues
            'error': 0.6,         # General error patterns
            'failure': 0.6,       # General failure patterns
            'unknown': 0.3        # Low confidence for unknown patterns
        }

    def route_agents(self, context: RoutingContext,
                    strategy: RoutingStrategy = RoutingStrategy.HYBRID_SCORING,
                    max_agents: int = 5) -> RoutingResult:
        """
        Route agents based on failure context using specified strategy.
        """
        if strategy == RoutingStrategy.CAPABILITY_MATCH:
            return self._route_by_capability_match(context, max_agents)
        elif strategy == RoutingStrategy.PATTERN_SIMILARITY:
            return self._route_by_pattern_similarity(context, max_agents)
        elif strategy == RoutingStrategy.HYBRID_SCORING:
            return self._route_by_hybrid_scoring(context, max_agents)
        elif strategy == RoutingStrategy.CONFIDENCE_WEIGHTED:
            return self._route_by_confidence_weighting(context, max_agents)
        elif strategy == RoutingStrategy.DYNAMIC_LEARNING:
            return self._route_by_dynamic_learning(context, max_agents)
        else:
            return self._route_by_hybrid_scoring(context, max_agents)

    def _route_by_capability_match(self, context: RoutingContext, max_agents: int) -> RoutingResult:
        """Route based on direct capability matching"""
        agent_scores = defaultdict(float)
        routing_rationale = {}

        # Extract capabilities needed from failure patterns
        needed_capabilities = self._extract_needed_capabilities(context.failure_patterns)

        # Score agents based on capability overlap
        capability_routing = self.routing_table.get('capability_routing', {})

        for capability in needed_capabilities:
            weight = self.pattern_weights.get(capability, 0.5)
            if capability in capability_routing:
                for agent_name in capability_routing[capability]:
                    agent_scores[agent_name] += weight
                    if agent_name not in routing_rationale:
                        routing_rationale[agent_name] = []
                    routing_rationale[agent_name].append(f"Has {capability} capability")

        # Select top agents
        sorted_agents = sorted(agent_scores.items(), key=lambda x: x[1], reverse=True)
        selected_agents = [agent for agent, score in sorted_agents[:max_agents]]
        confidence_scores = {agent: score for agent, score in sorted_agents[:max_agents]}

        return RoutingResult(
            selected_agents=selected_agents,
            confidence_scores=confidence_scores,
            routing_rationale={agent: "; ".join(rationale) for agent, rationale in routing_rationale.items()},
            fallback_options=[agent for agent, score in sorted_agents[max_agents:max_agents+3]],
            estimated_success_probability=self._estimate_success_probability(selected_agents, context)
        )

    def _route_by_pattern_similarity(self, context: RoutingContext, max_agents: int) -> RoutingResult:
        """Route based on pattern similarity analysis"""
        agent_scores = defaultdict(float)
        routing_rationale = {}

        # Analyze failure patterns for keywords and contexts
        pattern_analysis = self._analyze_failure_patterns(context.failure_patterns + context.error_messages)

        # Match agents based on pattern similarity
        for agent_info in self.agents_registry.get('agents', []):
            agent_name = agent_info['name']
            similarity_score = 0.0
            reasons = []

            # Capability similarity
            agent_capabilities = set(agent_info.get('capabilities', []))
            needed_capabilities = set(pattern_analysis['capabilities'])

            if agent_capabilities and needed_capabilities:
                capability_overlap = len(agent_capabilities.intersection(needed_capabilities))
                capability_union = len(agent_capabilities.union(needed_capabilities))
                jaccard_similarity = capability_overlap / capability_union if capability_union > 0 else 0
                similarity_score += jaccard_similarity * 0.6
                reasons.append(f"Capability similarity: {jaccard_similarity:.2f}")

            # Domain context similarity
            agent_domains = set(agent_info.get('domain_context', []))
            context_domains = set(context.domain_context)

            if agent_domains and context_domains:
                domain_overlap = len(agent_domains.intersection(context_domains))
                if domain_overlap > 0:
                    similarity_score += 0.3
                    reasons.append(f"Domain match: {domain_overlap} domains")

            # Complexity matching
            agent_complexity = agent_info.get('complexity_score', 0.5)
            complexity_bonus = self._calculate_complexity_bonus(agent_complexity, context.complexity_hint)
            similarity_score += complexity_bonus * 0.1
            reasons.append(f"Complexity match bonus: {complexity_bonus:.2f}")

            if similarity_score > 0.1:  # Only include agents with meaningful similarity
                agent_scores[agent_name] = similarity_score
                routing_rationale[agent_name] = "; ".join(reasons)

        # Select top agents
        sorted_agents = sorted(agent_scores.items(), key=lambda x: x[1], reverse=True)
        selected_agents = [agent for agent, score in sorted_agents[:max_agents]]
        confidence_scores = {agent: score for agent, score in sorted_agents[:max_agents]}

        return RoutingResult(
            selected_agents=selected_agents,
            confidence_scores=confidence_scores,
            routing_rationale=routing_rationale,
            fallback_options=[agent for agent, score in sorted_agents[max_agents:max_agents+3]],
            estimated_success_probability=self._estimate_success_probability(selected_agents, context)
        )

    def _route_by_hybrid_scoring(self, context: RoutingContext, max_agents: int) -> RoutingResult:
        """Route using hybrid scoring combining multiple factors"""
        agent_scores = defaultdict(float)
        routing_rationale = {}

        pattern_analysis = self._analyze_failure_patterns(context.failure_patterns + context.error_messages)
        needed_capabilities = set(pattern_analysis['capabilities'])

        for agent_info in self.agents_registry.get('agents', []):
            agent_name = agent_info['name']
            total_score = 0.0
            score_components = {}
            reasons = []

            # 1. Capability match score (40% weight)
            agent_capabilities = set(agent_info.get('capabilities', []))
            if agent_capabilities and needed_capabilities:
                capability_overlap = len(agent_capabilities.intersection(needed_capabilities))
                capability_score = capability_overlap / len(needed_capabilities) if needed_capabilities else 0
                total_score += capability_score * 0.4
                score_components['capability'] = capability_score
                reasons.append(f"Capability match: {capability_score:.2f}")

            # 2. Historical success score (25% weight)
            historical_score = self._get_historical_success_score(agent_name, pattern_analysis)
            total_score += historical_score * 0.25
            score_components['historical'] = historical_score
            reasons.append(f"Historical success: {historical_score:.2f}")

            # 3. Pattern confidence score (20% weight)
            pattern_score = self._calculate_pattern_confidence_score(agent_info, pattern_analysis)
            total_score += pattern_score * 0.2
            score_components['pattern'] = pattern_score
            reasons.append(f"Pattern confidence: {pattern_score:.2f}")

            # 4. Agent type appropriateness (10% weight)
            type_score = self._calculate_type_appropriateness(agent_info, context)
            total_score += type_score * 0.1
            score_components['type'] = type_score
            reasons.append(f"Type match: {type_score:.2f}")

            # 5. Resource efficiency score (5% weight)
            efficiency_score = self._calculate_efficiency_score(agent_info, context)
            total_score += efficiency_score * 0.05
            score_components['efficiency'] = efficiency_score
            reasons.append(f"Efficiency: {efficiency_score:.2f}")

            if total_score > 0.1:
                agent_scores[agent_name] = total_score
                routing_rationale[agent_name] = "; ".join(reasons)

        # Select top agents
        sorted_agents = sorted(agent_scores.items(), key=lambda x: x[1], reverse=True)
        selected_agents = [agent for agent, score in sorted_agents[:max_agents]]
        confidence_scores = {agent: score for agent, score in sorted_agents[:max_agents]}

        return RoutingResult(
            selected_agents=selected_agents,
            confidence_scores=confidence_scores,
            routing_rationale=routing_rationale,
            fallback_options=[agent for agent, score in sorted_agents[max_agents:max_agents+3]],
            estimated_success_probability=self._estimate_success_probability(selected_agents, context)
        )

    def _route_by_confidence_weighting(self, context: RoutingContext, max_agents: int) -> RoutingResult:
        """Route with confidence-weighted selection"""
        # Build on hybrid scoring but adjust for confidence levels
        hybrid_result = self._route_by_hybrid_scoring(context, max_agents * 2)  # Get more candidates

        # Adjust scores based on confidence levels
        adjusted_scores = {}
        for agent in hybrid_result.selected_agents:
            base_score = hybrid_result.confidence_scores[agent]

            # Get agent confidence from registry
            agent_info = next((a for a in self.agents_registry.get('agents', []) if a['name'] == agent), {})
            agent_confidence = agent_info.get('complexity_score', 0.5)  # Use complexity as confidence proxy

            # Apply confidence weighting
            adjusted_score = base_score * (1 + agent_confidence * 0.3)  # Up to 30% boost
            adjusted_scores[agent] = adjusted_score

        # Re-select top agents with adjusted scores
        sorted_adjusted = sorted(adjusted_scores.items(), key=lambda x: x[1], reverse=True)
        final_agents = [agent for agent, score in sorted_adjusted[:max_agents]]
        final_scores = {agent: score for agent, score in sorted_adjusted[:max_agents]}

        return RoutingResult(
            selected_agents=final_agents,
            confidence_scores=final_scores,
            routing_rationale=hybrid_result.routing_rationale,
            fallback_options=[agent for agent, score in sorted_adjusted[max_agents:max_agents+3]],
            estimated_success_probability=self._estimate_success_probability(final_agents, context)
        )

    def _route_by_dynamic_learning(self, context: RoutingContext, max_agents: int) -> RoutingResult:
        """Route using dynamic learning from historical performance"""
        # Start with hybrid scoring
        base_result = self._route_by_hybrid_scoring(context, max_agents)

        # Apply learning adjustments
        learned_adjustments = self._apply_dynamic_learning(base_result, context)

        # Combine base scores with learned adjustments
        final_scores = {}
        for agent in base_result.selected_agents:
            base_score = base_result.confidence_scores[agent]
            learning_adjustment = learned_adjustments.get(agent, 0.0)
            final_scores[agent] = base_score + learning_adjustment

        # Re-sort and select
        sorted_final = sorted(final_scores.items(), key=lambda x: x[1], reverse=True)
        final_agents = [agent for agent, score in sorted_final]

        return RoutingResult(
            selected_agents=final_agents,
            confidence_scores=final_scores,
            routing_rationale=base_result.routing_rationale,
            fallback_options=base_result.fallback_options,
            estimated_success_probability=self._estimate_success_probability(final_agents, context)
        )

    def _extract_needed_capabilities(self, failure_patterns: List[str]) -> Set[str]:
        """Extract needed capabilities from failure patterns"""
        capabilities = set()

        capability_keywords = {
            'analyze': ['error', 'failure', 'issue', 'problem'],
            'parse': ['parsing', 'syntax', 'tokenize', 'grammar'],
            'template': ['template', 'generic', 'instantiate'],
            'emit': ['generate', 'output', 'produce', 'transpile'],
            'validate': ['validate', 'verify', 'check'],
            'consensus': ['consensus', 'vote', 'agreement'],
            'orchestrate': ['orchestrate', 'coordinate', 'manage'],
            'mutate': ['mutate', 'evolve', 'modify'],
            'regression': ['regression', 'test', 'failure']
        }

        for pattern in failure_patterns:
            pattern_lower = pattern.lower()
            for capability, keywords in capability_keywords.items():
                if any(keyword in pattern_lower for keyword in keywords):
                    capabilities.add(capability)

        return capabilities

    def _analyze_failure_patterns(self, all_patterns: List[str]) -> Dict[str, Any]:
        """Comprehensive failure pattern analysis"""
        analysis = {
            'capabilities': [],
            'domains': [],
            'error_types': [],
            'complexity_indicators': [],
            'keywords': []
        }

        combined_text = ' '.join(all_patterns).lower()

        # Extract capabilities
        analysis['capabilities'] = list(self._extract_needed_capabilities(all_patterns))

        # Extract domains
        domain_keywords = {
            'cpp2': ['cpp2', 'template', 'class', 'struct'],
            'compilation': ['compile', 'transpile', 'emit'],
            'testing': ['test', 'regression', 'failure'],
            'consensus': ['consensus', 'vote', 'agreement'],
            'evolution': ['evolution', 'mutate', 'iterate']
        }

        for domain, keywords in domain_keywords.items():
            if any(keyword in combined_text for keyword in keywords):
                analysis['domains'].append(domain)

        # Extract error types
        if 'template' in combined_text and 'parsing' in combined_text:
            analysis['error_types'].append('template_parse')
        elif 'namespace' in combined_text:
            analysis['error_types'].append('namespace')
        elif 'compilation' in combined_text:
            analysis['error_types'].append('compilation')

        return analysis

    def _calculate_complexity_bonus(self, agent_complexity: float, context_complexity: str) -> float:
        """Calculate bonus for complexity matching"""
        complexity_targets = {'simple': 0.3, 'moderate': 0.6, 'complex': 0.9}
        target = complexity_targets.get(context_complexity, 0.5)

        # Bonus for good complexity match
        difference = abs(agent_complexity - target)
        return max(0, 1.0 - difference * 2)  # Closer match = higher bonus

    def _get_historical_success_score(self, agent_name: str, pattern_analysis: Dict[str, Any]) -> float:
        """Get historical success score for agent with similar patterns"""
        if agent_name not in self.success_metrics:
            return 0.5  # Default neutral score

        # Look for similar patterns in history
        similar_patterns = 0
        total_success = 0

        for pattern_type in pattern_analysis.get('error_types', []):
            if pattern_type in self.success_metrics[agent_name]:
                similar_patterns += 1
                total_success += self.success_metrics[agent_name][pattern_type]

        return total_success / similar_patterns if similar_patterns > 0 else 0.5

    def _calculate_pattern_confidence_score(self, agent_info: Dict[str, Any], pattern_analysis: Dict[str, Any]) -> float:
        """Calculate confidence score based on pattern matching"""
        score = 0.0

        # Domain context matching
        agent_domains = set(agent_info.get('domain_context', []))
        pattern_domains = set(pattern_analysis.get('domains', []))

        if agent_domains and pattern_domains:
            domain_overlap = len(agent_domains.intersection(pattern_domains))
            score += domain_overlap * 0.3

        # Capability depth matching
        agent_capabilities = agent_info.get('capabilities', [])
        needed_capabilities = pattern_analysis.get('capabilities', [])

        # Bonus for agents with deep capability coverage
        if len(agent_capabilities) > 0:
            coverage = len(set(agent_capabilities).intersection(set(needed_capabilities))) / len(agent_capabilities)
            score += coverage * 0.7

        return min(1.0, score)

    def _calculate_type_appropriateness(self, agent_info: Dict[str, Any], context: RoutingContext) -> float:
        """Calculate how appropriate the agent type is for this context"""
        agent_type = agent_info.get('type', 'unknown')

        # Type appropriateness mapping
        type_scores = {
            'analysis_type': {'template': 0.9, 'parsing': 0.8, 'error': 0.7},
            'consensus_type': {'consensus': 0.9, 'agreement': 0.8, 'vote': 0.7},
            'orchestration_type': {'complex': 0.9, 'coordinate': 0.8, 'manage': 0.7},
            'evolution_type': {'mutate': 0.9, 'evolve': 0.8, 'iterate': 0.7}
        }

        if agent_type in type_scores:
            combined_context = ' '.join(context.failure_patterns + context.error_messages).lower()
            for keyword, score in type_scores[agent_type].items():
                if keyword in combined_context:
                    return score

        return 0.5  # Default score

    def _calculate_efficiency_score(self, agent_info: Dict[str, Any], context: RoutingContext) -> float:
        """Calculate efficiency score based on resource constraints"""
        # Simple efficiency heuristic
        complexity = agent_info.get('complexity_score', 0.5)

        # For high urgency, prefer simpler agents
        if context.urgency == 'high':
            return 1.0 - complexity
        # For low urgency, complexity doesn't matter as much
        elif context.urgency == 'low':
            return 0.8
        else:
            return 0.7

    def _estimate_success_probability(self, selected_agents: List[str], context: RoutingContext) -> float:
        """Estimate overall success probability for selected agent team"""
        if not selected_agents:
            return 0.0

        individual_probs = []
        for agent in selected_agents:
            # Get agent info
            agent_info = next((a for a in self.agents_registry.get('agents', []) if a['name'] == agent), {})

            # Base probability from complexity and capabilities
            base_prob = min(0.9, 0.4 + len(agent_info.get('capabilities', [])) * 0.1)

            # Adjust for historical performance
            historical_score = self._get_historical_success_score(agent, {'error_types': []})
            adjusted_prob = base_prob * (0.7 + historical_score * 0.3)

            individual_probs.append(adjusted_prob)

        # Team success probability (not independent - use average with bonus for diversity)
        avg_prob = sum(individual_probs) / len(individual_probs)
        diversity_bonus = min(0.2, len(selected_agents) * 0.05)  # Bonus for team diversity

        return min(0.95, avg_prob + diversity_bonus)

    def _apply_dynamic_learning(self, base_result: RoutingResult, context: RoutingContext) -> Dict[str, float]:
        """Apply dynamic learning adjustments based on routing history"""
        adjustments = {}

        # Look for similar contexts in history
        for historical_entry in self.routing_history:
            similarity = self._calculate_context_similarity(historical_entry.get('context', {}), context)

            if similarity > 0.7:  # High similarity threshold
                success_rate = historical_entry.get('success_rate', 0.5)
                agents_used = historical_entry.get('agents', [])

                # Positive adjustments for successful agents
                if success_rate > 0.8:
                    for agent in agents_used:
                        if agent in base_result.selected_agents:
                            adjustments[agent] = adjustments.get(agent, 0) + 0.1

                # Negative adjustments for unsuccessful agents
                elif success_rate < 0.3:
                    for agent in agents_used:
                        if agent in base_result.selected_agents:
                            adjustments[agent] = adjustments.get(agent, 0) - 0.1

        return adjustments

    def _calculate_context_similarity(self, historical_context: Dict[str, Any], current_context: RoutingContext) -> float:
        """Calculate similarity between contexts"""
        # Simple similarity based on failure patterns
        hist_patterns = set(historical_context.get('failure_patterns', []))
        curr_patterns = set(current_context.failure_patterns)

        if not hist_patterns and not curr_patterns:
            return 0.0

        if not hist_patterns or not curr_patterns:
            return 0.0

        intersection = len(hist_patterns.intersection(curr_patterns))
        union = len(hist_patterns.union(curr_patterns))

        return intersection / union if union > 0 else 0.0

    def record_routing_outcome(self, routing_result: RoutingResult, context: RoutingContext,
                             success_rate: float, execution_time: float) -> None:
        """Record outcome for learning"""
        entry = {
            'timestamp': str(Path().resolve()),  # Simple timestamp proxy
            'context': {
                'failure_patterns': context.failure_patterns,
                'error_messages': context.error_messages,
                'complexity_hint': context.complexity_hint,
                'urgency': context.urgency
            },
            'routing_result': {
                'selected_agents': routing_result.selected_agents,
                'confidence_scores': routing_result.confidence_scores
            },
            'success_rate': success_rate,
            'execution_time': execution_time
        }

        self.routing_history.append(entry)

        # Update success metrics
        pattern_analysis = self._analyze_failure_patterns(context.failure_patterns + context.error_messages)
        for agent in routing_result.selected_agents:
            for error_type in pattern_analysis.get('error_types', ['general']):
                self.success_metrics[agent][error_type] = (
                    self.success_metrics[agent][error_type] * 0.8 + success_rate * 0.2
                )  # Exponential moving average

    def export_routing_data(self, filepath: str) -> None:
        """Export routing data and learned patterns"""
        data = {
            'routing_table': self.routing_table,
            'pattern_weights': self.pattern_weights,
            'success_metrics': dict(self.success_metrics),
            'routing_history': self.routing_history[-100:],  # Last 100 entries
            'export_timestamp': str(Path().resolve())
        }

        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)

def main():
    """Demonstrate dynamic routing engine"""
    print("Initializing Dynamic Routing Engine...")

    # Try to use flexible registry first
    registry_path = "flexible_agent_registry.json"
    if Path(registry_path).exists():
        router = DynamicRoutingEngine(registry_path)
        print(f"Loaded registry from {registry_path}")
    else:
        router = DynamicRoutingEngine()
        print("Built registry from scan")

    # Test routing with different scenarios
    test_contexts = [
        RoutingContext(
            failure_patterns=["template parsing error in cpp2 code"],
            error_messages=["template struct declaration failed"],
            domain_context=["cpp2", "compilation"],
            complexity_hint="moderate",
            urgency="high",
            resource_constraints={}
        ),
        RoutingContext(
            failure_patterns=["consensus building failure in agent voting"],
            error_messages=["agents could not reach agreement"],
            domain_context=["consensus", "agents"],
            complexity_hint="complex",
            urgency="medium",
            resource_constraints={}
        ),
        RoutingContext(
            failure_patterns=["iterator mutation testing needed"],
            error_messages=["evolution iteration failed"],
            domain_context=["evolution", "testing"],
            complexity_hint="complex",
            urgency="low",
            resource_constraints={}
        )
    ]

    strategies = [
        RoutingStrategy.CAPABILITY_MATCH,
        RoutingStrategy.PATTERN_SIMILARITY,
        RoutingStrategy.HYBRID_SCORING
    ]

    print("\nTesting routing strategies:")
    for i, context in enumerate(test_contexts, 1):
        print(f"\n--- Test Case {i} ---")
        print(f"Failure patterns: {context.failure_patterns}")

        for strategy in strategies:
            result = router.route_agents(context, strategy, max_agents=3)
            print(f"\n{strategy.value}:")
            print(f"  Selected agents: {result.selected_agents}")
            print(f"  Success probability: {result.estimated_success_probability:.2f}")
            if result.selected_agents:
                top_agent = result.selected_agents[0]
                print(f"  Top agent rationale: {result.routing_rationale.get(top_agent, 'N/A')}")

    # Export routing data
    router.export_routing_data("dynamic_routing_data.json")
    print(f"\nRouting data exported to dynamic_routing_data.json")

if __name__ == "__main__":
    main()