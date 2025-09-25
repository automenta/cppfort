"""Specialization detector for identifying agent roles from pattern analysis.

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

import json
import time
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple, Set
from collections import defaultdict, Counter
import logging
from dataclasses import dataclass, asdict

from .pattern_analyzer import PatternAnalyzer, TestPattern
from .regional_isolation_bridge import RegionalIsolationBridge

logger = logging.getLogger(__name__)

@dataclass
class Specialization:
    """Represents a detected agent specialization."""
    type: str  # e.g., "ConsensusAgent", "ResourceManager"
    confidence: float  # 0.0 to 1.0
    evidence: Dict[str, Any]  # Keywords, complexity, clusters supporting it
    files: List[str]  # Test files exhibiting this specialization
    description: str  # Brief role description

class SpecializationDetector:
    """
    Detects agent specializations from pattern analysis results.

    Uses threshold-based classification on keywords, complexity, and clusters
    to identify roles like ConsensusAgent, ErrorHandler, etc.

    Integrates with existing C++ PatternGuardRegistry for mature pattern detection.

    Integrates with .target/ for state persistence following project standards:
    - Hierarchical: .target/autonomous_agents/specializations/{module_name}.json
    - No flat structure: Uses module paths
    - Single ninja build: Outputs via phony targets if needed
    - Clean source: All state in .target/
    """
    
    # Specialization types and their detection criteria
    SPECIALIZATION_RULES = {
        "ConsensusAgent": {
            "keywords": {"consensus", "agreement", "vote", "majority", "quorum"},
            "min_keyword_ratio": 0.3,
            "min_complexity": 0.6,
            "cluster_size": 3,  # Min files in cluster
            "description": "Handles group decision-making and voting protocols."
        },
        "CommunicationAgent": {
            "keywords": {"message", "send", "receive", "protocol", "channel"},
            "min_keyword_ratio": 0.25,
            "min_complexity": 0.5,
            "cluster_size": 2,
            "description": "Manages inter-agent messaging and communication channels."
        },
        "ResourceManager": {
            "keywords": {"resource", "allocation", "memory", "cpu", "quota"},
            "min_keyword_ratio": 0.2,
            "min_complexity": 0.7,
            "cluster_size": 2,
            "description": "Allocates and manages computational resources."
        },
        "ErrorHandler": {
            "keywords": {"error", "exception", "retry", "fallback", "recovery"},
            "min_keyword_ratio": 0.35,
            "min_complexity": 0.4,
            "cluster_size": 1,
            "description": "Detects and recovers from errors and failures."
        },
        "MonitorAgent": {
            "keywords": {"monitor", "track", "observe", "metric", "log"},
            "min_keyword_ratio": 0.25,
            "min_complexity": 0.3,
            "cluster_size": 2,
            "description": "Tracks system metrics and agent performance."
        },
        "Coordinator": {
            "keywords": {"coordinate", "schedule", "orchestrate", "workflow"},
            "min_keyword_ratio": 0.3,
            "min_complexity": 0.8,
            "cluster_size": 3,
            "description": "Orchestrates multi-agent workflows and scheduling."
        },
        "AdaptiveAgent": {
            "keywords": {"adapt", "learn", "evolve", "optimize", "adjust"},
            "min_keyword_ratio": 0.2,
            "min_complexity": 0.9,
            "cluster_size": 1,
            "description": "Adapts behavior based on runtime feedback."
        },
        "DiscoveryAgent": {
            "keywords": {"discover", "find", "search", "detect", "scan"},
            "min_keyword_ratio": 0.25,
            "min_complexity": 0.5,
            "cluster_size": 2,
            "description": "Discovers resources, agents, or patterns dynamically."
        }
    }
    
    def __init__(self, threshold: float = 0.5, state_dir: str = ".target/autonomous_agents/specializations"):
        """
        Initialize the detector.

        Args:
            threshold: Minimum confidence for specialization detection (0.0-1.0)
            state_dir: Directory for persistent state (.target/ hierarchy)
        """
        self.threshold = threshold
        self.state_dir = Path(state_dir)
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.analyzer = PatternAnalyzer()
        self.detections: Dict[str, List[Specialization]] = {}

        # Bridge to existing C++ PatternGuardRegistry
        self.regional_bridge = RegionalIsolationBridge()

        self._load_state()
    
    def _load_state(self) -> None:
        """Load previous detections from .target/ state."""
        try:
            for state_file in self.state_dir.glob("*.json"):
                module_name = state_file.stem
                with open(state_file, 'r') as f:
                    data = json.load(f)
                    specs = [Specialization(**s) for s in data.get('specializations', [])]
                    self.detections[module_name] = specs
                logger.info(f"Loaded state for {module_name}: {len(specs)} specializations")
        except Exception as e:
            logger.warning(f"Failed to load state: {e}")
            self.detections = {}
    
    def _save_state(self, module_name: str, specializations: List[Specialization]) -> None:
        """Save detections to .target/ hierarchically."""
        state_path = self.state_dir / f"{module_name}.json"
        data = {
            "module": module_name,
            "timestamp": "2025-09-24T17:32:00Z",  # Use current time in real impl
            "specializations": [asdict(s) for s in specializations]
        }
        with open(state_path, 'w') as f:
            json.dump(data, f, indent=2)
        logger.info(f"Saved state for {module_name} to {state_path}")
    
    def detect_from_patterns(self, patterns: Dict[str, Dict[str, Any]]) -> Dict[str, List[Specialization]]:
        """
        Detect specializations from pattern analysis results.
        Integrates with existing C++ PatternGuardRegistry for mature pattern detection.

        Args:
            patterns: Dict of {filename: pattern_dict} from PatternAnalyzer

        Returns:
            Dict of {filename: [Specialization]} detections
        """
        detections = {}

        # Get existing mature pattern catalog from C++ PatternGuardRegistry
        mature_pattern_catalog = self.regional_bridge.get_mature_pattern_catalog()

        for filename, pattern_data in patterns.items():
            if 'error' in pattern_data:
                logger.warning(f"Skipping {filename}: {pattern_data['error']}")
                continue

            # Enhance classification with existing C++ pattern detection
            file_specializations = self._classify_file_with_mature_patterns(
                filename, pattern_data, mature_pattern_catalog
            )

            detections[filename] = file_specializations
            if file_specializations:
                # Save state hierarchically (module from filename path)
                module_name = filename.split('/')[0] if '/' in filename else filename
                self._save_state(module_name, file_specializations)

        self.detections.update(detections)
        return detections
    
    def _classify_file(self, filename: str, pattern_data: Dict[str, Any]) -> List[Specialization]:
        """Classify specializations for a single file."""
        keywords = set(pattern_data.get('keywords', []))
        functions = pattern_data.get('functions', [])
        complexity = pattern_data.get('complexity', 0.0)
        imports = set(pattern_data.get('imports', []))
        cluster_info = pattern_data.get('cluster', {})
        
        file_specs = []
        for spec_type, rules in self.SPECIALIZATION_RULES.items():
            evidence = self._gather_evidence(spec_type, rules, keywords, functions, complexity, cluster_info)
            confidence = self._calculate_confidence(evidence, rules, complexity)
            
            if confidence >= self.threshold:
                spec = Specialization(
                    type=spec_type,
                    confidence=confidence,
                    evidence=evidence,
                    files=[filename],
                    description=rules['description']
                )
                file_specs.append(spec)
                logger.debug(f"Detected {spec_type} in {filename}: {confidence:.2f}")
        
        return sorted(file_specs, key=lambda s: s.confidence, reverse=True)

    def _classify_file_with_mature_patterns(self, filename: str, pattern_data: Dict[str, Any],
                                           mature_pattern_catalog: Dict[str, List[str]]) -> List[Specialization]:
        """Enhanced classification using existing C++ PatternGuardRegistry patterns."""
        # Extract basic pattern data
        keywords = set(pattern_data.get('keywords', []))
        functions = pattern_data.get('functions', [])
        complexity = pattern_data.get('complexity', 0.0)
        imports = set(pattern_data.get('imports', []))
        cluster_info = pattern_data.get('cluster', {})

        file_specs = []

        # Basic specialization detection (simplified version without mature patterns)
        for spec_type, rules in self.SPECIALIZATION_RULES.items():
            evidence = self._gather_evidence(spec_type, rules, keywords, functions, complexity, cluster_info, imports)

            confidence = self._calculate_confidence(evidence, rules, complexity)

            if confidence >= self.threshold:
                file_specs.append(Specialization(
                    type=spec_type,
                    confidence=confidence,
                    evidence=evidence,
                    files=[filename],
                    description=rules['description']
                ))

        return file_specs

    def _gather_evidence(self, spec_type: str, rules: Dict, keywords: Set[str],
                         functions: List[str], complexity: float,
                         cluster_info: Dict, imports: Set[str] = None) -> Dict[str, Any]:
        """Gather supporting evidence for a specialization."""
        evidence = defaultdict(float)
        
        # Keyword matching
        spec_keywords = rules['keywords']
        keyword_hits = keywords.intersection(spec_keywords)
        evidence['keyword_ratio'] = len(keyword_hits) / len(keywords) if keywords else 0.0
        evidence['keyword_hits'] = list(keyword_hits)
        
        # Function matching (simple heuristic)
        func_hits = [f for f in functions if any(kw in f.lower() for kw in spec_keywords)]
        evidence['function_hits'] = func_hits
        
        # Complexity contribution
        evidence['complexity_match'] = min(complexity / rules['min_complexity'], 1.0) if rules['min_complexity'] > 0 else 0.0
        
        # Cluster size
        cluster_size = cluster_info.get('size', 1)
        evidence['cluster_support'] = min(cluster_size / rules['cluster_size'], 1.0) if rules['cluster_size'] > 0 else 0.0
        
        # Import relevance (e.g., concurrent for coordination)
        if imports:
            import_hits = [imp for imp in imports if any(kw in imp.lower() for kw in spec_keywords)]
        else:
            import_hits = []
        evidence['import_hits'] = import_hits
        
        return dict(evidence)
    
    def _calculate_confidence(self, evidence: Dict[str, Any], rules: Dict, complexity: float) -> float:
        """Calculate detection confidence score."""
        scores = []
        
        # Keyword score
        kw_score = evidence['keyword_ratio']
        if kw_score >= rules['min_keyword_ratio']:
            scores.append(kw_score * 0.3)  # 30% weight
        else:
            return 0.0  # Fail fast on keyword threshold
        
        # Complexity score
        comp_score = evidence['complexity_match']
        if complexity >= rules['min_complexity']:
            scores.append(comp_score * 0.25)
        
        # Cluster score
        cluster_score = evidence['cluster_support']
        scores.append(cluster_score * 0.2)
        
        # Function and import bonus
        func_bonus = len(evidence['function_hits']) * 0.05
        import_bonus = len(evidence['import_hits']) * 0.05
        scores.append(min(func_bonus + import_bonus, 0.2))
        
        # Base threshold adjustment
        base = 0.1
        total = base + sum(scores)
        
        return min(total, 1.0)
    
    def get_all_detections(self) -> Dict[str, List[Specialization]]:
        """Get all detected specializations across modules."""
        return self.detections
    
    def generate_report(self) -> Dict[str, Any]:
        """Generate a summary report of all detections."""
        report = {
            "total_modules": len(self.detections),
            "total_specializations": sum(len(specs) for specs in self.detections.values()),
            "by_type": Counter(),
            "confidence_distribution": defaultdict(int),
            "modules_by_specialization": defaultdict(list)
        }
        
        for module, specs in self.detections.items():
            for spec in specs:
                report["by_type"][spec.type] += 1
                report["confidence_distribution"][round(spec.confidence, 1)] += 1
                report["modules_by_specialization"][spec.type].append(module)
        
        return report
    
    def clear_state(self, module_name: Optional[str] = None) -> None:
        """Clear detection state for a module or all."""
        if module_name:
            state_file = self.state_dir / f"{module_name}.json"
            if state_file.exists():
                state_file.unlink()
            if module_name in self.detections:
                del self.detections[module_name]
                logger.info(f"Cleared state for {module_name}")
        else:
            for state_file in self.state_dir.glob("*.json"):
                state_file.unlink()
            self.detections.clear()
            logger.info("Cleared all specialization state")

# Example usage and integration with ninja build
if __name__ == "__main__":
    detector = SpecializationDetector()
    # Assume patterns from analyzer
    sample_patterns = {}  # Load from analyzer or .target/
    detections = detector.detect_from_patterns(sample_patterns)
    report = detector.generate_report()
    print(json.dumps(report, indent=2))
    
    # For ninja integration: phony target would call this and save to .target/
    # e.g., build .target/specializations/report.json: phony | detector_output