"""Python-C++ bridge for existing MLIR-style regional isolation system.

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

import os
import json
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from .hooks_flow_control import HookResult


@dataclass
class RegionalIsolationResult:
    """Result from C++ regional isolation processing."""
    success: bool
    regions_created: int
    total_complexity: int
    max_region_complexity: int
    protected_patterns: List[str]
    assumption_fraying_detected: bool
    validation_errors: List[str]


class RegionalIsolationBridge:
    """Bridge to existing C++ regional isolation system."""

    def __init__(self, build_dir: str = "build"):
        self.build_dir = Path(build_dir)
        self.regional_executable = self.build_dir / "regional_isolation_tool"

        # Paths to existing C++ implementation
        self.cpp_regional_src = Path("src/main/cpp2/stage1/parts/regional_isolation")
        self.regional_isolation_cpp = self.cpp_regional_src / "regional_isolation.cpp2"
        self.pattern_guards_cpp = self.cpp_regional_src / "pattern_guards.cpp2"

        # Build the C++ tool if needed
        self._ensure_cpp_tool_built()

    def _ensure_cpp_tool_built(self) -> bool:
        """Ensure the C++ regional isolation tool is built."""
        if self.regional_executable.exists():
            return True

        try:
            # Build the regional isolation tool using ninja
            result = subprocess.run([
                "ninja", "-f", "build.ninja", "regional_isolation_tool"
            ], capture_output=True, text=True, cwd=".")

            if result.returncode == 0:
                return True
            else:
                print(f"Failed to build regional isolation tool: {result.stderr}")
                return False

        except subprocess.CalledProcessError as e:
            print(f"Error building regional isolation tool: {e}")
            return False

    def validate_regional_boundaries(self, file_path: str,
                                   max_complexity: int = 150) -> HookResult:
        """Validate file using existing C++ SystemsCodeRegion boundaries."""

        if not self._ensure_cpp_tool_built():
            return HookResult(
                exit_code=1,
                message="Regional isolation C++ tool not available",
                data={"error": "build_failed"}
            )

        try:
            # Call existing C++ regional validation
            cmd = [
                str(self.regional_executable),
                "--validate-boundaries",
                "--file", file_path,
                "--max-complexity", str(max_complexity),
                "--output-json"
            ]

            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)

            if result.returncode == 0:
                # Parse C++ validation result
                validation_data = json.loads(result.stdout)

                if validation_data.get("boundaries_valid", False):
                    return HookResult(
                        exit_code=0,
                        message="Regional boundaries validated successfully",
                        data=validation_data
                    )
                else:
                    return HookResult(
                        exit_code=2,  # Block - boundaries invalid
                        message=f"Regional boundary validation failed: {validation_data.get('error', 'unknown')}",
                        data=validation_data
                    )
            else:
                return HookResult(
                    exit_code=1,
                    message=f"Regional validation process failed: {result.stderr}",
                    data={"stderr": result.stderr}
                )

        except subprocess.TimeoutExpired:
            return HookResult(
                exit_code=1,
                message="Regional validation timed out",
                data={"timeout": True}
            )
        except Exception as e:
            return HookResult(
                exit_code=1,
                message=f"Regional validation error: {str(e)}",
                data={"exception": str(e)}
            )

    def detect_protected_patterns(self, file_path: str) -> HookResult:
        """Use existing PatternGuardRegistry to detect mature patterns."""

        if not self._ensure_cpp_tool_built():
            return HookResult(
                exit_code=1,
                message="Pattern guard tool not available",
                data={"error": "build_failed"}
            )

        try:
            # Call existing C++ pattern detection
            cmd = [
                str(self.regional_executable),
                "--detect-patterns",
                "--file", file_path,
                "--output-json"
            ]

            result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)

            if result.returncode == 0:
                pattern_data = json.loads(result.stdout)

                protected_patterns = pattern_data.get("protected_patterns", [])
                if protected_patterns:
                    return HookResult(
                        exit_code=2,  # Block - protected patterns detected
                        message=f"Protected patterns detected: {', '.join(protected_patterns)}",
                        data={
                            "protected_patterns": protected_patterns,
                            "pattern_details": pattern_data
                        }
                    )
                else:
                    return HookResult(
                        exit_code=0,
                        message="No protected patterns detected",
                        data=pattern_data
                    )
            else:
                return HookResult(
                    exit_code=1,
                    message=f"Pattern detection failed: {result.stderr}",
                    data={"stderr": result.stderr}
                )

        except Exception as e:
            return HookResult(
                exit_code=1,
                message=f"Pattern detection error: {str(e)}",
                data={"exception": str(e)}
            )

    def decompose_file_into_regions(self, file_path: str) -> RegionalIsolationResult:
        """Use existing C++ decompose_into_regions() function."""

        try:
            cmd = [
                str(self.regional_executable),
                "--decompose-regions",
                "--file", file_path,
                "--max-region-loc", "150",
                "--output-json"
            ]

            result = subprocess.run(cmd, capture_output=True, text=True, timeout=45)

            if result.returncode == 0:
                decomp_data = json.loads(result.stdout)

                return RegionalIsolationResult(
                    success=True,
                    regions_created=decomp_data.get("regions_created", 0),
                    total_complexity=decomp_data.get("total_complexity", 0),
                    max_region_complexity=decomp_data.get("max_region_complexity", 0),
                    protected_patterns=decomp_data.get("protected_patterns", []),
                    assumption_fraying_detected=decomp_data.get("assumption_fraying", False),
                    validation_errors=[]
                )
            else:
                return RegionalIsolationResult(
                    success=False,
                    regions_created=0,
                    total_complexity=0,
                    max_region_complexity=0,
                    protected_patterns=[],
                    assumption_fraying_detected=False,
                    validation_errors=[result.stderr]
                )

        except Exception as e:
            return RegionalIsolationResult(
                success=False,
                regions_created=0,
                total_complexity=0,
                max_region_complexity=0,
                protected_patterns=[],
                assumption_fraying_detected=False,
                validation_errors=[str(e)]
            )

    def process_regions_safely(self, regions_data: Dict[str, Any]) -> HookResult:
        """Use existing process_regions_individually() and validate_and_compose()."""

        try:
            # Write regions data to temporary file for C++ processing
            with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
                json.dump(regions_data, f, indent=2)
                temp_regions_file = f.name

            cmd = [
                str(self.regional_executable),
                "--process-regions",
                "--regions-file", temp_regions_file,
                "--validate-composition",
                "--output-json"
            ]

            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)

            # Clean up temp file
            os.unlink(temp_regions_file)

            if result.returncode == 0:
                process_data = json.loads(result.stdout)

                if process_data.get("composition_valid", False):
                    return HookResult(
                        exit_code=0,
                        message="Regional processing completed successfully",
                        data=process_data
                    )
                else:
                    return HookResult(
                        exit_code=2,
                        message=f"Regional composition failed: {process_data.get('error', 'unknown')}",
                        data=process_data
                    )
            else:
                return HookResult(
                    exit_code=1,
                    message=f"Regional processing failed: {result.stderr}",
                    data={"stderr": result.stderr}
                )

        except Exception as e:
            return HookResult(
                exit_code=1,
                message=f"Regional processing error: {str(e)}",
                data={"exception": str(e)}
            )

    def check_assumption_fraying(self, file_path: str) -> HookResult:
        """Use existing assumption fraying detection from SystemsCodeRegion."""

        try:
            cmd = [
                str(self.regional_executable),
                "--check-assumption-fraying",
                "--file", file_path,
                "--output-json"
            ]

            result = subprocess.run(cmd, capture_output=True, text=True, timeout=20)

            if result.returncode == 0:
                fraying_data = json.loads(result.stdout)

                if fraying_data.get("assumption_fraying_detected", False):
                    return HookResult(
                        exit_code=2,  # Block - assumption fraying detected
                        message="Assumption fraying detected - mature patterns at risk",
                        data=fraying_data
                    )
                else:
                    return HookResult(
                        exit_code=0,
                        message="No assumption fraying detected",
                        data=fraying_data
                    )
            else:
                return HookResult(
                    exit_code=1,
                    message=f"Assumption fraying check failed: {result.stderr}",
                    data={"stderr": result.stderr}
                )

        except Exception as e:
            return HookResult(
                exit_code=1,
                message=f"Assumption fraying check error: {str(e)}",
                data={"exception": str(e)}
            )

    def validate_abstraction_integrity(self, file_path: str) -> HookResult:
        """Use existing abstraction layer integrity validation."""

        try:
            cmd = [
                str(self.regional_executable),
                "--validate-abstraction-integrity",
                "--file", file_path,
                "--output-json"
            ]

            result = subprocess.run(cmd, capture_output=True, text=True, timeout=25)

            if result.returncode == 0:
                integrity_data = json.loads(result.stdout)

                if integrity_data.get("abstraction_integrity_valid", False):
                    return HookResult(
                        exit_code=0,
                        message="Abstraction integrity validated",
                        data=integrity_data
                    )
                else:
                    return HookResult(
                        exit_code=2,  # Block - integrity violations
                        message=f"Abstraction integrity violations: {integrity_data.get('violations', [])}",
                        data=integrity_data
                    )
            else:
                return HookResult(
                    exit_code=1,
                    message=f"Abstraction integrity check failed: {result.stderr}",
                    data={"stderr": result.stderr}
                )

        except Exception as e:
            return HookResult(
                exit_code=1,
                message=f"Abstraction integrity error: {str(e)}",
                data={"exception": str(e)}
            )

    def get_mature_pattern_catalog(self) -> Dict[str, List[str]]:
        """Get the mature pattern catalog from existing PatternGuardRegistry."""

        try:
            cmd = [
                str(self.regional_executable),
                "--list-patterns",
                "--output-json"
            ]

            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)

            if result.returncode == 0:
                return json.loads(result.stdout)
            else:
                # Fallback to hardcoded catalog based on existing C++ implementation
                return {
                    "RAII": ["unique_ptr", "shared_ptr", "lock_guard", "scoped_lock"],
                    "SFINAE": ["enable_if", "is_same", "conditional", "decltype"],
                    "CRTP": ["template", "derived", "static_cast"],
                    "TEMPLATE_META": ["template", "constexpr", "static_assert", "integral_constant"],
                    "MLIR_PASSES": ["Pass", "PassManager", "Operation", "Region"],
                    "TYPE_TRAITS": ["is_integral", "is_pointer", "remove_reference", "add_const"],
                    "POLICY_BASED": ["policy", "template", "mixin"],
                    "TAG_DISPATCH": ["tag", "dispatch", "overload"],
                    "EXPRESSION_TEMPLATES": ["operator+", "operator*", "template", "expression"],
                    "PIMPL": ["pimpl", "impl", "private"]
                }

        except Exception:
            # Return fallback catalog
            return {
                "RAII": ["unique_ptr", "shared_ptr", "lock_guard"],
                "TEMPLATE_META": ["template", "constexpr", "static_assert"],
                "MLIR_PASSES": ["Pass", "Operation", "Region"]
            }

    def get_bridge_status(self) -> Dict[str, Any]:
        """Get status of the C++ bridge integration."""

        return {
            "cpp_tool_available": self.regional_executable.exists(),
            "cpp_sources_exist": {
                "regional_isolation.cpp2": self.regional_isolation_cpp.exists(),
                "pattern_guards.cpp2": self.pattern_guards_cpp.exists()
            },
            "build_dir": str(self.build_dir),
            "mature_patterns_available": len(self.get_mature_pattern_catalog()),
            "bridge_ready": self._ensure_cpp_tool_built()
        }