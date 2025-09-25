#!/usr/bin/env python3
"""
Regression Test Harness for Cppfort Stage1 Transpiler.
Inspired by LLVM LIT: Parses directives in .cpp2 files, generates ninja builds,
executes, validates output, and triggers MCP debugger on regressions.

LCEL Integration:
- Uses real LangChain Expression Language for AI-powered analysis
- Supports multiple LLM providers: OpenRouter, NVIDIA NIM, Google Gemini
- Implements quota management for free tiers
- Portable across environments with graceful fallbacks

Required Environment Variables (optional - falls back to basic analysis):
- OPENROUTER_API_KEY: For OpenRouter API (free tier: 100 req/hour)
- NVIDIA_API_KEY: For NVIDIA NIM (free tier: 1000 req/day)
- GEMINI_API_KEY: For Google Gemini (free tier: 1500 req/day)
"""

import os
import sys
import glob
import re
import subprocess
import json
import tempfile
import shutil
import argparse
from pathlib import Path
from typing import List, Dict, Any, Optional

# LCEL imports for actual AI analysis
try:
    from langchain_core.runnables import RunnablePassthrough, RunnableLambda
    from langchain_core.prompts import ChatPromptTemplate
    from langchain_core.output_parsers import JsonOutputParser, StrOutputParser
    from langchain_openai import ChatOpenAI
    from langchain_google_genai import ChatGoogleGenerativeAI
    from langchain_nvidia_ai_endpoints import ChatNVIDIA
    from langchain_openai import OpenAI
    import openai
    LCEL_AVAILABLE = True
except ImportError:
    LCEL_AVAILABLE = False
    print("⚠️  LCEL libraries not available, falling back to basic analysis")

# Config: Align with project (g++-13 for C++, stage1 transpiler)
TRANSPILER_CMD = str(Path(__file__).parent.parent / "build" / "stage1_transpiler")  # From project root
CXX_CMD = "g++-13"
CXX_FLAGS = "-std=c++20 -g -O0 -I src/main/cpp -I src/main/cpp2/stage1"
NINJA_CMD = "ninja"

# Directive Patterns (LLVM LIT style, adapted for Cpp2)
RUN_RE = re.compile(r'//\s*RUN:\s*(.*)')
XFAIL_RE = re.compile(r'//\s*XFAIL:\s*(.*)')
CHECK_RE = re.compile(r'//\s*CHECK:\s*(.*)')
CHECK_NOT_RE = re.compile(r'//\s*CHECK-NOT:\s*(.*)')
EXPECTED_ERROR_RE = re.compile(r'//\s*EXPECTED-ERROR:\s*(.*)')

class QuotaManager:
    """Manages quotas across multiple LLM providers for portable LCEL usage."""

    def __init__(self):
        self.providers = {
            'openrouter': {
                'model': 'openai/gpt-4o-mini',
                'quota_limit': 100,  # requests per hour (free tier)
                'used': 0,
                'reset_time': None,
                'priority': 1
            },
            'nvidia': {
                'model': 'meta/llama-3.1-8b-instruct',
                'quota_limit': 1000,  # requests per day (free tier)
                'used': 0,
                'reset_time': None,
                'priority': 2
            },
            'gemini': {
                'model': 'gemini-1.5-flash',
                'quota_limit': 1500,  # requests per day (free tier)
                'used': 0,
                'reset_time': None,
                'priority': 3
            }
        }
        self.current_provider = 'openrouter'

    def get_available_provider(self) -> str:
        """Get the best available provider based on quota and priority."""
        available = [(name, config) for name, config in self.providers.items()
                    if config['used'] < config['quota_limit']]

        if not available:
            # Reset all quotas if none available (simple daily reset simulation)
            for config in self.providers.values():
                config['used'] = 0
            available = list(self.providers.items())

        # Sort by priority (lower number = higher priority) then by remaining quota
        available.sort(key=lambda x: (x[1]['priority'], x[1]['quota_limit'] - x[1]['used']))
        return available[0][0]

    def record_usage(self, provider: str):
        """Record usage for a provider."""
        if provider in self.providers:
            self.providers[provider]['used'] += 1

    def get_llm_for_provider(self, provider: str):
        """Get the appropriate LLM instance for a provider."""
        if not LCEL_AVAILABLE:
            return None

        config = self.providers.get(provider, {})
        model = config.get('model', 'gpt-4o-mini')

        try:
            if provider == 'openrouter':
                return ChatOpenAI(
                    model=model,
                    openai_api_base="https://openrouter.ai/api/v1",
                    openai_api_key=os.getenv('OPENROUTER_API_KEY'),
                    temperature=0.1
                )
            elif provider == 'nvidia':
                return ChatNVIDIA(
                    model=model,
                    nvidia_api_key=os.getenv('NVIDIA_API_KEY'),
                    temperature=0.1
                )
            elif provider == 'gemini':
                return ChatGoogleGenerativeAI(
                    model=model,
                    google_api_key=os.getenv('GEMINI_API_KEY'),
                    temperature=0.1
                )
        except Exception as e:
            print(f"⚠️  Failed to initialize {provider} LLM: {e}")
            return None

        return None

class LCELCpp2Analyzer:
    """Real LCEL-based analyzer for Cpp2 code with quota management."""

    def __init__(self):
        self.quota_manager = QuotaManager()
        self.analysis_chain = self._create_analysis_chain()
        self.risk_chain = self._create_risk_chain()

    def _create_analysis_chain(self):
        """Create LCEL chain for code analysis."""
        if not LCEL_AVAILABLE:
            return None

        template = """Analyze this Cpp2 code for potential issues and patterns:

Code:
{code}

Provide analysis in JSON format:
{{
    "complexity_score": <0-10>,
    "has_functions": <boolean>,
    "has_classes": <boolean>,
    "has_inspect": <boolean>,
    "has_ufcs": <boolean>,
    "has_contracts": <boolean>,
    "risk_factors": [<list of risk descriptions>],
    "recommendations": [<list of improvement suggestions>],
    "patterns_found": [<list of notable patterns>]
}}"""

        prompt = ChatPromptTemplate.from_template(template)

        return (
            {"code": RunnablePassthrough()}
            | prompt
            | self._get_llm_with_fallback()
            | JsonOutputParser()
        )

    def _create_risk_chain(self):
        """Create LCEL chain for risk assessment."""
        if not LCEL_AVAILABLE:
            return None

        template = """Assess the risk level of running this Cpp2 test:

Code: {code}
File: {file_path}

Risk factors to consider:
- Syntax complexity
- Use of advanced Cpp2 features
- Potential for compilation issues
- Runtime safety concerns

Provide risk assessment in JSON:
{{
    "risk_score": <0.0-1.0>,
    "risk_level": <"low"|"medium"|"high">,
    "concerns": [<list of specific concerns>],
    "confidence": <0.0-1.0>
}}"""

        prompt = ChatPromptTemplate.from_template(template)

        return (
            {"code": RunnablePassthrough(), "file_path": RunnablePassthrough()}
            | prompt
            | self._get_llm_with_fallback()
            | JsonOutputParser()
        )

    def _get_llm_with_fallback(self):
        """Get LLM with automatic provider rotation."""
        def get_llm(_):
            provider = self.quota_manager.get_available_provider()
            llm = self.quota_manager.get_llm_for_provider(provider)
            if llm:
                self.quota_manager.record_usage(provider)
                return llm
            # Fallback to basic analysis if no LLM available
            return RunnableLambda(lambda x: {"error": "No LLM available", "basic_analysis": True})

        return RunnableLambda(get_llm)

    def analyze_code(self, code: str, file_path: str) -> Dict[str, Any]:
        """Analyze Cpp2 code using LCEL chains."""
        if not LCEL_AVAILABLE:
            return self._fallback_analysis(code, file_path)

        try:
            # Run analysis chain
            analysis_result = self.analysis_chain.invoke(code)

            # Run risk assessment
            risk_result = self.risk_chain.invoke({"code": code, "file_path": file_path})

            # Combine results
            result = {
                "file": str(file_path),
                "line_count": len(code.split('\n')),
                "char_count": len(code),
                "complexity_score": analysis_result.get("complexity_score", 0),
                "has_functions": analysis_result.get("has_functions", False),
                "has_classes": analysis_result.get("has_classes", False),
                "has_inspect": analysis_result.get("has_inspect", False),
                "has_ufcs": analysis_result.get("has_ufcs", False),
                "has_contracts": analysis_result.get("has_contracts", False),
                "risk_factors": analysis_result.get("risk_factors", []),
                "recommendations": analysis_result.get("recommendations", []),
                "patterns_found": analysis_result.get("patterns_found", []),
                "risk_score": risk_result.get("risk_score", 0.0),
                "risk_level": risk_result.get("risk_level", "unknown"),
                "concerns": risk_result.get("concerns", []),
                "confidence": risk_result.get("confidence", 0.5),
                "lcel_used": True,
                "provider_used": self.quota_manager.current_provider
            }

            return result

        except Exception as e:
            print(f"❌ LCEL analysis failed: {e}")
            return self._fallback_analysis(code, file_path)

    def _fallback_analysis(self, code: str, file_path: str) -> Dict[str, Any]:
        """Fallback basic analysis when LCEL is not available."""
        return {
            "file": str(file_path),
            "line_count": len(code.split('\n')),
            "char_count": len(code),
            "has_functions": '->' in code,
            "has_classes": '@struct' in code or 'class' in code,
            "has_inspect": 'inspect' in code,
            "has_ufcs": '::' in code and '(' in code,
            "has_contracts": 'requires' in code,
            "complexity_score": code.count('if') + code.count('for') + code.count('while'),
            "risk_factors": ["LCEL not available - using basic analysis"],
            "recommendations": ["Install LCEL dependencies for advanced analysis"],
            "patterns_found": [],
            "risk_score": 0.5,
            "risk_level": "unknown",
            "concerns": ["Limited analysis capabilities"],
            "confidence": 0.3,
            "lcel_used": False
        }

# Global analyzer instance
lcel_analyzer = LCELCpp2Analyzer()

class TestDirective:
    def __init__(self):
        self.run_commands: List[str] = []
        self.xfail: bool = False  # True if XFAIL: *
        self.checks: List[str] = []
        self.check_nots: List[str] = []
        self.expected_errors: List[str] = []

    def to_dict(self) -> Dict[str, Any]:
        return {
            "run_commands": self.run_commands,
            "xfail": self.xfail,
            "checks": self.checks,
            "check_nots": self.check_nots,
            "expected_errors": self.expected_errors
        }

def parse_directives(file_path: Path) -> TestDirective:
    """Parse test directives from .cpp2 file."""
    directives = TestDirective()
    with open(file_path, 'r') as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if m := RUN_RE.match(line):
                directives.run_commands.append(m.group(1).strip())
            elif m := XFAIL_RE.match(line):
                directives.xfail = '*' in m.group(1) or True  # Simple: XFAIL if any
            elif m := CHECK_RE.match(line):
                directives.checks.append(m.group(1).strip())
            elif m := CHECK_NOT_RE.match(line):
                directives.check_nots.append(m.group(1).strip())
            elif m := EXPECTED_ERROR_RE.match(line):
                directives.expected_errors.append(m.group(1).strip())
    return directives

def generate_ninja(temp_dir: Path, directives: TestDirective, test_file: Path) -> Path:
    """Generate build.ninja for test in temp dir."""
    ninja_path = temp_dir / "build.ninja"
    src_name = test_file.stem

    # Copy source file to temp directory
    temp_src = temp_dir / test_file.name
    shutil.copy2(test_file, temp_src)

    cpp_out = temp_dir / f"{src_name}.cpp"
    exe_out = temp_dir / f"{src_name}.out"

    # Replace placeholders: %s = temp_src, %t = temp_dir, %cpp2c = TRANSPILER_CMD, %cxx = CXX_CMD
    run_cmds = []
    for cmd in directives.run_commands:
        cmd = cmd.replace('%s', str(temp_src))
        cmd = cmd.replace('%t', str(temp_dir))
        cmd = cmd.replace('%cpp2c', TRANSPILER_CMD)
        cmd = cmd.replace('%cxx', CXX_CMD)
        cmd = re.sub(r'\$cxxflags', CXX_FLAGS, cmd)
        run_cmds.append(cmd)

    # Assume first RUN is transpile if .cpp2, then compile/link
    content = f"""# Auto-generated Ninja for {test_file.name}

# Variables
cpp2c = {TRANSPILER_CMD}
cxx = {CXX_CMD}
cxxflags = {CXX_FLAGS}

rule transpile
  command = $cpp2c $in -o $out
  description = Transpiling $in

rule compile
  command = $cxx $cxxflags -c $in -o $out
  description = Compiling $in

rule link
  command = $cxx $cxxflags $in -o $out
  description = Linking $out

# Build: Assume transpile → compile → link → run (run handled post-ninja)
build {cpp_out}: transpile {temp_src}
build {exe_out}: link {cpp_out}

default {exe_out}
"""

    # For complex RUN, add custom rules if needed (future: parse multi-step)
    with open(ninja_path, 'w') as f:
        f.write(content)
    return ninja_path

def execute_build(temp_dir: Path) -> tuple[bool, str, str, int]:
    """Run ninja build, capture output/exit."""
    try:
        result = subprocess.run([NINJA_CMD], cwd=temp_dir, capture_output=True, text=True, timeout=30)
        return result.returncode == 0, result.stdout, result.stderr, result.returncode
    except subprocess.TimeoutExpired:
        return False, "", "Build timeout", -1

def execute_run(exe_path: Path, args: List[str] = []) -> tuple[int, str, str]:
    """Run executable, capture output/exit."""
    try:
        result = subprocess.run([str(exe_path)] + args, capture_output=True, text=True, timeout=10)
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return -1, "", "Run timeout"

def validate_output(stdout: str, stderr: str, directives: TestDirective, build_succeeded: bool) -> str:
    """Validate against CHECK/ERROR directives; return outcome."""
    if directives.xfail:
        if build_succeeded and all(re.search(c, stdout) for c in directives.checks):
            return "XPASS"  # Unexpected pass
        return "XFAIL"  # Expected fail

    # Expected error (compile fail)
    if directives.expected_errors and not build_succeeded:
        for err in directives.expected_errors:
            if re.search(err, stderr):
                return "PASS"
        return "FAIL"

    # Normal: Build success + checks
    if not build_succeeded:
        return "FAIL"
    for check in directives.checks:
        if not re.search(check, stdout):
            return "FAIL"
    for check_not in directives.check_nots:
        if re.search(check_not, stdout):
            return "FAIL"
    return "PASS"

def parse_lldb_stacktrace(lldb_output: str) -> Dict[str, Any]:
    """Parse LLDB output to extract stacktrace information."""
    frames = []
    lines = lldb_output.split('\n')
    current_frame = None

    for line in lines:
        line = line.strip()
        if line.startswith('* thread') or line.startswith('frame #'):
            # New frame
            if current_frame:
                frames.append(current_frame)

            # Parse frame info
            frame_match = re.search(r'frame #(\d+):.* at (.+):(\d+)', line)
            if frame_match:
                frame_idx = int(frame_match.group(1))
                file_info = frame_match.group(2)
                line_num = int(frame_match.group(3))

                current_frame = {
                    'index': frame_idx,
                    'function': 'unknown',
                    'file': file_info,
                    'line': line_num,
                    'local_vars': []
                }

                # Extract function name
                func_match = re.search(r'(\w+)\s*\(', line)
                if func_match:
                    current_frame['function'] = func_match.group(1)
            else:
                current_frame = {
                    'index': len(frames),
                    'function': 'unknown',
                    'file': 'unknown',
                    'line': 0,
                    'local_vars': []
                }

        elif current_frame and ('=' in line or line.startswith('(')):
            # Variable info
            var_match = re.search(r'\((\w+)\)\s*(\w+)\s*=\s*(.+)', line)
            if var_match:
                var_type = var_match.group(1)
                var_name = var_match.group(2)
                var_value = var_match.group(3)
                current_frame['local_vars'].append({
                    'name': var_name,
                    'value': var_value,
                    'type': var_type
                })

    if current_frame:
        frames.append(current_frame)

    return {
        'frames': frames,
        'total_frames': len(frames),
        'raw_output': lldb_output[:1000]  # Truncate for context
    }

def consult_lcel_agent(test_file: Path) -> Dict[str, Any]:
    """Consult LCEL agent for real AI analysis before running tests."""
    try:
        # Read the cpp2 file content
        with open(test_file, 'r') as f:
            content = f.read()

        # Use real LCEL analyzer
        analysis = lcel_analyzer.analyze_code(content, test_file)

        print(f"🤖 LCEL Analysis for {test_file.name} (Provider: {analysis.get('provider_used', 'fallback')}, LCEL: {analysis.get('lcel_used', False)}):")
        print(f"  Risk Score: {analysis['risk_score']:.2f} ({analysis['risk_level']})")
        print(f"  Complexity: {analysis['complexity_score']}")
        print(f"  Risk Factors: {analysis['risk_factors']}")
        print(f"  Concerns: {analysis['concerns']}")
        print(f"  Recommendations: {analysis['recommendations']}")
        if analysis['patterns_found']:
            print(f"  Patterns Found: {analysis['patterns_found']}")

        return analysis

    except Exception as e:
        print(f"❌ LCEL analysis error: {e}")
        return {
            "error": str(e),
            "file": str(test_file),
            "lcel_used": False,
            "risk_score": 0.5
        }

def trigger_debugger(test_file: Path, context: Dict[str, Any]):
    """On regression, run LLDB with breakpoints and show stacktrace immediately."""
    exe = context.get('exe_path')
    if exe and os.path.exists(exe):
        print(f"\n🔍 Starting debugger for {test_file.name}...")

        # Enhanced LLDB debugging with breakpoints at key locations
        lldb_commands = [
            f"target create \"{exe}\"",
            "breakpoint set -n main",  # Break at main
            "breakpoint set -n _start",  # Break at program start
            "run",  # Start execution
            "thread backtrace all",  # Show full stacktrace
            "frame variable",  # Show local variables
            "quit"  # Exit LLDB
        ]

        lldb_script_path = Path(exe).parent / "debug_script.lldb"
        with open(lldb_script_path, 'w') as f:
            f.write('\n'.join(lldb_commands))

        # Run LLDB with script
        print("Running LLDB with breakpoints...")
        lldb_cmd = ["lldb", "--source", str(lldb_script_path), "--batch"]
        lldb_out = subprocess.run(lldb_cmd, capture_output=True, text=True, cwd=Path(exe).parent)

        # Parse and display LLDB output immediately
        stacktrace = parse_lldb_stacktrace(lldb_out.stdout + lldb_out.stderr)
        context['lldb_stacktrace'] = stacktrace

        # Print immediate stacktrace for user
        print(f"\n🔍 DEBUGGER STACKTRACE for {test_file.name}:")
        if stacktrace.get('frames'):
            for frame in stacktrace['frames']:
                print(f"  Frame {frame['index']}: {frame['function']} at {frame['file']}:{frame['line']}")
                if frame.get('local_vars'):
                    print(f"    Locals: {frame['local_vars']}")
        else:
            print("  No stacktrace frames captured")
            print(f"  LLDB Output: {stacktrace.get('raw_output', 'No output')[:500]}...")

        print("Debugger session complete.\n")

    # Handoff to MCP (placeholder: print or call mcp_debugger)
    if "directives" in context and isinstance(context["directives"], TestDirective):
        context["directives"] = context["directives"].to_dict()
    print(f"REGRESSION: {test_file}. Context: {json.dumps(context, indent=2)}")
    # Future: from mcp_debug import MCPDebugger; MCPDebugger(context).run()

def run_regression_test(test_file: Path) -> Dict[str, Any]:
    """Run single test."""
    directives = parse_directives(test_file)

    # Consult LCEL agent before running tests
    print(f"🤖 Consulting LCEL agent for {test_file.name}...")
    lcel_analysis = consult_lcel_agent(test_file)

    with tempfile.TemporaryDirectory() as temp_dir_str:
        temp_dir = Path(temp_dir_str)
        ninja_path = generate_ninja(temp_dir, directives, test_file)

        build_ok, build_out, build_err, build_rc = execute_build(temp_dir)
        exe_path = temp_dir / f"{test_file.stem}.out"

        if not build_ok:
            outcome = validate_output("", build_err, directives, False)
            if outcome in ["FAIL", "XPASS"]:
                trigger_debugger(test_file, {
                    "directives": directives.to_dict(),
                    "build_err": build_err,
                    "lcel_analysis": lcel_analysis
                })
            return {
                "file": str(test_file),
                "outcome": outcome,
                "build": False,
                "lcel_analysis": lcel_analysis
            }

        run_rc, stdout, stderr = execute_run(exe_path)
        outcome = validate_output(stdout, stderr, directives, True)

        if outcome in ["FAIL", "XPASS"]:
            print(f"❌ Test FAILED for {test_file.name}")
            print(f"  Expected checks: {directives.checks}")
            print(f"  Actual stdout: {repr(stdout)}")
            print(f"  Actual stderr: {repr(stderr)}")
            print(f"  Return code: {run_rc}")
            trigger_debugger(test_file, {
                "directives": directives.to_dict(),
                "stdout": stdout, "stderr": stderr, "run_rc": run_rc,
                "exe_path": str(exe_path),
                "lcel_analysis": lcel_analysis
            })

        return {
            "file": str(test_file),
            "outcome": outcome,
            "build": True,
            "run_rc": run_rc,
            "lcel_analysis": lcel_analysis
        }

def main():
    parser = argparse.ArgumentParser(description="Cppfort Regression Harness")
    parser.add_argument("--dir", default="regression-tests", help="Test directory")
    parser.add_argument("--filter", help="Glob filter for tests")
    parser.add_argument("--repeat", type=int, default=1, help="Number of times to repeat the full regression suite (default: 1)")
    parser.add_argument("--retry", type=int, default=0, help="Number of retry attempts per failing test (default: 0)")
    parser.add_argument("files", nargs="*", help="Specific test files (for Ninja integration)")
    args = parser.parse_args()
    
    # Handle Ninja integration: specific files passed as arguments
    if args.files:
        test_files = [Path(f) for f in args.files]
    else:
        # Manual mode: directory-based discovery
        test_files = glob.glob(str(Path(args.dir) / "**" / "*.cpp2"), recursive=True)
        if args.filter:
            test_files = [f for f in test_files if args.filter in f]
        test_files = [Path(f) for f in test_files]
    
    # Outer repeat loop for full suite
    all_results = []
    for repeat_idx in range(args.repeat):
        if args.repeat > 1:
            print(f"\n=== Regression Run {repeat_idx + 1}/{args.repeat} ===")
        # Use same test_files for each repeat
        results = []
        for tf in test_files:
            attempt = 0
            while True:
                result = run_regression_test(tf)
                results.append(result)
                print(f"{result['outcome']}: {result['file']}")
                if result['outcome'] == 'PASS' or attempt >= args.retry:
                    break
                else:
                    attempt += 1
                    print(f"↻ Retry {attempt}/{args.retry} for {tf.name}")
        # Append this iteration's results to overall list
        all_results.extend(results)

        # Summary for this run
        passes = sum(1 for r in results if r['outcome'] == 'PASS')
        xpasses = sum(1 for r in results if r['outcome'] == 'XPASS')
        fails = sum(1 for r in results if r['outcome'] == 'FAIL')
        xfails = sum(1 for r in results if r['outcome'] == 'XFAIL')
        print(f"\nRun {repeat_idx + 1} Summary: PASS={passes}, XPASS={xpasses}, FAIL={fails}, XFAIL={xfails}")

    # Overall Summary
    total_pass = sum(1 for r in all_results if r['outcome'] == 'PASS')
    total_xpass = sum(1 for r in all_results if r['outcome'] == 'XPASS')
    total_fail = sum(1 for r in all_results if r['outcome'] == 'FAIL')
    total_xfail = sum(1 for r in all_results if r['outcome'] == 'XFAIL')
    print(f"\nOverall Summary: PASS={total_pass}, XPASS={total_xpass}, FAIL={total_fail}, XFAIL={total_xfail}")
    
    if total_fail or total_xpass:
        sys.exit(1)

if __name__ == "__main__":
    # Support repeat functionality: execute the suite multiple times if requested
    args_repeat = None
    # The main function now accepts repeat argument internally
    # We'll invoke main() directly; it handles repeat internally
    # To avoid double parsing of arguments, we simply call main()
    main()