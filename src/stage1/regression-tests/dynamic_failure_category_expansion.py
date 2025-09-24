#!/usr/bin/env python3
"""
Dynamic Failure Category Expansion System - Enables LCEL regression trap to expand failure categories dynamically.
Learns new failure patterns and creates adaptive categorization without predefined limits.
"""

import asyncio
import json
import time
import uuid
import re
import statistics
import math
from pathlib import Path
from typing import Dict, Any, List, Optional, Union, Callable, Set, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from collections import defaultdict, Counter, deque
from enum import Enum
import threading
import hashlib
from sklearn.cluster import DBSCAN
from sklearn.feature_extraction.text import TfidfVectorizer
import numpy as np

# Import existing systems
try:
    from autonomous_error_pattern_discovery import get_autonomous_error_discovery, ErrorAnalysisContext
    from self_generating_mutation_engine import get_self_generating_mutation_engine, MutationType
    from adaptive_expertise_weighting import get_adaptive_expertise_engine, TaskType
    from shared_state_manager import get_shared_state_manager
    from agent_communication_protocol import get_communication_protocol, AgentMessage, MessageType
    INTEGRATION_AVAILABLE = True
except ImportError:
    INTEGRATION_AVAILABLE = False

class FailureCategoryType(str, Enum):
    """Dynamic failure category types"""
    ESTABLISHED = "established"       # Well-validated categories
    EMERGING = "emerging"            # New categories being validated
    EXPERIMENTAL = "experimental"   # Low-confidence experimental categories
    DEPRECATED = "deprecated"       # Categories being phased out

@dataclass
class DynamicFailureCategory:
    """A dynamically discovered and evolving failure category"""
    category_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    category_name: str = ""
    category_type: FailureCategoryType = FailureCategoryType.EXPERIMENTAL

    # Category definition
    error_patterns: List[str] = field(default_factory=list)  # Regex patterns for errors
    code_indicators: List[str] = field(default_factory=list)  # Code patterns that trigger this category
    contextual_markers: Dict[str, Any] = field(default_factory=dict)  # Contextual clues

    # Category statistics
    occurrence_count: int = 0
    successful_remediations: int = 0
    false_positive_count: int = 0
    confidence_score: float = 0.0

    # Learning data
    example_failures: List[Dict[str, Any]] = field(default_factory=list)
    successful_fixes: List[str] = field(default_factory=list)
    suggested_agents: List[str] = field(default_factory=list)

    # Evolution tracking
    created_at: float = field(default_factory=time.time)
    last_updated: float = field(default_factory=time.time)
    evolution_history: List[Dict[str, Any]] = field(default_factory=list)

    # Associated remediation strategies
    remediation_strategies: List[Dict[str, Any]] = field(default_factory=list)

@dataclass
class FailureCategorization:
    """Result of categorizing a failure"""
    primary_category: str = "unknown"
    category_confidence: float = 0.0
    secondary_categories: List[Tuple[str, float]] = field(default_factory=list)  # (category, confidence)

    suggested_agents: List[str] = field(default_factory=list)
    remediation_steps: List[str] = field(default_factory=list)

    # Analysis metadata
    categorization_method: str = "pattern_matching"
    patterns_matched: List[str] = field(default_factory=list)
    novel_indicators: List[str] = field(default_factory=list)

class CategoryEvolutionEngine:
    """Evolves and refines failure categories over time"""

    def __init__(self):
        self.category_performance = defaultdict(list)
        self.evolution_history = []

    async def evolve_category(self, category: DynamicFailureCategory, recent_failures: List[Dict[str, Any]]) -> DynamicFailureCategory:
        """Evolve a category based on recent failures and feedback"""

        # Extract patterns from recent examples
        new_patterns = self._extract_improved_patterns(category, recent_failures)

        # Update patterns if improvements found
        if new_patterns:
            category.error_patterns.extend(new_patterns)
            category.last_updated = time.time()

            # Record evolution
            evolution_record = {
                "timestamp": time.time(),
                "change_type": "pattern_expansion",
                "new_patterns": new_patterns,
                "trigger_count": len(recent_failures)
            }
            category.evolution_history.append(evolution_record)

        # Update category type based on maturity
        await self._update_category_type(category)

        # Refine remediation strategies
        await self._refine_remediation_strategies(category, recent_failures)

        return category

    def _extract_improved_patterns(self, category: DynamicFailureCategory, failures: List[Dict[str, Any]]) -> List[str]:
        """Extract improved patterns from failure examples"""

        new_patterns = []

        # Collect error messages from failures
        error_messages = []
        for failure in failures:
            if "error_message" in failure:
                error_messages.append(failure["error_message"])

        if not error_messages:
            return new_patterns

        # Use TF-IDF to find common terms
        try:
            vectorizer = TfidfVectorizer(max_features=50, stop_words='english')
            tfidf_matrix = vectorizer.fit_transform(error_messages)
            feature_names = vectorizer.get_feature_names_out()

            # Get high-scoring terms
            scores = tfidf_matrix.sum(axis=0).A1
            top_terms = [(feature_names[i], scores[i]) for i in scores.argsort()[-10:]]

            # Create patterns from top terms
            for term, score in top_terms:
                if score > 0.1 and term not in str(category.error_patterns):  # Avoid duplicates
                    pattern = f".*{re.escape(term)}.*"
                    new_patterns.append(pattern)

        except Exception as e:
            print(f"Pattern extraction error: {e}")

        return new_patterns[:5]  # Limit to 5 new patterns

    async def _update_category_type(self, category: DynamicFailureCategory):
        """Update category type based on performance and maturity"""

        success_rate = (category.successful_remediations / max(1, category.occurrence_count))
        false_positive_rate = (category.false_positive_count / max(1, category.occurrence_count))

        age_days = (time.time() - category.created_at) / (24 * 3600)

        # Promotion criteria
        if (success_rate > 0.7 and
            false_positive_rate < 0.2 and
            category.occurrence_count >= 5 and
            age_days >= 1):
            if category.category_type == FailureCategoryType.EXPERIMENTAL:
                category.category_type = FailureCategoryType.EMERGING
            elif category.category_type == FailureCategoryType.EMERGING and age_days >= 7:
                category.category_type = FailureCategoryType.ESTABLISHED

        # Demotion criteria
        elif (success_rate < 0.3 or
              false_positive_rate > 0.5) and age_days >= 3:
            if category.category_type in [FailureCategoryType.ESTABLISHED, FailureCategoryType.EMERGING]:
                category.category_type = FailureCategoryType.EXPERIMENTAL
            elif category.category_type == FailureCategoryType.EXPERIMENTAL and age_days >= 14:
                category.category_type = FailureCategoryType.DEPRECATED

    async def _refine_remediation_strategies(self, category: DynamicFailureCategory, recent_failures: List[Dict[str, Any]]):
        """Refine remediation strategies based on successful fixes"""

        successful_fixes = []
        for failure in recent_failures:
            if failure.get("remediation_successful") and failure.get("fix_applied"):
                successful_fixes.append(failure["fix_applied"])

        if not successful_fixes:
            return

        # Extract common remediation patterns
        fix_patterns = Counter(successful_fixes)

        # Update remediation strategies
        for fix, count in fix_patterns.most_common(5):
            strategy = {
                "description": fix,
                "success_count": count,
                "confidence": count / len(successful_fixes),
                "updated_at": time.time()
            }

            # Add or update strategy
            existing_strategy = None
            for existing in category.remediation_strategies:
                if existing["description"] == fix:
                    existing_strategy = existing
                    break

            if existing_strategy:
                existing_strategy["success_count"] += count
                existing_strategy["confidence"] = existing_strategy["success_count"] / (existing_strategy["success_count"] + 1)
                existing_strategy["updated_at"] = time.time()
            else:
                category.remediation_strategies.append(strategy)

        # Sort by confidence
        category.remediation_strategies.sort(key=lambda s: s["confidence"], reverse=True)

class CategoryDiscoveryEngine:
    """Discovers new failure categories from unclassified failures"""

    def __init__(self):
        self.clustering_threshold = 0.7
        self.min_cluster_size = 3

    async def discover_new_categories(self, unclassified_failures: List[Dict[str, Any]]) -> List[DynamicFailureCategory]:
        """Discover new categories from unclassified failures using clustering"""

        if len(unclassified_failures) < self.min_cluster_size:
            return []

        # Extract features for clustering
        feature_vectors, failure_data = self._extract_features_for_clustering(unclassified_failures)

        if not feature_vectors:
            return []

        # Perform clustering
        clusters = self._perform_failure_clustering(feature_vectors)

        # Convert clusters to categories
        new_categories = []
        for cluster_id, cluster_indices in clusters.items():
            if len(cluster_indices) >= self.min_cluster_size:
                cluster_failures = [failure_data[i] for i in cluster_indices]
                category = self._create_category_from_cluster(cluster_failures, cluster_id)
                if category:
                    new_categories.append(category)

        return new_categories

    def _extract_features_for_clustering(self, failures: List[Dict[str, Any]]) -> Tuple[List[List[float]], List[Dict[str, Any]]]:
        """Extract numerical features from failures for clustering"""

        feature_vectors = []
        failure_data = []

        for failure in failures:
            try:
                # Create feature vector
                features = []

                error_msg = failure.get("error_message", "").lower()
                code_content = failure.get("code_content", "").lower()

                # Error message features
                features.append(1.0 if "template" in error_msg else 0.0)
                features.append(1.0 if "namespace" in error_msg else 0.0)
                features.append(1.0 if "parse" in error_msg else 0.0)
                features.append(1.0 if "compile" in error_msg else 0.0)
                features.append(1.0 if "syntax" in error_msg else 0.0)
                features.append(1.0 if "type" in error_msg else 0.0)
                features.append(1.0 if "undefined" in error_msg else 0.0)

                # Code content features
                features.append(1.0 if "template" in code_content else 0.0)
                features.append(1.0 if "struct" in code_content else 0.0)
                features.append(1.0 if "class" in code_content else 0.0)
                features.append(1.0 if "namespace" in code_content else 0.0)
                features.append(1.0 if "union" in code_content else 0.0)

                # Numerical features
                features.append(len(error_msg) / 100.0)  # Normalized error message length
                features.append(len(code_content) / 1000.0)  # Normalized code length
                features.append(failure.get("exit_code", 0) / 10.0)  # Normalized exit code

                feature_vectors.append(features)
                failure_data.append(failure)

            except Exception as e:
                print(f"Feature extraction error: {e}")
                continue

        return feature_vectors, failure_data

    def _perform_failure_clustering(self, feature_vectors: List[List[float]]) -> Dict[int, List[int]]:
        """Perform clustering on failure feature vectors"""

        if not feature_vectors:
            return {}

        try:
            # Convert to numpy array
            X = np.array(feature_vectors)

            # Perform DBSCAN clustering
            clustering = DBSCAN(eps=0.5, min_samples=self.min_cluster_size)
            cluster_labels = clustering.fit_predict(X)

            # Group indices by cluster
            clusters = defaultdict(list)
            for idx, label in enumerate(cluster_labels):
                if label != -1:  # Ignore noise points
                    clusters[label].append(idx)

            return dict(clusters)

        except Exception as e:
            print(f"Clustering error: {e}")
            return {}

    def _create_category_from_cluster(self, cluster_failures: List[Dict[str, Any]], cluster_id: int) -> Optional[DynamicFailureCategory]:
        """Create a new failure category from a cluster of similar failures"""

        if not cluster_failures:
            return None

        # Extract common patterns
        error_messages = [f.get("error_message", "") for f in cluster_failures]
        code_contents = [f.get("code_content", "") for f in cluster_failures]

        # Generate category name
        category_name = self._generate_category_name(error_messages, cluster_id)

        # Extract error patterns
        error_patterns = self._extract_error_patterns_from_messages(error_messages)

        # Extract code indicators
        code_indicators = self._extract_code_indicators(code_contents)

        # Create category
        category = DynamicFailureCategory(
            category_name=category_name,
            category_type=FailureCategoryType.EXPERIMENTAL,
            error_patterns=error_patterns,
            code_indicators=code_indicators,
            occurrence_count=len(cluster_failures),
            example_failures=cluster_failures[:5],  # Keep top 5 examples
            confidence_score=0.1  # Start with low confidence
        )

        return category

    def _generate_category_name(self, error_messages: List[str], cluster_id: int) -> str:
        """Generate a descriptive name for a new category"""

        # Find most common words in error messages
        all_words = []
        for msg in error_messages:
            words = re.findall(r'\b\w+\b', msg.lower())
            all_words.extend(words)

        # Filter out common non-descriptive words
        stop_words = {"error", "the", "a", "an", "is", "are", "was", "were", "in", "on", "at", "to", "for", "of", "with"}
        meaningful_words = [w for w in all_words if w not in stop_words and len(w) > 2]

        if meaningful_words:
            word_counts = Counter(meaningful_words)
            top_words = [word for word, count in word_counts.most_common(3)]
            category_name = "_".join(top_words)
        else:
            category_name = f"unknown_category_{cluster_id}"

        return category_name

    def _extract_error_patterns_from_messages(self, error_messages: List[str]) -> List[str]:
        """Extract regex patterns from error messages"""

        patterns = []

        # Find common substrings
        if len(error_messages) > 1:
            # Find longest common substrings
            common_parts = self._find_common_substrings(error_messages)

            for common_part in common_parts[:3]:  # Top 3 common parts
                if len(common_part) > 10:  # Only meaningful patterns
                    pattern = re.escape(common_part).replace(r'\ ', r'\s+')
                    patterns.append(f".*{pattern}.*")

        return patterns

    def _find_common_substrings(self, strings: List[str], min_length: int = 5) -> List[str]:
        """Find common substrings across multiple strings"""

        if not strings:
            return []

        common_parts = []
        first_string = strings[0]

        # Check all substrings of first string
        for i in range(len(first_string)):
            for j in range(i + min_length, len(first_string) + 1):
                substring = first_string[i:j]

                # Check if this substring appears in all other strings
                if all(substring in s for s in strings[1:]):
                    common_parts.append(substring)

        # Return unique substrings sorted by length
        return sorted(set(common_parts), key=len, reverse=True)

    def _extract_code_indicators(self, code_contents: List[str]) -> List[str]:
        """Extract code patterns that indicate this failure type"""

        indicators = []

        # Common code keywords
        keywords = ["template", "struct", "class", "namespace", "union", "typedef", "using"]

        for keyword in keywords:
            if sum(1 for code in code_contents if keyword in code.lower()) >= len(code_contents) * 0.6:
                indicators.append(keyword)

        return indicators

class DynamicFailureCategoryExpansion:
    """
    Main system for dynamic failure category expansion in LCEL regression trap.
    Learns new failure categories and evolves existing ones autonomously.
    """

    def __init__(self):
        self.categories: Dict[str, DynamicFailureCategory] = {}
        self.category_lock = threading.RLock()

        # Component engines
        self.discovery_engine = CategoryDiscoveryEngine()
        self.evolution_engine = CategoryEvolutionEngine()

        # Learning data
        self.unclassified_failures = deque(maxlen=200)
        self.categorization_history = deque(maxlen=1000)

        # Integration with existing systems
        if INTEGRATION_AVAILABLE:
            self.state_manager = get_shared_state_manager()
            self.error_discovery = get_autonomous_error_discovery()
            self.mutation_engine = get_self_generating_mutation_engine()
        else:
            self.state_manager = None
            self.error_discovery = None
            self.mutation_engine = None

        # Background processing
        self.expansion_active = True
        asyncio.create_task(self._background_category_expansion())

        # Load existing categories
        self._load_existing_categories()

    def _load_existing_categories(self):
        """Load existing failure categories from storage"""
        try:
            if self.state_manager:
                categories_data = self.state_manager.get_state("failure_categories.dynamic", default={})

                for category_id, category_data in categories_data.items():
                    category = DynamicFailureCategory(
                        category_id=category_id,
                        category_name=category_data.get("category_name", ""),
                        category_type=FailureCategoryType(category_data.get("category_type", "experimental")),
                        error_patterns=category_data.get("error_patterns", []),
                        code_indicators=category_data.get("code_indicators", []),
                        contextual_markers=category_data.get("contextual_markers", {}),
                        occurrence_count=category_data.get("occurrence_count", 0),
                        successful_remediations=category_data.get("successful_remediations", 0),
                        confidence_score=category_data.get("confidence_score", 0.0),
                        remediation_strategies=category_data.get("remediation_strategies", []),
                        created_at=category_data.get("created_at", time.time())
                    )
                    self.categories[category_id] = category

        except Exception as e:
            print(f"Category loading error: {e}")

    def _save_categories(self):
        """Save categories to persistent storage"""
        try:
            if self.state_manager:
                categories_data = {}

                for category_id, category in self.categories.items():
                    categories_data[category_id] = {
                        "category_name": category.category_name,
                        "category_type": category.category_type,
                        "error_patterns": category.error_patterns,
                        "code_indicators": category.code_indicators,
                        "contextual_markers": category.contextual_markers,
                        "occurrence_count": category.occurrence_count,
                        "successful_remediations": category.successful_remediations,
                        "confidence_score": category.confidence_score,
                        "remediation_strategies": category.remediation_strategies,
                        "created_at": category.created_at,
                        "last_updated": category.last_updated
                    }

                self.state_manager.set_state(
                    "failure_categories.dynamic",
                    categories_data,
                    "dynamic_failure_expansion",
                    {"save_timestamp": time.time(), "category_count": len(categories_data)}
                )

        except Exception as e:
            print(f"Category saving error: {e}")

    async def categorize_failure(self, failure_data: Dict[str, Any]) -> FailureCategorization:
        """Categorize a failure using dynamic categories"""

        categorization = FailureCategorization()

        with self.category_lock:
            best_match = None
            best_confidence = 0.0
            matching_categories = []

            # Test against all categories
            for category_id, category in self.categories.items():
                if category.category_type == FailureCategoryType.DEPRECATED:
                    continue

                confidence = await self._calculate_category_match(failure_data, category)

                if confidence > 0.3:  # Minimum threshold
                    matching_categories.append((category_id, confidence))

                if confidence > best_confidence:
                    best_confidence = confidence
                    best_match = category

            # Set primary category
            if best_match and best_confidence > 0.5:
                categorization.primary_category = best_match.category_name
                categorization.category_confidence = best_confidence
                categorization.suggested_agents = best_match.suggested_agents
                categorization.remediation_steps = [
                    strategy["description"] for strategy in best_match.remediation_strategies[:3]
                ]

                # Update category statistics
                best_match.occurrence_count += 1
                best_match.last_updated = time.time()

            else:
                # No good match - add to unclassified for later analysis
                self.unclassified_failures.append(failure_data)
                categorization.primary_category = "unclassified"
                categorization.novel_indicators = self._extract_novel_indicators(failure_data)

            # Set secondary categories
            categorization.secondary_categories = [
                (self.categories[cat_id].category_name, conf)
                for cat_id, conf in sorted(matching_categories, key=lambda x: x[1], reverse=True)[:3]
                if cat_id != (best_match.category_id if best_match else None)
            ]

        # Record categorization
        self.categorization_history.append({
            "failure_data": failure_data,
            "categorization": categorization,
            "timestamp": time.time()
        })

        return categorization

    async def _calculate_category_match(self, failure_data: Dict[str, Any], category: DynamicFailureCategory) -> float:
        """Calculate how well a failure matches a category"""

        match_scores = []

        error_msg = failure_data.get("error_message", "").lower()
        code_content = failure_data.get("code_content", "").lower()

        # Check error patterns
        error_pattern_matches = 0
        for pattern in category.error_patterns:
            try:
                if re.search(pattern, error_msg, re.IGNORECASE):
                    error_pattern_matches += 1
            except re.error:
                continue

        if category.error_patterns:
            error_score = error_pattern_matches / len(category.error_patterns)
            match_scores.append(error_score)

        # Check code indicators
        code_indicator_matches = 0
        for indicator in category.code_indicators:
            if indicator.lower() in code_content:
                code_indicator_matches += 1

        if category.code_indicators:
            code_score = code_indicator_matches / len(category.code_indicators)
            match_scores.append(code_score)

        # Check contextual markers
        if category.contextual_markers:
            context_matches = 0
            total_markers = len(category.contextual_markers)

            for marker_key, marker_value in category.contextual_markers.items():
                if marker_key in failure_data and failure_data[marker_key] == marker_value:
                    context_matches += 1

            context_score = context_matches / total_markers
            match_scores.append(context_score)

        # Calculate overall confidence
        if match_scores:
            base_confidence = statistics.mean(match_scores)

            # Adjust by category maturity and success rate
            maturity_bonus = {
                FailureCategoryType.ESTABLISHED: 0.2,
                FailureCategoryType.EMERGING: 0.1,
                FailureCategoryType.EXPERIMENTAL: 0.0
            }.get(category.category_type, 0.0)

            success_rate = category.successful_remediations / max(1, category.occurrence_count)
            success_bonus = success_rate * 0.1

            final_confidence = min(0.95, base_confidence + maturity_bonus + success_bonus)
        else:
            final_confidence = 0.0

        return final_confidence

    def _extract_novel_indicators(self, failure_data: Dict[str, Any]) -> List[str]:
        """Extract indicators that might suggest a new category"""

        novel_indicators = []

        error_msg = failure_data.get("error_message", "").lower()
        code_content = failure_data.get("code_content", "").lower()

        # Look for uncommon error terms
        error_words = set(re.findall(r'\b\w+\b', error_msg))
        common_error_words = {"error", "warning", "parse", "compile", "syntax", "undefined", "not", "found"}

        for word in error_words:
            if (len(word) > 3 and
                word not in common_error_words and
                not self._is_word_in_existing_categories(word)):
                novel_indicators.append(f"error_term:{word}")

        # Look for uncommon code patterns
        code_words = set(re.findall(r'\b\w+\b', code_content))
        common_code_words = {"int", "float", "char", "void", "return", "if", "else", "for", "while"}

        for word in code_words:
            if (len(word) > 4 and
                word not in common_code_words and
                not self._is_word_in_existing_categories(word)):
                novel_indicators.append(f"code_pattern:{word}")

        return novel_indicators[:5]  # Limit to 5 novel indicators

    def _is_word_in_existing_categories(self, word: str) -> bool:
        """Check if a word already appears in existing categories"""
        for category in self.categories.values():
            if (word in category.category_name.lower() or
                any(word in pattern for pattern in category.error_patterns) or
                word in category.code_indicators):
                return True
        return False

    async def provide_categorization_feedback(self, failure_id: str, correct_category: str, was_successful: bool):
        """Provide feedback on categorization accuracy"""

        # Find the categorization record
        relevant_categorization = None
        for record in reversed(self.categorization_history):
            if record["failure_data"].get("failure_id") == failure_id:
                relevant_categorization = record
                break

        if not relevant_categorization:
            return

        categorization = relevant_categorization["categorization"]
        predicted_category = categorization.primary_category

        # Update category statistics
        with self.category_lock:
            for category in self.categories.values():
                if category.category_name == predicted_category:
                    if was_successful:
                        category.successful_remediations += 1
                    if predicted_category != correct_category:
                        category.false_positive_count += 1

                    # Recalculate confidence
                    success_rate = category.successful_remediations / max(1, category.occurrence_count)
                    false_positive_rate = category.false_positive_count / max(1, category.occurrence_count)
                    category.confidence_score = max(0.1, success_rate - false_positive_rate * 0.5)

                    break

        self._save_categories()

    async def _background_category_expansion(self):
        """Background task for category discovery and evolution"""

        while self.expansion_active:
            try:
                # Discover new categories from unclassified failures
                if len(self.unclassified_failures) >= 10:  # Enough data for clustering
                    unclassified_list = list(self.unclassified_failures)

                    new_categories = await self.discovery_engine.discover_new_categories(unclassified_list)

                    if new_categories:
                        with self.category_lock:
                            for category in new_categories:
                                self.categories[category.category_id] = category
                                print(f"🆕 Discovered new failure category: {category.category_name}")

                        # Clear processed unclassified failures
                        self.unclassified_failures.clear()

                        self._save_categories()

                # Evolve existing categories
                with self.category_lock:
                    categories_to_evolve = [
                        cat for cat in self.categories.values()
                        if cat.occurrence_count > 5 and
                        (time.time() - cat.last_updated) > 24 * 3600  # Not updated in 24 hours
                    ]

                for category in categories_to_evolve:
                    # Get recent failures for this category
                    recent_failures = [
                        record["failure_data"] for record in self.categorization_history
                        if (record["categorization"].primary_category == category.category_name and
                            (time.time() - record["timestamp"]) < 7 * 24 * 3600)  # Last 7 days
                    ]

                    if recent_failures:
                        evolved_category = await self.evolution_engine.evolve_category(category, recent_failures)
                        with self.category_lock:
                            self.categories[evolved_category.category_id] = evolved_category

                        print(f"🔄 Evolved category: {evolved_category.category_name}")

                # Clean up deprecated categories
                with self.category_lock:
                    deprecated_categories = [
                        cat_id for cat_id, cat in self.categories.items()
                        if cat.category_type == FailureCategoryType.DEPRECATED and
                        (time.time() - cat.last_updated) > 30 * 24 * 3600  # Deprecated for 30 days
                    ]

                    for cat_id in deprecated_categories:
                        del self.categories[cat_id]
                        print(f"🗑️  Removed deprecated category: {cat_id}")

                if deprecated_categories:
                    self._save_categories()

                await asyncio.sleep(3600)  # Run every hour

            except Exception as e:
                print(f"Background expansion error: {e}")
                await asyncio.sleep(3600)

    def get_expansion_summary(self) -> Dict[str, Any]:
        """Get summary of category expansion activity"""

        category_types = Counter([cat.category_type for cat in self.categories.values()])

        avg_confidence = statistics.mean([cat.confidence_score for cat in self.categories.values()]) if self.categories else 0.0

        return {
            "total_categories": len(self.categories),
            "unclassified_failures": len(self.unclassified_failures),
            "categorization_history": len(self.categorization_history),
            "category_type_distribution": dict(category_types),
            "average_confidence": avg_confidence,
            "expansion_active": self.expansion_active,
            "high_confidence_categories": len([cat for cat in self.categories.values() if cat.confidence_score > 0.7])
        }

# Global instance
_dynamic_failure_expansion = None

def get_dynamic_failure_expansion() -> DynamicFailureCategoryExpansion:
    """Get singleton dynamic failure category expansion system"""
    global _dynamic_failure_expansion
    if _dynamic_failure_expansion is None:
        _dynamic_failure_expansion = DynamicFailureCategoryExpansion()
    return _dynamic_failure_expansion

# Convenience functions for integration with LCEL regression trap
async def categorize_regression_failure(failure_data: Dict[str, Any]) -> FailureCategorization:
    """Categorize a regression failure dynamically"""
    expansion_system = get_dynamic_failure_expansion()
    return await expansion_system.categorize_failure(failure_data)

async def provide_categorization_feedback(failure_id: str, correct_category: str, was_successful: bool):
    """Provide feedback on categorization"""
    expansion_system = get_dynamic_failure_expansion()
    await expansion_system.provide_categorization_feedback(failure_id, correct_category, was_successful)

def get_available_categories() -> List[str]:
    """Get list of currently available failure categories"""
    expansion_system = get_dynamic_failure_expansion()
    return [cat.category_name for cat in expansion_system.categories.values() if cat.category_type != FailureCategoryType.DEPRECATED]

if __name__ == "__main__":
    # Test the dynamic failure category expansion system
    async def test_category_expansion():
        expansion_system = DynamicFailureCategoryExpansion()

        # Simulate some test failures
        test_failures = [
            {
                "failure_id": "test1",
                "error_message": "Template parsing error: struct not allowed after template",
                "code_content": "template <typename T> struct MyStruct { T value; };",
                "exit_code": 1
            },
            {
                "failure_id": "test2",
                "error_message": "Template error: union declaration not supported",
                "code_content": "template <class U> union MyUnion { int a; float b; };",
                "exit_code": 1
            },
            {
                "failure_id": "test3",
                "error_message": "Namespace resolution error: identifier not found",
                "code_content": "namespace ns { int x = 10; } int main() { return ns::x; }",
                "exit_code": 1
            }
        ]

        # Categorize failures
        for failure in test_failures:
            categorization = await expansion_system.categorize_failure(failure)
            print(f"Failure {failure['failure_id']}: {categorization.primary_category} (confidence: {categorization.category_confidence:.2f})")

        # Get expansion summary
        summary = expansion_system.get_expansion_summary()
        print(f"Expansion summary: {summary}")

    asyncio.run(test_category_expansion())