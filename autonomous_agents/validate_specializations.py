"""Validation script for autonomous agents specialization system on regression tests.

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
import sys
from pathlib import Path
import os

# Add to path for local import
sys.path.insert(0, str(Path(__file__).parent))

from autonomous_agents.specialization import SpecializationSystem

def main():
    # Ensure .target/reports exists
    report_dir = Path(".target/reports")
    report_dir.mkdir(parents=True, exist_ok=True)
    
    # Initialize system
    system = SpecializationSystem()
    
    # Analyze regression tests
    test_dir = "src/stage1/regression-tests"
    print(f"Analyzing patterns in {test_dir}...")
    patterns = system.analyze_tests(test_dir)
    
    if 'error' in patterns:
        print(f"Analysis error: {patterns['error']}")
        sys.exit(1)
    
    print(f"Found {len(patterns)} test files with patterns.")
    
    # Detect specializations
    print("Detecting specializations...")
    detections = system.detector.detect_from_patterns(patterns)
    
    print(f"Detected specializations in {len(detections)} files.")
    
    # Generate report
    report = system.detector.generate_report()
    
    # Save report
    report_path = report_dir / "specialization_report.json"
    with open(report_path, 'w') as f:
        json.dump(report, f, indent=2)
    
    print(f"Report saved to {report_path}")
    
    # Print summary
    print("\n=== Specialization Report Summary ===")
    print(f"Total modules analyzed: {report['total_modules']}")
    print(f"Total specializations detected: {report['total_specializations']}")
    print("\nSpecializations by type:")
    for spec_type, count in report['by_type'].items():
        print(f"  {spec_type}: {count}")
    print("\nConfidence distribution:")
    for conf, count in sorted(report['confidence_distribution'].items()):
        print(f"  {conf}: {count}")
    print("\nModules by specialization:")
    for spec_type, modules in report['modules_by_specialization'].items():
        print(f"  {spec_type}: {', '.join(modules[:5])}{'...' if len(modules) > 5 else ''}")
    
    # Check for state files
    state_files = list(system.detector.state_dir.glob("*.json"))
    print(f"\nState persisted to {len(state_files)} files in .target/autonomous_agents/specializations/")

if __name__ == "__main__":
    main()