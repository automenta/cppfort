"""Specialization detection and analysis modules.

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

from .pattern_analyzer import PatternAnalyzer
from .specialization_detector import SpecializationDetector
from .test_runner import SpecializationTestRunner

class SpecializationSystem:
    """Main interface for the agent specialization system."""

    def __init__(self):
        self.analyzer = PatternAnalyzer()
        self.detector = SpecializationDetector()
        self.runner = SpecializationTestRunner()

    def analyze_tests(self, test_dir: str):
        """Analyze test patterns in directory."""
        return self.analyzer.analyze_tests(test_dir)

    def run_adaptive_execution(self, iterations: int = 5):
        """Run adaptive execution with specialization tracking."""
        return self.runner.run_specialization_analysis(iterations)

    def show_specialization_report(self):
        """Display specialization report."""
        return self.runner.generate_report()

__all__ = ["SpecializationSystem", "PatternAnalyzer", "SpecializationDetector", "SpecializationTestRunner"]