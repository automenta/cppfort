#!/usr/bin/env python3
"""
Test Progress Tracker and Visualizer
Tracks regression test results over time and creates graphs of pass/fail trends.
"""

import json
import datetime
from pathlib import Path
from typing import Dict, List, Any
import argparse

try:
    import matplotlib.pyplot as plt
    import numpy as np
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False

class TestProgressTracker:
    def __init__(self, results_file: str = "regression_test_results.json",
                 history_file: str = "test_history.json"):
        self.results_file = Path(results_file)
        self.history_file = Path(history_file)
        self.history = self._load_history()

    def _load_history(self) -> List[Dict]:
        """Load test history from file."""
        if self.history_file.exists():
            with open(self.history_file, 'r') as f:
                return json.load(f)
        return []

    def _save_history(self):
        """Save test history to file."""
        with open(self.history_file, 'w') as f:
            json.dump(self.history, f, indent=2)

    def record_current_results(self):
        """Record current test results to history."""
        if not self.results_file.exists():
            print(f"❌ Results file {self.results_file} not found")
            return

        with open(self.results_file, 'r') as f:
            current_results = json.load(f)

        # Add timestamp and append to history
        current_results['recorded_at'] = datetime.datetime.now().isoformat()
        self.history.append(current_results)
        self._save_history()

        print(f"✅ Recorded results: {current_results['summary']['total_passed']}/{current_results['summary']['total_tests']} tests passing")

    def generate_progress_graph(self, output_file: str = "test_progress.png"):
        """Generate a graph showing test progress over time."""
        if not MATPLOTLIB_AVAILABLE:
            print("❌ matplotlib not available - install with: pip install matplotlib")
            return

        if not self.history:
            print("❌ No history data to graph")
            return

        # Extract data for plotting
        timestamps = []
        total_tests = []
        passed_tests = []
        failed_tests = []
        pass_rates = []

        for entry in self.history:
            timestamps.append(datetime.datetime.fromisoformat(entry['recorded_at']))
            summary = entry['summary']
            total_tests.append(summary['total_tests'])
            passed_tests.append(summary['total_passed'])
            failed_tests.append(summary['total_failed'])
            pass_rates.append(summary['pass_rate'] * 100)  # Convert to percentage

        # Create the plot
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8))

        # Plot 1: Pass/Fail counts over time
        ax1.plot(timestamps, passed_tests, 'g-o', label='Passed', linewidth=2)
        ax1.plot(timestamps, failed_tests, 'r-o', label='Failed', linewidth=2)
        ax1.plot(timestamps, total_tests, 'b--', label='Total', alpha=0.7)
        ax1.set_ylabel('Number of Tests')
        ax1.set_title('Regression Test Results Over Time')
        ax1.legend()
        ax1.grid(True, alpha=0.3)

        # Plot 2: Pass rate over time
        ax2.plot(timestamps, pass_rates, 'g-o', linewidth=2, markersize=6)
        ax2.set_ylabel('Pass Rate (%)')
        ax2.set_xlabel('Time')
        ax2.set_title('Test Pass Rate Over Time')
        ax2.grid(True, alpha=0.3)
        ax2.set_ylim(0, 100)

        # Format x-axis
        for ax in [ax1, ax2]:
            ax.tick_params(axis='x', rotation=45)

        plt.tight_layout()
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        print(f"✅ Graph saved to {output_file}")

        # Also show current status
        if self.history:
            latest = self.history[-1]
            print(f"\n📊 Latest Results:")
            print(f"  Total Tests: {latest['summary']['total_tests']}")
            print(f"  Passed: {latest['summary']['total_passed']}")
            print(f"  Failed: {latest['summary']['total_failed']}")
            print(f"  Pass Rate: {latest['summary']['pass_rate']*100:.1f}%")

    def show_test_breakdown(self):
        """Show breakdown of current test results by category."""
        if not self.results_file.exists():
            print(f"❌ Results file {self.results_file} not found")
            return

        with open(self.results_file, 'r') as f:
            results = json.load(f)

        print(f"\n🧪 Test Breakdown for {results.get('branch', 'unknown branch')}:")
        print(f"   Timestamp: {results.get('timestamp', 'unknown')}")

        for test_suite, data in results['test_runs'].items():
            total = data.get('total_tests', 0)
            passed = data.get('passed', 0)
            failed = data.get('failed', 0)

            if total > 0:
                pass_rate = (passed / total) * 100
                status = "✅" if pass_rate == 100 else "❌" if pass_rate == 0 else "⚠️"
                print(f"   {status} {test_suite}: {passed}/{total} ({pass_rate:.1f}%)")

                if 'note' in data:
                    print(f"      Note: {data['note']}")
                if 'failure_reason' in data:
                    print(f"      Failure: {data['failure_reason']}")

    def compare_with_previous(self):
        """Compare current results with previous run."""
        if len(self.history) < 2:
            print("❌ Need at least 2 history entries to compare")
            return

        current = self.history[-1]
        previous = self.history[-2]

        curr_passed = current['summary']['total_passed']
        prev_passed = previous['summary']['total_passed']

        curr_total = current['summary']['total_tests']
        prev_total = previous['summary']['total_tests']

        print(f"\n📈 Comparison with Previous Run:")
        print(f"   Tests Passed: {curr_passed} (was {prev_passed}) {'📈' if curr_passed > prev_passed else '📉' if curr_passed < prev_passed else '➡️'}")
        print(f"   Total Tests:  {curr_total} (was {prev_total})")

        if curr_passed != prev_passed:
            diff = curr_passed - prev_passed
            print(f"   Net Change: {'+' if diff > 0 else ''}{diff} tests")

def main():
    parser = argparse.ArgumentParser(description="Track and visualize test progress")
    parser.add_argument("--record", action="store_true", help="Record current results")
    parser.add_argument("--graph", action="store_true", help="Generate progress graph")
    parser.add_argument("--breakdown", action="store_true", help="Show test breakdown")
    parser.add_argument("--compare", action="store_true", help="Compare with previous")
    parser.add_argument("--all", action="store_true", help="Do all actions")

    args = parser.parse_args()

    tracker = TestProgressTracker()

    if args.all or args.record:
        tracker.record_current_results()

    if args.all or args.breakdown:
        tracker.show_test_breakdown()

    if args.all or args.compare:
        tracker.compare_with_previous()

    if args.all or args.graph:
        tracker.generate_progress_graph()

if __name__ == "__main__":
    main()