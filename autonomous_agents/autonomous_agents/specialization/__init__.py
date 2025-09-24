"""Specialization detection and analysis modules."""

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