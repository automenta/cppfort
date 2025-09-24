#!/usr/bin/env python3
"""
Flexible Consensus Building System - Adapts to any agent count without predetermined rules.
Discovers consensus patterns dynamically and learns from successful consensus outcomes.
"""

import asyncio
import json
import time
import uuid
import math
import statistics
from pathlib import Path
from typing import Dict, Any, List, Optional, Union, Callable, Set, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from collections import defaultdict, Counter
from enum import Enum
import itertools

# Import existing systems
try:
    from agent_communication_protocol import get_communication_protocol, AgentMessage, MessageType
    from shared_state_manager import get_shared_state_manager
    INTEGRATION_AVAILABLE = True
except ImportError:
    INTEGRATION_AVAILABLE = False

class ConsensusStrategy(str, Enum):
    """Dynamically discovered consensus strategies"""
    SIMPLE_MAJORITY = "simple_majority"
    WEIGHTED_CONFIDENCE = "weighted_confidence"
    EXPERTISE_CLUSTERING = "expertise_clustering"
    ITERATIVE_REFINEMENT = "iterative_refinement"
    PROBABILISTIC_FUSION = "probabilistic_fusion"
    EMERGENT_LEADERSHIP = "emergent_leadership"
    MULTI_PHASE_VOTING = "multi_phase_voting"
    CONTINUOUS_CONSENSUS = "continuous_consensus"

@dataclass
class AgentContribution:
    """Dynamic agent contribution without predefined schema"""
    agent_id: str
    contribution: Any  # Can be any data structure
    confidence: float = 0.5
    timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)

    # Dynamic fields discovered at runtime
    inferred_expertise: List[str] = field(default_factory=list)
    contribution_type: str = "unknown"
    complexity_score: float = 0.0
    supporting_evidence: List[Any] = field(default_factory=list)

@dataclass
class ConsensusRound:
    """A round of consensus building"""
    round_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    round_number: int = 0
    participants: Set[str] = field(default_factory=set)
    contributions: List[AgentContribution] = field(default_factory=list)
    start_time: float = field(default_factory=time.time)
    end_time: Optional[float] = None

    # Dynamic consensus state
    emerging_patterns: Dict[str, Any] = field(default_factory=dict)
    cluster_analysis: Dict[str, Any] = field(default_factory=dict)
    convergence_metrics: Dict[str, float] = field(default_factory=dict)

@dataclass
class FlexibleConsensusResult:
    """Adaptive consensus result that grows with discovered patterns"""
    consensus_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    final_consensus: Any = None
    confidence_score: float = 0.0
    participant_count: int = 0
    rounds_completed: int = 0

    # Strategy that achieved consensus
    successful_strategy: ConsensusStrategy = ConsensusStrategy.SIMPLE_MAJORITY
    strategy_effectiveness: float = 0.0

    # Dynamic results
    consensus_quality_metrics: Dict[str, float] = field(default_factory=dict)
    agent_contributions_summary: Dict[str, Any] = field(default_factory=dict)
    dissenting_perspectives: List[AgentContribution] = field(default_factory=list)
    convergence_history: List[Dict[str, Any]] = field(default_factory=list)

    # Learning data
    successful_patterns: List[str] = field(default_factory=list)
    failed_strategies: List[str] = field(default_factory=list)
    adaptation_insights: Dict[str, Any] = field(default_factory=dict)

class DynamicExpertiseInference:
    """Infers agent expertise dynamically from contribution patterns"""

    def __init__(self):
        self.expertise_patterns: Dict[str, Dict[str, float]] = defaultdict(lambda: defaultdict(float))
        self.contribution_history: List[AgentContribution] = []

    def infer_expertise(self, contribution: AgentContribution) -> List[str]:
        """Infer agent expertise from contribution patterns"""
        if isinstance(contribution.contribution, dict):
            return self._infer_from_dict_structure(contribution)
        elif isinstance(contribution.contribution, str):
            return self._infer_from_text_content(contribution)
        elif isinstance(contribution.contribution, list):
            return self._infer_from_list_content(contribution)
        else:
            return ["general"]

    def _infer_from_dict_structure(self, contribution: AgentContribution) -> List[str]:
        """Infer expertise from dictionary structure and keys"""
        expertise = []
        data = contribution.contribution

        # Common key patterns that suggest expertise
        expertise_indicators = {
            'template': ['template', 'generic', 'metaprogramming', 'instantiation'],
            'parsing': ['ast', 'syntax', 'parse', 'token', 'grammar'],
            'analysis': ['analyze', 'diagnosis', 'issue', 'problem'],
            'generation': ['generate', 'emit', 'output', 'code'],
            'validation': ['validate', 'verify', 'check', 'test'],
            'optimization': ['optimize', 'performance', 'efficiency'],
            'debugging': ['debug', 'error', 'fix', 'trace'],
            'architecture': ['design', 'structure', 'architecture', 'pattern']
        }

        for expertise_area, indicators in expertise_indicators.items():
            if any(indicator in str(data).lower() for indicator in indicators):
                expertise.append(expertise_area)

        # Track patterns for learning
        agent_id = contribution.agent_id
        for exp in expertise:
            self.expertise_patterns[agent_id][exp] += contribution.confidence

        return expertise if expertise else ["general"]

    def _infer_from_text_content(self, contribution: AgentContribution) -> List[str]:
        """Infer expertise from text content patterns"""
        text = str(contribution.contribution).lower()
        expertise = []

        # Technical domain keywords
        domain_keywords = {
            'cpp2': ['cpp2', 'cppfront', 'metaclass', 'parameter'],
            'compilation': ['compile', 'compiler', 'transpile', 'build'],
            'templates': ['template', 'generic', 'typename', 'concept'],
            'memory': ['memory', 'safety', 'initialization', 'raii'],
            'concurrency': ['async', 'thread', 'parallel', 'concurrent'],
            'algorithms': ['algorithm', 'complexity', 'performance', 'optimization']
        }

        for domain, keywords in domain_keywords.items():
            if any(keyword in text for keyword in keywords):
                expertise.append(domain)

        return expertise if expertise else ["text_analysis"]

    def _infer_from_list_content(self, contribution: AgentContribution) -> List[str]:
        """Infer expertise from list content patterns"""
        items = contribution.contribution

        if all(isinstance(item, str) for item in items):
            # Text list - likely suggestions or categories
            return ["categorization", "recommendation"]
        elif all(isinstance(item, dict) for item in items):
            # Structured data list - likely analysis results
            return ["structured_analysis", "data_processing"]
        else:
            return ["data_aggregation"]

    def get_agent_expertise_profile(self, agent_id: str) -> Dict[str, float]:
        """Get accumulated expertise profile for an agent"""
        return dict(self.expertise_patterns[agent_id])

    def update_expertise_from_success(self, agent_id: str, successful_areas: List[str]):
        """Update expertise patterns when agent contributes to successful consensus"""
        for area in successful_areas:
            self.expertise_patterns[agent_id][area] += 0.1  # Boost successful expertise

class PatternDiscoveryEngine:
    """Discovers consensus patterns without predefined rules"""

    def __init__(self):
        self.discovered_patterns = {}
        self.pattern_effectiveness = defaultdict(float)
        self.convergence_signatures = []

    def discover_contribution_patterns(self, contributions: List[AgentContribution]) -> Dict[str, Any]:
        """Discover patterns in agent contributions"""
        if not contributions:
            return {}

        patterns = {
            "contribution_types": self._analyze_contribution_types(contributions),
            "confidence_distribution": self._analyze_confidence_patterns(contributions),
            "temporal_patterns": self._analyze_temporal_patterns(contributions),
            "similarity_clusters": self._discover_similarity_clusters(contributions),
            "complexity_analysis": self._analyze_complexity_patterns(contributions)
        }

        return patterns

    def _analyze_contribution_types(self, contributions: List[AgentContribution]) -> Dict[str, Any]:
        """Analyze types of contributions"""
        type_counts = Counter()
        type_examples = defaultdict(list)

        for contrib in contributions:
            contrib_type = type(contrib.contribution).__name__
            type_counts[contrib_type] += 1

            # Store example for pattern learning
            if len(type_examples[contrib_type]) < 3:
                type_examples[contrib_type].append(contrib.contribution)

        return {
            "type_distribution": dict(type_counts),
            "dominant_type": type_counts.most_common(1)[0][0] if type_counts else "unknown",
            "type_diversity": len(type_counts),
            "examples": dict(type_examples)
        }

    def _analyze_confidence_patterns(self, contributions: List[AgentContribution]) -> Dict[str, float]:
        """Analyze confidence distribution patterns"""
        confidences = [c.confidence for c in contributions]

        if not confidences:
            return {"mean": 0.0, "std": 0.0, "range": 0.0}

        return {
            "mean": statistics.mean(confidences),
            "std": statistics.stdev(confidences) if len(confidences) > 1 else 0.0,
            "median": statistics.median(confidences),
            "range": max(confidences) - min(confidences),
            "high_confidence_ratio": sum(1 for c in confidences if c > 0.7) / len(confidences)
        }

    def _analyze_temporal_patterns(self, contributions: List[AgentContribution]) -> Dict[str, Any]:
        """Analyze temporal patterns in contributions"""
        timestamps = [c.timestamp for c in contributions]

        if len(timestamps) < 2:
            return {"pattern": "insufficient_data"}

        timestamps.sort()
        intervals = [timestamps[i+1] - timestamps[i] for i in range(len(timestamps)-1)]

        return {
            "total_duration": timestamps[-1] - timestamps[0],
            "mean_interval": statistics.mean(intervals),
            "contribution_velocity": len(contributions) / (timestamps[-1] - timestamps[0] + 0.001),
            "clustering": "rapid" if statistics.mean(intervals) < 1.0 else "distributed"
        }

    def _discover_similarity_clusters(self, contributions: List[AgentContribution]) -> Dict[str, Any]:
        """Discover clusters of similar contributions"""

        # Simple similarity based on string representation
        similarities = {}
        clusters = []

        for i, contrib1 in enumerate(contributions):
            for j, contrib2 in enumerate(contributions[i+1:], i+1):
                similarity = self._calculate_similarity(contrib1.contribution, contrib2.contribution)
                similarities[(i, j)] = similarity

        # Find groups with high similarity (> 0.7)
        high_similarity_pairs = [(pair, sim) for pair, sim in similarities.items() if sim > 0.7]

        return {
            "high_similarity_count": len(high_similarity_pairs),
            "max_similarity": max(similarities.values()) if similarities else 0.0,
            "average_similarity": statistics.mean(similarities.values()) if similarities else 0.0,
            "potential_clusters": len(set(pair[0] for pair, sim in high_similarity_pairs))
        }

    def _calculate_similarity(self, contrib1: Any, contrib2: Any) -> float:
        """Calculate similarity between two contributions"""

        # Convert to strings for basic comparison
        str1 = str(contrib1).lower()
        str2 = str(contrib2).lower()

        # Simple Jaccard similarity on words
        words1 = set(str1.split())
        words2 = set(str2.split())

        if not words1 and not words2:
            return 1.0
        if not words1 or not words2:
            return 0.0

        intersection = words1 & words2
        union = words1 | words2

        return len(intersection) / len(union)

    def _analyze_complexity_patterns(self, contributions: List[AgentContribution]) -> Dict[str, float]:
        """Analyze complexity patterns in contributions"""
        complexity_scores = []

        for contrib in contributions:
            complexity = self._calculate_contribution_complexity(contrib.contribution)
            contrib.complexity_score = complexity
            complexity_scores.append(complexity)

        return {
            "mean_complexity": statistics.mean(complexity_scores) if complexity_scores else 0.0,
            "complexity_variance": statistics.variance(complexity_scores) if len(complexity_scores) > 1 else 0.0,
            "max_complexity": max(complexity_scores) if complexity_scores else 0.0
        }

    def _calculate_contribution_complexity(self, contribution: Any) -> float:
        """Calculate complexity score for a contribution"""

        if isinstance(contribution, dict):
            # Dictionary complexity based on depth and key count
            depth = self._calculate_dict_depth(contribution)
            key_count = len(contribution)
            return min((depth * 0.3 + key_count * 0.1), 1.0)

        elif isinstance(contribution, list):
            # List complexity based on length and element diversity
            length_score = min(len(contribution) * 0.05, 0.8)
            diversity_score = len(set(type(item).__name__ for item in contribution)) * 0.1
            return min(length_score + diversity_score, 1.0)

        elif isinstance(contribution, str):
            # String complexity based on length and word diversity
            word_count = len(contribution.split())
            unique_words = len(set(contribution.lower().split()))
            return min((word_count * 0.01 + unique_words * 0.02), 1.0)

        else:
            return 0.1  # Default low complexity for unknown types

    def _calculate_dict_depth(self, d: Dict, current_depth: int = 0) -> int:
        """Calculate maximum depth of nested dictionary"""
        if current_depth > 10:  # Prevent infinite recursion
            return current_depth

        if not isinstance(d, dict):
            return current_depth

        if not d:
            return current_depth

        return max(
            self._calculate_dict_depth(v, current_depth + 1)
            for v in d.values()
            if isinstance(v, dict)
        ) or current_depth

class AdaptiveConsensusStrategies:
    """Adaptive consensus strategies that learn and evolve"""

    def __init__(self):
        self.strategy_success_rates = defaultdict(lambda: {"attempts": 0, "successes": 0})
        self.strategy_effectiveness_by_context = defaultdict(lambda: defaultdict(list))

    async def simple_majority_consensus(self, contributions: List[AgentContribution]) -> Tuple[Any, float]:
        """Simple majority vote with similarity clustering"""

        if not contributions:
            return None, 0.0

        if len(contributions) == 1:
            return contributions[0].contribution, contributions[0].confidence

        # Group similar contributions
        clusters = self._cluster_similar_contributions(contributions)

        # Find largest cluster
        largest_cluster = max(clusters, key=len)

        # Calculate consensus confidence
        cluster_confidences = [c.confidence for c in largest_cluster]
        consensus_confidence = statistics.mean(cluster_confidences)

        # Take the contribution with highest confidence in the cluster
        consensus_contrib = max(largest_cluster, key=lambda x: x.confidence)

        return consensus_contrib.contribution, consensus_confidence

    async def weighted_confidence_consensus(self, contributions: List[AgentContribution]) -> Tuple[Any, float]:
        """Weighted consensus based on confidence scores"""

        if not contributions:
            return None, 0.0

        # Sort by confidence
        sorted_contributions = sorted(contributions, key=lambda x: x.confidence, reverse=True)

        # Use top confidence contribution as base
        base_contribution = sorted_contributions[0]

        # If multiple high-confidence contributions exist, try to merge
        high_confidence_contribs = [c for c in contributions if c.confidence > 0.7]

        if len(high_confidence_contribs) > 1:
            merged_result = await self._attempt_merge_contributions(high_confidence_contribs)
            if merged_result:
                return merged_result, statistics.mean([c.confidence for c in high_confidence_contribs])

        return base_contribution.contribution, base_contribution.confidence

    async def iterative_refinement_consensus(self, contributions: List[AgentContribution], max_rounds: int = 3) -> Tuple[Any, float]:
        """Iterative refinement through multiple consensus rounds"""

        current_contributions = contributions
        best_consensus = None
        best_confidence = 0.0

        for round_num in range(max_rounds):
            # Apply majority consensus to current contributions
            round_result, round_confidence = await self.simple_majority_consensus(current_contributions)

            if round_confidence > best_confidence:
                best_consensus = round_result
                best_confidence = round_confidence

            # If confidence is high enough, stop early
            if round_confidence > 0.8:
                break

            # Prepare for next round - keep only contributions that agree with current result
            if round_result is not None:
                current_contributions = [
                    c for c in current_contributions
                    if self._contributions_similar(c.contribution, round_result)
                ]

            # If we have too few contributions, break
            if len(current_contributions) < 2:
                break

        return best_consensus, best_confidence

    async def probabilistic_fusion_consensus(self, contributions: List[AgentContribution]) -> Tuple[Any, float]:
        """Probabilistic fusion of contributions"""

        if not contributions:
            return None, 0.0

        # Calculate probability weights
        total_confidence = sum(c.confidence for c in contributions)
        if total_confidence == 0:
            return contributions[0].contribution, 0.0

        # Weight contributions by confidence
        probability_weights = [c.confidence / total_confidence for c in contributions]

        # Select contribution probabilistically
        import random
        selected_idx = random.choices(range(len(contributions)), weights=probability_weights)[0]
        selected_contribution = contributions[selected_idx]

        # Calculate fusion confidence
        fusion_confidence = sum(
            c.confidence * w for c, w in zip(contributions, probability_weights)
        )

        return selected_contribution.contribution, fusion_confidence

    def _cluster_similar_contributions(self, contributions: List[AgentContribution]) -> List[List[AgentContribution]]:
        """Cluster similar contributions together"""

        if not contributions:
            return []

        clusters = []
        unclustered = contributions.copy()

        while unclustered:
            # Start new cluster with first unclustered item
            current_cluster = [unclustered.pop(0)]

            # Find similar contributions to add to cluster
            to_remove = []
            for i, contrib in enumerate(unclustered):
                # Check similarity with cluster members
                if any(self._contributions_similar(contrib.contribution, cluster_member.contribution)
                      for cluster_member in current_cluster):
                    current_cluster.append(contrib)
                    to_remove.append(i)

            # Remove clustered items (in reverse order to maintain indices)
            for i in reversed(to_remove):
                unclustered.pop(i)

            clusters.append(current_cluster)

        return clusters

    def _contributions_similar(self, contrib1: Any, contrib2: Any, threshold: float = 0.6) -> bool:
        """Check if two contributions are similar"""

        # Handle different types
        if type(contrib1) != type(contrib2):
            return False

        if isinstance(contrib1, str) and isinstance(contrib2, str):
            # String similarity
            words1 = set(contrib1.lower().split())
            words2 = set(contrib2.lower().split())

            if not words1 and not words2:
                return True
            if not words1 or not words2:
                return False

            jaccard = len(words1 & words2) / len(words1 | words2)
            return jaccard > threshold

        elif isinstance(contrib1, dict) and isinstance(contrib2, dict):
            # Dictionary similarity based on common keys and values
            keys1, keys2 = set(contrib1.keys()), set(contrib2.keys())

            if not keys1 and not keys2:
                return True
            if not keys1 or not keys2:
                return False

            key_similarity = len(keys1 & keys2) / len(keys1 | keys2)
            return key_similarity > threshold

        elif isinstance(contrib1, list) and isinstance(contrib2, list):
            # List similarity based on common elements
            set1, set2 = set(map(str, contrib1)), set(map(str, contrib2))

            if not set1 and not set2:
                return True
            if not set1 or not set2:
                return False

            jaccard = len(set1 & set2) / len(set1 | set2)
            return jaccard > threshold

        else:
            # For other types, use string representation
            return str(contrib1) == str(contrib2)

    async def _attempt_merge_contributions(self, contributions: List[AgentContribution]) -> Optional[Any]:
        """Attempt to merge similar contributions"""

        if not contributions:
            return None

        if len(contributions) == 1:
            return contributions[0].contribution

        # Try different merge strategies based on contribution types
        first_contrib = contributions[0].contribution

        if isinstance(first_contrib, dict):
            # Merge dictionaries
            merged = {}
            for contrib in contributions:
                if isinstance(contrib.contribution, dict):
                    merged.update(contrib.contribution)
            return merged if merged else None

        elif isinstance(first_contrib, list):
            # Combine lists
            merged = []
            for contrib in contributions:
                if isinstance(contrib.contribution, list):
                    merged.extend(contrib.contribution)
            return merged if merged else None

        elif isinstance(first_contrib, str):
            # Combine strings
            combined = " ".join(
                contrib.contribution for contrib in contributions
                if isinstance(contrib.contribution, str)
            )
            return combined if combined else None

        else:
            # Can't merge, return highest confidence contribution
            return max(contributions, key=lambda x: x.confidence).contribution

    def record_strategy_outcome(self, strategy: ConsensusStrategy, success: bool, context: Dict[str, Any]):
        """Record the outcome of a consensus strategy"""
        self.strategy_success_rates[strategy]["attempts"] += 1
        if success:
            self.strategy_success_rates[strategy]["successes"] += 1

        # Record effectiveness by context
        effectiveness = 1.0 if success else 0.0
        context_key = f"{context.get('agent_count', 0)}_{context.get('complexity', 'low')}"
        self.strategy_effectiveness_by_context[strategy][context_key].append(effectiveness)

    def get_best_strategy_for_context(self, context: Dict[str, Any]) -> ConsensusStrategy:
        """Get the best strategy for a given context"""

        context_key = f"{context.get('agent_count', 0)}_{context.get('complexity', 'low')}"

        best_strategy = ConsensusStrategy.SIMPLE_MAJORITY
        best_effectiveness = 0.0

        for strategy, context_data in self.strategy_effectiveness_by_context.items():
            if context_key in context_data:
                effectiveness = statistics.mean(context_data[context_key])
                if effectiveness > best_effectiveness:
                    best_effectiveness = effectiveness
                    best_strategy = ConsensusStrategy(strategy)

        return best_strategy

class FlexibleConsensusBuilder:
    """
    Flexible consensus building system that adapts to any agent count
    without predetermined rules.
    """

    def __init__(self):
        self.expertise_inference = DynamicExpertiseInference()
        self.pattern_discovery = PatternDiscoveryEngine()
        self.consensus_strategies = AdaptiveConsensusStrategies()

        # State tracking
        self.active_consensus_sessions = {}
        self.consensus_history = []
        self.learning_enabled = True

        # Integration with other systems
        if INTEGRATION_AVAILABLE:
            self.communication_protocol = get_communication_protocol()
            self.state_manager = get_shared_state_manager()
        else:
            self.communication_protocol = None
            self.state_manager = None

    async def start_consensus(self, consensus_id: Optional[str] = None, timeout: float = 60.0) -> str:
        """Start a new consensus session"""

        if consensus_id is None:
            consensus_id = str(uuid.uuid4())

        session = {
            "consensus_id": consensus_id,
            "start_time": time.time(),
            "timeout": timeout,
            "rounds": [],
            "participants": set(),
            "contributions": [],
            "status": "active"
        }

        self.active_consensus_sessions[consensus_id] = session

        # Store in shared state if available
        if self.state_manager:
            self.state_manager.set_state(
                f"consensus.sessions.{consensus_id}",
                session,
                "consensus_builder",
                {"session_type": "flexible_consensus"}
            )

        return consensus_id

    async def add_contribution(self, consensus_id: str, agent_id: str, contribution: Any,
                            confidence: float = 0.5, metadata: Dict[str, Any] = None) -> bool:
        """Add an agent contribution to consensus"""

        if consensus_id not in self.active_consensus_sessions:
            return False

        session = self.active_consensus_sessions[consensus_id]

        # Create contribution record
        agent_contribution = AgentContribution(
            agent_id=agent_id,
            contribution=contribution,
            confidence=confidence,
            metadata=metadata or {}
        )

        # Infer expertise dynamically
        agent_contribution.inferred_expertise = self.expertise_inference.infer_expertise(agent_contribution)
        agent_contribution.contribution_type = type(contribution).__name__

        # Add to session
        session["contributions"].append(agent_contribution)
        session["participants"].add(agent_id)

        # Update shared state
        if self.state_manager:
            self.state_manager.set_state(
                f"consensus.sessions.{consensus_id}",
                session,
                "consensus_builder"
            )

        return True

    async def build_consensus(self, consensus_id: str, strategy: Optional[ConsensusStrategy] = None) -> FlexibleConsensusResult:
        """Build consensus using adaptive strategies"""

        if consensus_id not in self.active_consensus_sessions:
            return FlexibleConsensusResult(consensus_id=consensus_id, confidence_score=0.0)

        session = self.active_consensus_sessions[consensus_id]
        contributions = session["contributions"]

        if not contributions:
            return FlexibleConsensusResult(consensus_id=consensus_id, confidence_score=0.0)

        # Discover patterns in contributions
        patterns = self.pattern_discovery.discover_contribution_patterns(contributions)

        # Select strategy if not provided
        if strategy is None:
            context = {
                "agent_count": len(session["participants"]),
                "complexity": self._assess_consensus_complexity(contributions, patterns),
                "patterns": patterns
            }
            strategy = self.consensus_strategies.get_best_strategy_for_context(context)

        # Apply selected strategy
        consensus_result, confidence = await self._apply_consensus_strategy(strategy, contributions)

        # Build result
        result = FlexibleConsensusResult(
            consensus_id=consensus_id,
            final_consensus=consensus_result,
            confidence_score=confidence,
            participant_count=len(session["participants"]),
            rounds_completed=len(session["rounds"]) + 1,
            successful_strategy=strategy,
            strategy_effectiveness=confidence,
            consensus_quality_metrics=self._calculate_quality_metrics(contributions, patterns),
            agent_contributions_summary=self._summarize_contributions(contributions),
            convergence_history=[{"patterns": patterns, "strategy": strategy, "confidence": confidence}]
        )

        # Update session status
        session["status"] = "completed"
        session["result"] = result

        # Learn from this consensus
        if self.learning_enabled:
            await self._learn_from_consensus(result, contributions, patterns)

        # Store in history
        self.consensus_history.append(result)

        # Notify participants if communication available
        if self.communication_protocol:
            await self._notify_consensus_completion(consensus_id, result)

        return result

    async def _apply_consensus_strategy(self, strategy: ConsensusStrategy,
                                      contributions: List[AgentContribution]) -> Tuple[Any, float]:
        """Apply the selected consensus strategy"""

        try:
            if strategy == ConsensusStrategy.SIMPLE_MAJORITY:
                return await self.consensus_strategies.simple_majority_consensus(contributions)
            elif strategy == ConsensusStrategy.WEIGHTED_CONFIDENCE:
                return await self.consensus_strategies.weighted_confidence_consensus(contributions)
            elif strategy == ConsensusStrategy.ITERATIVE_REFINEMENT:
                return await self.consensus_strategies.iterative_refinement_consensus(contributions)
            elif strategy == ConsensusStrategy.PROBABILISTIC_FUSION:
                return await self.consensus_strategies.probabilistic_fusion_consensus(contributions)
            else:
                # Fallback to simple majority
                return await self.consensus_strategies.simple_majority_consensus(contributions)

        except Exception as e:
            print(f"Consensus strategy error: {e}")
            # Emergency fallback - return highest confidence contribution
            if contributions:
                best_contrib = max(contributions, key=lambda x: x.confidence)
                return best_contrib.contribution, best_contrib.confidence
            return None, 0.0

    def _assess_consensus_complexity(self, contributions: List[AgentContribution],
                                   patterns: Dict[str, Any]) -> str:
        """Assess the complexity of the consensus problem"""

        complexity_factors = []

        # Agent count complexity
        agent_count = len(set(c.agent_id for c in contributions))
        if agent_count > 10:
            complexity_factors.append("high_agent_count")
        elif agent_count > 5:
            complexity_factors.append("medium_agent_count")

        # Contribution diversity complexity
        type_diversity = patterns.get("contribution_types", {}).get("type_diversity", 1)
        if type_diversity > 3:
            complexity_factors.append("high_diversity")

        # Confidence variance complexity
        confidence_patterns = patterns.get("confidence_distribution", {})
        confidence_variance = confidence_patterns.get("std", 0.0)
        if confidence_variance > 0.3:
            complexity_factors.append("high_disagreement")

        # Determine overall complexity
        if len(complexity_factors) >= 3:
            return "high"
        elif len(complexity_factors) >= 2:
            return "medium"
        else:
            return "low"

    def _calculate_quality_metrics(self, contributions: List[AgentContribution],
                                 patterns: Dict[str, Any]) -> Dict[str, float]:
        """Calculate quality metrics for consensus"""

        if not contributions:
            return {}

        # Participation quality
        agent_count = len(set(c.agent_id for c in contributions))
        participation_score = min(agent_count / 5.0, 1.0)  # Optimal around 5 agents

        # Confidence quality
        confidences = [c.confidence for c in contributions]
        confidence_quality = statistics.mean(confidences)

        # Diversity quality (moderate diversity is good)
        type_diversity = patterns.get("contribution_types", {}).get("type_diversity", 1)
        diversity_score = min(type_diversity / 3.0, 1.0)

        # Temporal quality (not too rushed, not too slow)
        temporal_patterns = patterns.get("temporal_patterns", {})
        velocity = temporal_patterns.get("contribution_velocity", 0.0)
        temporal_score = 1.0 if 0.1 <= velocity <= 2.0 else 0.5

        return {
            "participation_quality": participation_score,
            "confidence_quality": confidence_quality,
            "diversity_quality": diversity_score,
            "temporal_quality": temporal_score,
            "overall_quality": statistics.mean([
                participation_score, confidence_quality, diversity_score, temporal_score
            ])
        }

    def _summarize_contributions(self, contributions: List[AgentContribution]) -> Dict[str, Any]:
        """Summarize agent contributions"""

        summary = {
            "total_contributions": len(contributions),
            "unique_agents": len(set(c.agent_id for c in contributions)),
            "contribution_types": Counter(c.contribution_type for c in contributions),
            "expertise_areas": Counter(
                expertise for c in contributions for expertise in c.inferred_expertise
            ),
            "confidence_stats": {
                "mean": statistics.mean([c.confidence for c in contributions]),
                "max": max([c.confidence for c in contributions]),
                "min": min([c.confidence for c in contributions])
            }
        }

        return summary

    async def _learn_from_consensus(self, result: FlexibleConsensusResult,
                                  contributions: List[AgentContribution],
                                  patterns: Dict[str, Any]):
        """Learn from consensus outcome to improve future performance"""

        # Record strategy effectiveness
        success = result.confidence_score > 0.6  # Define success threshold
        context = {
            "agent_count": result.participant_count,
            "complexity": self._assess_consensus_complexity(contributions, patterns)
        }

        self.consensus_strategies.record_strategy_outcome(result.successful_strategy, success, context)

        # Update agent expertise based on successful contributions
        if success:
            for contrib in contributions:
                if contrib.confidence > 0.7:  # High confidence contributors
                    self.expertise_inference.update_expertise_from_success(
                        contrib.agent_id, contrib.inferred_expertise
                    )

        # Store learning insights
        if self.state_manager:
            learning_data = {
                "timestamp": time.time(),
                "consensus_id": result.consensus_id,
                "success": success,
                "strategy_used": result.successful_strategy,
                "context": context,
                "insights": patterns
            }

            self.state_manager.merge_state(
                "consensus.learning_data",
                {"sessions": [learning_data]},
                "consensus_builder"
            )

    async def _notify_consensus_completion(self, consensus_id: str, result: FlexibleConsensusResult):
        """Notify participants about consensus completion"""

        if not self.communication_protocol:
            return

        session = self.active_consensus_sessions.get(consensus_id, {})
        participants = session.get("participants", set())

        for agent_id in participants:
            message = AgentMessage(
                sender_id="consensus_builder",
                recipient_id=agent_id,
                message_type=MessageType.NOTIFICATION,
                content={
                    "type": "consensus_completed",
                    "consensus_id": consensus_id,
                    "result": {
                        "consensus": result.final_consensus,
                        "confidence": result.confidence_score,
                        "your_contribution_included": any(
                            c.agent_id == agent_id for c in session.get("contributions", [])
                        )
                    }
                },
                metadata={"consensus_notification": True}
            )

            await self.communication_protocol.send_message(message)

    async def get_consensus_status(self, consensus_id: str) -> Dict[str, Any]:
        """Get status of a consensus session"""

        if consensus_id not in self.active_consensus_sessions:
            return {"error": "Consensus session not found"}

        session = self.active_consensus_sessions[consensus_id]

        return {
            "consensus_id": consensus_id,
            "status": session["status"],
            "participants": len(session["participants"]),
            "contributions": len(session["contributions"]),
            "duration": time.time() - session["start_time"],
            "timeout_remaining": max(0, session["timeout"] - (time.time() - session["start_time"]))
        }

    def get_learning_summary(self) -> Dict[str, Any]:
        """Get summary of learning from consensus history"""

        if not self.consensus_history:
            return {"message": "No consensus history available"}

        strategy_usage = Counter(r.successful_strategy for r in self.consensus_history)
        success_rates = {}

        for strategy in ConsensusStrategy:
            strategy_results = [r for r in self.consensus_history if r.successful_strategy == strategy]
            if strategy_results:
                successes = sum(1 for r in strategy_results if r.confidence_score > 0.6)
                success_rates[strategy] = successes / len(strategy_results)

        return {
            "total_consensus_sessions": len(self.consensus_history),
            "strategy_usage": dict(strategy_usage),
            "strategy_success_rates": success_rates,
            "average_confidence": statistics.mean([r.confidence_score for r in self.consensus_history]),
            "average_participants": statistics.mean([r.participant_count for r in self.consensus_history]),
            "expertise_learned": len(self.expertise_inference.expertise_patterns)
        }

# Global instance
_flexible_consensus_builder = None

def get_flexible_consensus_builder() -> FlexibleConsensusBuilder:
    """Get singleton flexible consensus builder"""
    global _flexible_consensus_builder
    if _flexible_consensus_builder is None:
        _flexible_consensus_builder = FlexibleConsensusBuilder()
    return _flexible_consensus_builder

# Convenience functions
async def start_flexible_consensus(timeout: float = 60.0) -> str:
    """Start a new flexible consensus session"""
    builder = get_flexible_consensus_builder()
    return await builder.start_consensus(timeout=timeout)

async def contribute_to_consensus(consensus_id: str, agent_id: str, contribution: Any, confidence: float = 0.5) -> bool:
    """Add contribution to consensus session"""
    builder = get_flexible_consensus_builder()
    return await builder.add_contribution(consensus_id, agent_id, contribution, confidence)

async def finalize_consensus(consensus_id: str) -> FlexibleConsensusResult:
    """Finalize consensus and get result"""
    builder = get_flexible_consensus_builder()
    return await builder.build_consensus(consensus_id)

if __name__ == "__main__":
    # Test the flexible consensus builder
    async def test_flexible_consensus():
        builder = FlexibleConsensusBuilder()

        # Start consensus
        consensus_id = await builder.start_consensus()
        print(f"Started consensus: {consensus_id}")

        # Add various contributions
        contributions = [
            ("agent_1", {"diagnosis": "template_error", "fix": "add struct support"}, 0.9),
            ("agent_2", {"diagnosis": "template_error", "fix": "update grammar"}, 0.8),
            ("agent_3", "Template parsing needs struct after template", 0.7),
            ("agent_4", ["template_fix", "grammar_update", "struct_support"], 0.6),
            ("agent_5", {"issue": "parsing", "solution": "extend parser"}, 0.85)
        ]

        for agent_id, contribution, confidence in contributions:
            await builder.add_contribution(consensus_id, agent_id, contribution, confidence)

        # Build consensus
        result = await builder.build_consensus(consensus_id)

        print(f"Consensus result: {result.final_consensus}")
        print(f"Confidence: {result.confidence_score:.2f}")
        print(f"Strategy used: {result.successful_strategy}")
        print(f"Quality metrics: {result.consensus_quality_metrics}")

        # Get learning summary
        learning = builder.get_learning_summary()
        print(f"Learning summary: {learning}")

    asyncio.run(test_flexible_consensus())