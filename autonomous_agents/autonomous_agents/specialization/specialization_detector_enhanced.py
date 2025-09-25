"""Enhanced classification method integrating with C++ PatternGuardRegistry.

Copyright (C) 2025 CppFort Trustless Compiler Project

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU Affero General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU Affero General Public License for more details.

You should have received a copy of the GNU Affero General Public License
along with this program.  If not, see <https://www.gnu.org/licenses/>.
"""

from typing import Dict, List, Any
from .specialization_detector import Specialization


def _classify_file_with_mature_patterns(self, filename: str, pattern_data: Dict[str, Any],
                                       mature_pattern_catalog: Dict[str, List[str]]) -> List[Specialization]:
    """Enhanced classification using existing C++ PatternGuardRegistry patterns."""

    # Extract basic pattern data
    keywords = set(pattern_data.get('keywords', []))
    functions = pattern_data.get('functions', [])
    complexity = pattern_data.get('complexity', 0.0)
    imports = set(pattern_data.get('imports', []))
    cluster_info = pattern_data.get('cluster', {})

    # Extract regional isolation data from enhanced pattern analysis
    regional_data = pattern_data.get('regional_isolation', {})
    protected_patterns = regional_data.get('protected_patterns', [])

    file_specs = []

    # Enhanced specialization detection using mature patterns
    for spec_type, rules in self.SPECIALIZATION_RULES.items():
        evidence = self._gather_evidence(spec_type, rules, keywords, functions, complexity, cluster_info)

        # Enhance evidence with mature pattern detection
        mature_pattern_evidence = self._gather_mature_pattern_evidence(
            spec_type, mature_pattern_catalog, keywords, imports, protected_patterns
        )

        # Combine traditional and mature pattern evidence
        combined_evidence = {**evidence, **mature_pattern_evidence}

        confidence = self._calculate_enhanced_confidence(
            combined_evidence, rules, complexity, mature_pattern_evidence
        )

        if confidence >= self.threshold:
            file_specs.append(Specialization(
                type=spec_type,
                confidence=confidence,
                evidence=combined_evidence,
                files=[filename],
                description=rules['description']
            ))

    return file_specs


def _gather_mature_pattern_evidence(self, spec_type: str, mature_pattern_catalog: Dict[str, List[str]],
                                   keywords: set, imports: set, protected_patterns: List[str]) -> Dict[str, Any]:
    """Gather evidence from existing C++ PatternGuardRegistry patterns."""

    evidence = {
        'mature_patterns_detected': [],
        'pattern_keyword_matches': {},
        'protected_pattern_boost': 0.0,
        'mature_pattern_complexity_score': 0.0
    }

    # Check each mature pattern type
    for pattern_name, pattern_keywords in mature_pattern_catalog.items():
        matches = 0

        # Count keyword matches in file content
        for pattern_keyword in pattern_keywords:
            keyword_variations = [pattern_keyword, pattern_keyword.lower(), pattern_keyword.upper()]

            for variation in keyword_variations:
                if any(variation in str(k) for k in keywords.union(imports)):
                    matches += 1
                    break

        if matches > 0:
            evidence['mature_patterns_detected'].append(pattern_name)
            evidence['pattern_keyword_matches'][pattern_name] = matches

    # Boost for protected patterns detected by C++ regional analysis
    if protected_patterns:
        evidence['protected_pattern_boost'] = len(protected_patterns) * 0.1
        evidence['mature_patterns_detected'].extend(protected_patterns)

    # Calculate mature pattern complexity score
    total_matches = sum(evidence['pattern_keyword_matches'].values())
    pattern_diversity = len(evidence['mature_patterns_detected'])

    evidence['mature_pattern_complexity_score'] = min(1.0, (total_matches * 0.1) + (pattern_diversity * 0.2))

    # Map mature patterns to specialization types
    mature_to_specialization = {
        'RAII': ['ResourceAgent', 'ErrorHandler'],
        'SFINAE': ['AdaptationAgent'],
        'TEMPLATE_META': ['AdaptationAgent'],
        'MLIR_PASSES': ['CoordinationAgent'],
        'TYPE_TRAITS': ['AdaptationAgent'],
        'POLICY_BASED': ['CoordinationAgent'],
        'TAG_DISPATCH': ['CommunicationAgent'],
        'EXPRESSION_TEMPLATES': ['ResourceAgent']
    }

    # Add specialization-specific evidence
    for pattern in evidence['mature_patterns_detected']:
        if pattern in mature_to_specialization:
            if spec_type in mature_to_specialization[pattern]:
                evidence[f'{spec_type.lower()}_mature_pattern_affinity'] = True

    return evidence


def _calculate_enhanced_confidence(self, evidence: Dict[str, Any], rules: Dict[str, Any],
                                  complexity: float, mature_pattern_evidence: Dict[str, Any]) -> float:
    """Calculate confidence score enhanced with mature pattern evidence."""

    # Base confidence calculation (existing logic)
    keyword_ratio = evidence.get('keyword_ratio', 0.0)
    cluster_factor = evidence.get('cluster_factor', 0.0)
    complexity_factor = min(1.0, complexity / rules.get('min_complexity', 0.5))

    base_confidence = (keyword_ratio * 0.4 + cluster_factor * 0.3 + complexity_factor * 0.3)

    # Mature pattern enhancements
    mature_pattern_boost = 0.0

    # Boost for detected mature patterns
    mature_complexity = mature_pattern_evidence.get('mature_pattern_complexity_score', 0.0)
    mature_pattern_boost += mature_complexity * 0.2

    # Boost for protected patterns
    protected_boost = mature_pattern_evidence.get('protected_pattern_boost', 0.0)
    mature_pattern_boost += protected_boost

    # Boost for specialization-specific mature pattern affinity
    affinity_key = f'{evidence.get("specialization_type", "").lower()}_mature_pattern_affinity'
    if mature_pattern_evidence.get(affinity_key, False):
        mature_pattern_boost += 0.15

    # Combined confidence with mature pattern integration
    enhanced_confidence = base_confidence + mature_pattern_boost

    # Cap at 1.0
    return min(1.0, enhanced_confidence)


# Method to add to SpecializationDetector class
def get_mature_pattern_integration_summary(self) -> Dict[str, Any]:
    """Get summary of mature pattern integration from C++ PatternGuardRegistry."""

    mature_catalog = self.regional_bridge.get_mature_pattern_catalog()
    bridge_status = self.regional_bridge.get_bridge_status()

    # Analyze current detections for mature pattern usage
    mature_pattern_usage = {}
    total_detections = 0

    for filename, specializations in self.detections.items():
        for spec in specializations:
            total_detections += 1

            mature_patterns = spec.evidence.get('mature_patterns_detected', [])
            for pattern in mature_patterns:
                mature_pattern_usage[pattern] = mature_pattern_usage.get(pattern, 0) + 1

    return {
        'cpp_bridge_status': bridge_status,
        'mature_patterns_available': len(mature_catalog),
        'mature_pattern_catalog': mature_catalog,
        'current_usage_stats': {
            'total_detections': total_detections,
            'detections_using_mature_patterns': len([s for specs in self.detections.values()
                                                   for s in specs
                                                   if s.evidence.get('mature_patterns_detected')]),
            'mature_pattern_frequency': mature_pattern_usage,
            'most_used_mature_pattern': max(mature_pattern_usage.items(), key=lambda x: x[1]) if mature_pattern_usage else None
        },
        'integration_effectiveness': {
            'mature_pattern_coverage': len(mature_pattern_usage) / max(1, len(mature_catalog)),
            'average_patterns_per_detection': sum(mature_pattern_usage.values()) / max(1, total_detections)
        }
    }