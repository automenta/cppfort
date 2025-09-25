"""Unit tests for specialization_detector.py.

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

import unittest
import json
from unittest.mock import patch, MagicMock
from pathlib import Path
import tempfile
import os

from autonomous_agents.specialization.specialization_detector import (
    SpecializationDetector, Specialization
)
from autonomous_agents.specialization.pattern_analyzer import TestPattern

class TestSpecializationDetector(unittest.TestCase):
    
    def setUp(self):
        self.detector = SpecializationDetector(threshold=0.1)  # Low threshold for tests
        self.temp_dir = tempfile.mkdtemp()
        self.detector.state_dir = Path(self.temp_dir)
    
    def tearDown(self):
        # Clean up temp dir
        for file in Path(self.temp_dir).glob("*.json"):
            file.unlink()
        os.rmdir(self.temp_dir)
    
    def test_gather_evidence_consensus(self):
        """Test evidence gathering for consensus keywords."""
        keywords = {"consensus", "vote", "agreement"}
        functions = ["vote_decision", "reach_quorum"]
        complexity = 0.7
        cluster_info = {"size": 4}
        imports = {"threading", "queue"}
        
        evidence = self.detector._gather_evidence(
            "ConsensusAgent",
            self.detector.SPECIALIZATION_RULES["ConsensusAgent"],
            keywords, functions, complexity, cluster_info, imports
        )
        
        self.assertEqual(sorted(evidence["keyword_hits"]), ["agreement", "consensus", "vote"])
        self.assertAlmostEqual(evidence["keyword_ratio"], 1.0)
        self.assertEqual(evidence["function_hits"], functions)
        self.assertAlmostEqual(evidence["complexity_match"], 1.0)
        self.assertAlmostEqual(evidence["cluster_support"], 1.0)
    
    def test_calculate_confidence_above_threshold(self):
        """Test confidence calculation above threshold."""
        evidence = {
            "keyword_ratio": 0.4,
            "complexity_match": 0.8,
            "cluster_support": 1.0,
            "function_hits": ["test_func"],
            "import_hits": ["test_import"],
            "keyword_hits": ["consensus"]
        }
        rules = self.detector.SPECIALIZATION_RULES["ConsensusAgent"]
        complexity = 0.7
        
        confidence = self.detector._calculate_confidence(evidence, rules, complexity)
        
        # Base 0.1 + kw 0.4*0.3=0.12 + comp 0.8*0.25=0.2 + cluster 1*0.2=0.2 + bonuses 0.1 = ~0.72
        self.assertGreater(confidence, 0.7)
        self.assertLess(confidence, 0.8)
    
    def test_calculate_confidence_below_keyword_threshold(self):
        """Test confidence fails on keyword threshold."""
        evidence = {
            "keyword_ratio": 0.1,  # Below 0.3
            "complexity_match": 1.0,
            "cluster_support": 1.0,
            "function_hits": [],
            "import_hits": []
        }
        rules = self.detector.SPECIALIZATION_RULES["ConsensusAgent"]
        complexity = 1.0
        
        confidence = self.detector._calculate_confidence(evidence, rules, complexity)
        self.assertEqual(confidence, 0.0)
    
    def test_detect_from_patterns_single_file(self):
        """Test detection from single file patterns."""
        sample_patterns = {
            "test_consensus.py": {
                "keywords": ["consensus", "vote", "quorum"],
                "functions": ["reach_consensus"],
                "complexity": 0.7,
                "imports": ["threading"],
                "cluster": {"size": 1}
            }
        }
        
        detections = self.detector.detect_from_patterns(sample_patterns)
        
        self.assertIn("test_consensus.py", detections)
        specs = detections["test_consensus.py"]
        self.assertGreater(len(specs), 0)
        consensus_spec = next((s for s in specs if s.type == "ConsensusAgent"), None)
        self.assertIsNotNone(consensus_spec)
        self.assertGreater(consensus_spec.confidence, 0.5)
    
    def test_detect_from_patterns_no_specialization(self):
        """Test no detection when thresholds not met."""
        sample_patterns = {
            "test_generic.py": {
                "keywords": ["print", "loop"],
                "functions": ["simple_test"],
                "complexity": 0.2,
                "imports": ["sys"],
                "cluster": {"size": 1}
            }
        }
        
        detections = self.detector.detect_from_patterns(sample_patterns)
        
        self.assertIn("test_generic.py", detections)
        self.assertEqual(len(detections["test_generic.py"]), 0)
    
    def test_state_persistence(self):
        """Test save and load state to .target/."""
        # Create sample detection
        spec = Specialization(
            type="TestAgent",
            confidence=0.8,
            evidence={"test": "data"},
            files=["test.py"],
            description="Test spec"
        )
        module_name = "test_module"
        self.detector._save_state(module_name, [spec])
        
        # Verify file created
        state_file = Path(self.temp_dir) / f"{module_name}.json"
        self.assertTrue(state_file.exists())
        
        # Reload and check
        self.detector._load_state()
        reloaded_specs = self.detector.detections.get(module_name, [])
        self.assertEqual(len(reloaded_specs), 1)
        reloaded = reloaded_specs[0]
        self.assertEqual(reloaded.type, "TestAgent")
        self.assertEqual(reloaded.confidence, 0.8)
    
    def test_generate_report(self):
        """Test report generation."""
        # Setup detections
        self.detector.detections = {
            "module1": [Specialization("ConsensusAgent", 0.9, {}, ["file1"], "desc")],
            "module2": [Specialization("CommunicationAgent", 0.6, {}, ["file2"], "desc")]
        }
        
        report = self.detector.generate_report()
        
        self.assertEqual(report["total_modules"], 2)
        self.assertEqual(report["total_specializations"], 2)
        self.assertEqual(report["by_type"]["ConsensusAgent"], 1)
        self.assertEqual(report["by_type"]["CommunicationAgent"], 1)
        self.assertIn(0.9, report["confidence_distribution"])
        self.assertIn("module1", report["modules_by_specialization"]["ConsensusAgent"])
    
    def test_clear_state_module(self):
        """Test clearing state for specific module."""
        # Save state
        self.detector._save_state("test_mod", [Specialization("Test", 0.5, {}, [], "")])
        
        # Clear
        self.detector.clear_state("test_mod")
        
        # Verify
        self.assertNotIn("test_mod", self.detector.detections)
        state_file = self.detector.state_dir / "test_mod.json"
        self.assertFalse(state_file.exists())
    
    def test_clear_state_all(self):
        """Test clearing all state."""
        # Save multiple
        self.detector._save_state("mod1", [])
        self.detector._save_state("mod2", [])
        
        # Clear all
        self.detector.clear_state()
        
        self.assertEqual(self.detector.detections, {})
        self.assertEqual(list(self.detector.state_dir.glob("*.json")), [])

if __name__ == "__main__":
    unittest.main()