"""Real LCEL Lathe - LLM-powered cpp2 stage1 compiler processing.

Copyright (C) 2025 CppFort Trustless Compiler Project

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU Affero General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.
"""

import subprocess
import time
import json
from pathlib import Path
from .specialization import SpecializationSystem
import glob
import os

class RealLCELLathe:
    def __init__(self):
        self.cycle = 0
        # Following BMAD standards: .target/reports/ for outputs
        self.results_path = Path(".target/reports/lcel_real_lathe.json")
        self.state_path = Path(".target/share/autonomous_agents/data")
        self.results_path.parent.mkdir(parents=True, exist_ok=True)
        self.state_path.mkdir(parents=True, exist_ok=True)
        self.spec_system = SpecializationSystem()

    def find_cpp2_files(self):
        """Find actual cpp2 regression test files."""
        patterns = [
            "regression-tests/*.cpp2",
            "src/test/regression-tests/*.cpp2"
        ]
        files = []
        for pattern in patterns:
            files.extend(glob.glob(pattern))
        return files[:10]

    def _detect_llm_backends(self):
        """Detect if any LLM backend bindings or bridge packages are available.

        This method intentionally only probes installed packages and env vars
        and does not create any files. It returns a dict used for diagnostics.
        """
        diagnostics = {
            "llm_enabled_env": bool(os.environ.get("LCEL_LLM_ENABLED")),
            "mcp_bridge_installed": False,
            "mcp_bridge_wheel_present": False,
            "notes": []
        }

        # Check for installed package by import
        try:
            import importlib
            spec = importlib.util.find_spec("lcel_mcp_bridge") or importlib.util.find_spec("mcp_lcel_bridge")
            if spec is not None:
                diagnostics["mcp_bridge_installed"] = True
        except Exception:
            diagnostics["notes"].append("import probe failed")

        # Check for wheel artifacts in dist/ as an additional signal
        try:
            for p in Path("dist").glob("*lcel_mcp_bridge*.whl"):
                diagnostics["mcp_bridge_wheel_present"] = True
                break
        except Exception:
            pass

        if not diagnostics["llm_enabled_env"] and not diagnostics["mcp_bridge_installed"]:
            diagnostics["notes"].append("No LLM bridge detected: set LCEL_LLM_ENABLED=1 or install mcp-lcel-bridge wheel in the venv")

        return diagnostics

    def _detect_regional_tool(self):
        """Detect whether the expected regional isolation ninja target exists.

        We inspect build.ninja for a target named 'regional_isolation_tool' and
        return a boolean and notes for diagnostics.
        """
        build_file = Path("build.ninja")
        if not build_file.exists():
            return {"present": False, "notes": ["build.ninja not found in repo root"]}

        try:
            content = build_file.read_text()
            if "regional_isolation_tool" in content:
                return {"present": True, "notes": []}
            else:
                return {"present": False, "notes": ["regional_isolation_tool target not found in build.ninja"]}
        except Exception as e:
            return {"present": False, "notes": [f"error reading build.ninja: {e}"]}

    def process_cpp2_with_llm(self, cpp2_file):
        """Use LLM-based agents to process cpp2 file."""
        if not os.path.exists(cpp2_file):
            return {"error": "File not found", "time": 0}

        start_time = time.time()
        try:
            with open(cpp2_file, 'r') as f:
                content = f.read()

            # Use specialization system to analyze with LLMs
            file_dir = os.path.dirname(cpp2_file)
            patterns = self.spec_system.analyze_tests(file_dir)

            if 'error' not in patterns:
                detections = self.spec_system.detector.detect_from_patterns(patterns)
                llm_time = time.time() - start_time

                return {
                    "success": True,
                    "llm_time": llm_time,
                    "patterns_found": len(patterns),
                    "specializations": len(detections.get(os.path.basename(cpp2_file), [])),
                    "content_size": len(content)
                }
            else:
                return {"error": patterns["error"], "time": time.time() - start_time}
        except Exception as e:
            return {"error": str(e), "time": time.time() - start_time}

    def spin(self):
        """Real lathe that engages LLMs for cpp2 processing."""
        cpp2_files = self.find_cpp2_files()
        if not cpp2_files:
            return {"error": "No cpp2 files found"}

        self.cycle += 1
        cycle_start = time.time()
        results = []
        total_llm_time = 0

        # Diagnostics for environment and build tooling
        llm_diag = self._detect_llm_backends()
        regional_diag = self._detect_regional_tool()

        # If no LLM backends, record diagnostic and avoid attempting LLM-heavy actions
        llm_available = llm_diag.get("mcp_bridge_installed") or llm_diag.get("llm_enabled_env")

        for cpp2_file in cpp2_files:
            if not llm_available:
                # Short-circuit processing when no LLM backend is present and provide clear diagnostic
                result = {"error": f"LLM backend not available", "diagnostics": llm_diag}
            else:
                result = self.process_cpp2_with_llm(cpp2_file)
            results.append({"file": cpp2_file, "result": result})

            if "llm_time" in result:
                total_llm_time += result["llm_time"]

        cycle_time = time.time() - cycle_start

        cycle_data = {
            "cycle": self.cycle,
            "timestamp": time.time(),
            "total_llm_time": total_llm_time,
            "llm_utilization": total_llm_time / cycle_time,
            "files_processed": len(cpp2_files),
            "successful_files": sum(1 for r in results if r["result"].get("success", False)),
            "files": results,
            "diagnostics": {
                "llm": llm_diag,
                "regional_tool": regional_diag,
                "note": "All diagnostics are informational; no files written outside .target/"
            }
        }

        # Save to .target/reports/
        with open(self.results_path, "w") as f:
            json.dump(cycle_data, f, indent=2)

        return cycle_data

def run_lcel_lathe():
    """Entry point for LCEL lathe."""
    lathe = RealLCELLathe()
    return lathe.spin()