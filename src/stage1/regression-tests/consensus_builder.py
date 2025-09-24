#!/usr/bin/env python3
"""
Advanced Consensus Building for LCEL Agent Teams.
Implements voting mechanisms, expert domain routing, and confidence weighting.
"""

import json
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import statistics
from collections import Counter, defaultdict

class ConsensusMethod(str, Enum):
    """Methods for building consensus among agents"""
    MAJORITY_VOTE = "majority_vote"
    CONFIDENCE_WEIGHTED = "confidence_weighted"
    EXPERT_DOMAIN_ROUTING = "expert_domain_routing"
    BAYESIAN_FUSION = "bayesian_fusion"
    ENSEMBLE_VALIDATION = "ensemble_validation"

@dataclass
class AgentVote:
    """Individual agent vote with confidence and reasoning"""
    agent_name: str
    diagnosis: str
    confidence: float
    evidence: List[str]
    suggested_actions: List[str]
    domain_expertise: List[str]  # e.g., ["template", "namespace", "parser"]

@dataclass
class ConsensusResult:
    """Result of consensus building process"""
    final_diagnosis: str
    confidence: float
    agreement_score: float  # 0-1, how much agents agree
    contributing_agents: List[str]
    dissenting_opinions: List[AgentVote]
    action_plan: List[str]
    method_used: ConsensusMethod
    evidence_strength: float

class AdvancedConsensusBuilder:
    """
    Advanced consensus building for multi-agent analysis.
    Combines voting, expertise weighting, and domain routing.
    """

    def __init__(self):
        # Domain expertise mapping for agents
        self.agent_domains = {
            "parser": ["syntax", "ast", "grammar", "tokens"],
            "emitter": ["codegen", "transpilation", "cpp_output"],
            "template": ["templates", "generics", "macros", "metaprogramming"],
            "namespace": ["namespaces", "scope", "modules", "isolation"],
            "regression": ["fixes", "validation", "testing", "hypotheses"],
            "tokenizer": ["lexing", "tokens", "preprocessing"],
            "statement": ["control_flow", "loops", "conditionals", "blocks"],
            "type": ["type_system", "inference", "checking", "safety"],
            "syntax": ["grammar", "parsing", "validation", "syntax_trees"],
            "integration": ["system_integration", "compilation", "linking"],
            "performance": ["optimization", "benchmarking", "profiling"],
            "security": ["safety", "security", "initialization", "memory"],
            "validation": ["verification", "testing", "quality_assurance"]
        }

        # Confidence thresholds for different consensus methods
        self.confidence_thresholds = {
            ConsensusMethod.MAJORITY_VOTE: 0.5,
            ConsensusMethod.CONFIDENCE_WEIGHTED: 0.6,
            ConsensusMethod.EXPERT_DOMAIN_ROUTING: 0.7,
            ConsensusMethod.BAYESIAN_FUSION: 0.8,
            ConsensusMethod.ENSEMBLE_VALIDATION: 0.9
        }

    def extract_agent_votes(self, agent_outputs: Dict[str, Any], agent_sequence: List[str]) -> List[AgentVote]:
        """Extract structured votes from agent outputs"""
        votes = []

        for agent_name in agent_sequence:
            output = agent_outputs.get(agent_name, {})

            # Skip if agent had errors
            if f"{agent_name}_error" in agent_outputs:
                continue

            # Extract diagnosis and confidence
            diagnosis = "unknown"
            confidence = 0.5
            evidence = []
            suggested_actions = []

            if isinstance(output, dict):
                # Handle different agent output formats
                if "issues" in output:
                    issues = output["issues"]
                    if issues:
                        if isinstance(issues[0], dict):
                            diagnosis = issues[0].get("issue_type", "unknown")
                            confidence = issues[0].get("confidence", 0.5)
                            evidence.append(issues[0].get("description", ""))
                        else:
                            diagnosis = str(issues[0])

                if "suggestions" in output:
                    suggestions = output["suggestions"]
                    for suggestion in suggestions:
                        if isinstance(suggestion, dict):
                            suggested_actions.append(suggestion.get("fix", ""))
                            if "confidence" in suggestion:
                                confidence = max(confidence, suggestion["confidence"])

                # Handle regression agent outputs
                if "hypotheses" in output:
                    hypotheses = output["hypotheses"]
                    if hypotheses:
                        hyp = hypotheses[0]  # Take top hypothesis
                        diagnosis = hyp.get("hypothesized_cause", "unknown")
                        confidence = hyp.get("confidence", 0.5)
                        evidence.append(hyp.get("delta_summary", ""))
                        suggested_actions.append(hyp.get("suggested_fix", ""))

            # Get domain expertise for this agent
            domain_expertise = self.agent_domains.get(agent_name, [])

            vote = AgentVote(
                agent_name=agent_name,
                diagnosis=diagnosis,
                confidence=confidence,
                evidence=evidence,
                suggested_actions=suggested_actions,
                domain_expertise=domain_expertise
            )

            votes.append(vote)

        return votes

    def majority_vote_consensus(self, votes: List[AgentVote]) -> ConsensusResult:
        """Simple majority vote with confidence averaging"""
        if not votes:
            return self._empty_consensus(ConsensusMethod.MAJORITY_VOTE)

        # Count diagnoses
        diagnosis_votes = [vote.diagnosis for vote in votes]
        diagnosis_counter = Counter(diagnosis_votes)

        # Get majority diagnosis
        majority_diagnosis = diagnosis_counter.most_common(1)[0][0]
        majority_count = diagnosis_counter[majority_diagnosis]

        # Calculate agreement score
        agreement_score = majority_count / len(votes)

        # Get supporting agents and average confidence
        supporting_votes = [vote for vote in votes if vote.diagnosis == majority_diagnosis]
        dissenting_votes = [vote for vote in votes if vote.diagnosis != majority_diagnosis]

        avg_confidence = statistics.mean([vote.confidence for vote in supporting_votes])

        # Combine action plans
        action_plan = []
        for vote in supporting_votes:
            action_plan.extend(vote.suggested_actions)

        # Remove duplicates while preserving order
        action_plan = list(dict.fromkeys(action_plan))

        return ConsensusResult(
            final_diagnosis=majority_diagnosis,
            confidence=avg_confidence,
            agreement_score=agreement_score,
            contributing_agents=[vote.agent_name for vote in supporting_votes],
            dissenting_opinions=dissenting_votes,
            action_plan=action_plan,
            method_used=ConsensusMethod.MAJORITY_VOTE,
            evidence_strength=agreement_score
        )

    def confidence_weighted_consensus(self, votes: List[AgentVote]) -> ConsensusResult:
        """Consensus weighted by agent confidence scores"""
        if not votes:
            return self._empty_consensus(ConsensusMethod.CONFIDENCE_WEIGHTED)

        # Group votes by diagnosis
        diagnosis_groups = defaultdict(list)
        for vote in votes:
            diagnosis_groups[vote.diagnosis].append(vote)

        # Calculate weighted scores for each diagnosis
        weighted_scores = {}
        for diagnosis, group_votes in diagnosis_groups.items():
            total_weight = sum(vote.confidence for vote in group_votes)
            weighted_scores[diagnosis] = total_weight

        # Get highest weighted diagnosis
        final_diagnosis = max(weighted_scores, key=weighted_scores.get)
        supporting_votes = diagnosis_groups[final_diagnosis]

        # Calculate weighted confidence
        total_confidence = weighted_scores[final_diagnosis]
        total_possible = sum(weighted_scores.values())
        final_confidence = total_confidence / len(supporting_votes)  # Average confidence
        agreement_score = total_confidence / total_possible if total_possible > 0 else 0

        # Get dissenting opinions
        dissenting_votes = []
        for diagnosis, group_votes in diagnosis_groups.items():
            if diagnosis != final_diagnosis:
                dissenting_votes.extend(group_votes)

        # Combine actions weighted by confidence
        action_plan = []
        for vote in sorted(supporting_votes, key=lambda x: x.confidence, reverse=True):
            action_plan.extend(vote.suggested_actions)
        action_plan = list(dict.fromkeys(action_plan))

        return ConsensusResult(
            final_diagnosis=final_diagnosis,
            confidence=final_confidence,
            agreement_score=agreement_score,
            contributing_agents=[vote.agent_name for vote in supporting_votes],
            dissenting_opinions=dissenting_votes,
            action_plan=action_plan,
            method_used=ConsensusMethod.CONFIDENCE_WEIGHTED,
            evidence_strength=agreement_score
        )

    def expert_domain_routing_consensus(self, votes: List[AgentVote], problem_domain: str = None) -> ConsensusResult:
        """Route to domain experts and weight their opinions higher"""
        if not votes:
            return self._empty_consensus(ConsensusMethod.EXPERT_DOMAIN_ROUTING)

        # Infer problem domain from votes if not provided
        if not problem_domain:
            problem_domain = self._infer_problem_domain(votes)

        # Weight votes based on domain expertise
        weighted_votes = []
        for vote in votes:
            # Calculate expertise weight for this domain
            expertise_weight = 1.0
            if problem_domain in vote.domain_expertise:
                expertise_weight = 2.0  # Double weight for domain experts
            elif any(domain in vote.domain_expertise for domain in ["parser", "syntax", "validation"]):
                expertise_weight = 1.5  # Moderate weight for general experts

            # Combine confidence and expertise
            effective_confidence = vote.confidence * expertise_weight
            weighted_votes.append((vote, effective_confidence))

        # Sort by effective confidence
        weighted_votes.sort(key=lambda x: x[1], reverse=True)

        # Take top expert opinion as primary
        primary_vote, primary_weight = weighted_votes[0]

        # Get supporting votes (same diagnosis)
        supporting_votes = [vote for vote, weight in weighted_votes
                           if vote.diagnosis == primary_vote.diagnosis]

        # Calculate agreement among experts
        expert_votes = [vote for vote in votes
                       if problem_domain in vote.domain_expertise]
        if expert_votes:
            expert_diagnoses = [vote.diagnosis for vote in expert_votes]
            expert_agreement = expert_diagnoses.count(primary_vote.diagnosis) / len(expert_diagnoses)
        else:
            expert_agreement = 1.0  # No experts available

        # Get dissenting opinions
        dissenting_votes = [vote for vote in votes
                           if vote.diagnosis != primary_vote.diagnosis]

        return ConsensusResult(
            final_diagnosis=primary_vote.diagnosis,
            confidence=primary_vote.confidence,
            agreement_score=expert_agreement,
            contributing_agents=[vote.agent_name for vote in supporting_votes],
            dissenting_opinions=dissenting_votes,
            action_plan=primary_vote.suggested_actions,
            method_used=ConsensusMethod.EXPERT_DOMAIN_ROUTING,
            evidence_strength=primary_weight / 2.0  # Normalize back
        )

    def _infer_problem_domain(self, votes: List[AgentVote]) -> str:
        """Infer the problem domain from agent diagnoses"""
        domain_keywords = {
            "template": ["template", "generic", "macro"],
            "namespace": ["namespace", "scope", "module"],
            "syntax": ["syntax", "grammar", "parse"],
            "type": ["type", "typing", "inference"],
            "initialization": ["init", "safety", "uninitialized"],
            "memory": ["memory", "pointer", "reference"]
        }

        domain_scores = defaultdict(int)
        for vote in votes:
            diagnosis_lower = vote.diagnosis.lower()
            for domain, keywords in domain_keywords.items():
                for keyword in keywords:
                    if keyword in diagnosis_lower:
                        domain_scores[domain] += 1

        return max(domain_scores, key=domain_scores.get) if domain_scores else "general"

    def build_consensus(self, agent_outputs: Dict[str, Any], agent_sequence: List[str],
                       method: ConsensusMethod = ConsensusMethod.CONFIDENCE_WEIGHTED,
                       problem_domain: str = None) -> ConsensusResult:
        """Main consensus building method with multiple strategies"""

        # Extract structured votes from agent outputs
        votes = self.extract_agent_votes(agent_outputs, agent_sequence)

        if not votes:
            return self._empty_consensus(method)

        # Apply selected consensus method
        if method == ConsensusMethod.MAJORITY_VOTE:
            return self.majority_vote_consensus(votes)
        elif method == ConsensusMethod.CONFIDENCE_WEIGHTED:
            return self.confidence_weighted_consensus(votes)
        elif method == ConsensusMethod.EXPERT_DOMAIN_ROUTING:
            return self.expert_domain_routing_consensus(votes, problem_domain)
        else:
            # Default to confidence weighted
            return self.confidence_weighted_consensus(votes)

    def _empty_consensus(self, method: ConsensusMethod) -> ConsensusResult:
        """Return empty consensus result"""
        return ConsensusResult(
            final_diagnosis="no_consensus",
            confidence=0.0,
            agreement_score=0.0,
            contributing_agents=[],
            dissenting_opinions=[],
            action_plan=[],
            method_used=method,
            evidence_strength=0.0
        )

    def generate_consensus_report(self, result: ConsensusResult) -> Dict[str, Any]:
        """Generate detailed consensus report for logging/analysis"""
        return {
            "consensus_summary": {
                "diagnosis": result.final_diagnosis,
                "confidence": result.confidence,
                "agreement_score": result.agreement_score,
                "method": result.method_used,
                "evidence_strength": result.evidence_strength
            },
            "agent_participation": {
                "contributing_agents": result.contributing_agents,
                "dissenting_count": len(result.dissenting_opinions),
                "total_agents": len(result.contributing_agents) + len(result.dissenting_opinions)
            },
            "action_plan": result.action_plan,
            "dissenting_opinions": [
                {
                    "agent": vote.agent_name,
                    "diagnosis": vote.diagnosis,
                    "confidence": vote.confidence
                }
                for vote in result.dissenting_opinions
            ]
        }

# Example usage and testing
def test_consensus_builder():
    """Test the consensus builder with mock agent outputs"""
    builder = AdvancedConsensusBuilder()

    # Mock agent outputs
    mock_outputs = {
        "parser": {
            "issues": [{"issue_type": "template_parse_error", "confidence": 0.8, "description": "Template syntax issue"}]
        },
        "template": {
            "suggestions": [{"fix": "Add struct to allowed followers", "confidence": 0.9}],
            "issues": [{"issue_type": "template_parse_error", "confidence": 0.9}]
        },
        "validation": {
            "issues": [{"issue_type": "template_parse_error", "confidence": 0.7}]
        }
    }

    sequence = ["parser", "template", "validation"]

    # Test different consensus methods
    methods = [
        ConsensusMethod.MAJORITY_VOTE,
        ConsensusMethod.CONFIDENCE_WEIGHTED,
        ConsensusMethod.EXPERT_DOMAIN_ROUTING
    ]

    for method in methods:
        result = builder.build_consensus(mock_outputs, sequence, method, "template")
        report = builder.generate_consensus_report(result)
        print(f"\n{method}:")
        print(f"  Diagnosis: {result.final_diagnosis}")
        print(f"  Confidence: {result.confidence:.2f}")
        print(f"  Agreement: {result.agreement_score:.2f}")

if __name__ == "__main__":
    test_consensus_builder()