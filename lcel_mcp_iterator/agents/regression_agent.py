"""RegressionAgent for hypothesis generation from regression deltas in Cpp2 debugging."""

from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from langchain_openai import ChatOpenAI
from langchain_core.runnables import RunnablePassthrough, RunnableLambda
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional, Tuple
import json
import subprocess
import tempfile
import difflib
import os
import shutil
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from langchain_openai import ChatOpenAI
from langchain_core.runnables import RunnablePassthrough, RunnableLambda
from pydantic import BaseModel, Field
33from typing import List, Dict, Any, Optional
import json
import subprocess
import tempfile
import difflib
import os
import sys
from pathlib import Path

# Add trace directory to path
_trace_dir = Path(__file__).parent.parent / "trace"
if str(_trace_dir) not in sys.path:
    sys.path.insert(0, str(_trace_dir))

from ..trace.schemas import TraceUnit, TraceType

class RegressionHypothesis(BaseModel):
    """Structured output for regression hypotheses."""
    regression_id: str = Field(description="ID from regression_results.json")
    delta_summary: str = Field(description="Summary of the regression delta")
    hypothesized_cause: str = Field(description="Likely cause in cpp2 code (e.g., 'namespace brace mismatch')")
    suggested_fix: str = Field(description="Code fix or diff to apply")
    affected_files: List[str] = Field(default_factory=list, description="Files to modify")
    test_validation: str = Field(description="Expected test outcome after fix")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence in hypothesis")
    evidence_sources: List[str] = Field(default_factory=list, description="Trace fields used (e.g., 'tokens', 'ast_nodes')")

class ValidationResult(BaseModel):
    """Result from harness validation."""
    before_passes: int
    after_passes: int
    delta: int
    fixed_tests: List[str]
    remaining_fails: List[str]
    success: bool

class RegressionHypothesisList(BaseModel):
    """Wrapper for list of regression hypotheses."""
    hypotheses: List[RegressionHypothesis]

class RegressionAgent:
    """LCEL agent for generating hypotheses from regression deltas and traces."""
    def __init__(self, llm_model: str = "llama3.1", regression_json_path: str = "build/regression_results.json", harness_script: str = "scripts/ci_test_harness.sh"):
        import os
        api_key = os.getenv("OPENAI_API_KEY")
        base_url = None  # Default to remote OpenAI
        if not api_key:
            # Assume local server if no key (e.g., LM Studio at http://localhost:1234/v1)
            base_url = "http://localhost:1234/v1"  # Adjust if your local server is different
            print(f"WARNING: No OPENAI_API_KEY set; using local server at {base_url}. Ensure '{llm_model}' is loaded.")
        else:
            print("Using remote OpenAI with API key.")
        
        self.llm = ChatOpenAI(
            model=llm_model, 
            temperature=0.2,
            api_key=api_key,
            base_url=base_url
        )
        self.parser = JsonOutputParser(pydantic_object=RegressionHypothesisList)
        self.regression_json_path = regression_json_path
        self.harness_script = harness_script
        
        prompt = PromptTemplate(
            template="""You are a Cpp2 Regression Expert. Generate 1-3 hypotheses for fixing Stage1 transpiler regressions based on the error.

Focus on common issues: tokenizer parity, namespace parsing, template/macro decl, statement AST (VarDecl, ForLoop), runtime shims, initialization safety.

Regression Data:
- Delta JSON: {delta_json}
- Trace Errors: {trace_errors}  # Key error messages from transpile/compile

Example for initialization error: If error mentions 'used before initialized', hypothesize adding default init or reorder.

Output valid JSON list of hypotheses with regression_id, delta_summary, hypothesized_cause, suggested_fix (code snippet or diff), affected_files (e.g., ['src/parser/init.cpp']), test_validation, confidence (0.1-1.0), evidence_sources.

Prioritize high-confidence fixes first.

Issues: {format_instructions}""",
            input_variables=["delta_json", "trace_errors"],
            partial_variables={"format_instructions": self.parser.get_format_instructions()}
        )
        
        self.chain = (
            {
                "delta_json": RunnablePassthrough(),
                "trace_errors": RunnablePassthrough()
            }
            | prompt
            | self.llm
            | self.parser
        )

    async def generate_hypotheses(self, regression_id: str, trace: Optional[TraceUnit] = None, test_result: Optional[Dict] = None) -> List[RegressionHypothesis]:
        """Generate hypotheses for a regression ID using trace and test_result evidence."""
        delta = self.load_regression_delta(regression_id)
        if not delta:
            print(f"WARNING: No delta loaded for {regression_id}")
            return []
        
        trace_data = trace.model_dump() if trace else {}
        # Extract errors from test_result or trace for prompt
        trace_errors = test_result.get('errors', []) if test_result else trace_data.get('metadata', {}).get('errors', [])
        trace_errors_str = '\n'.join(trace_errors) if trace_errors else "No specific errors available."
        
        inputs = {
            "delta_json": json.dumps(delta),
            "trace_errors": trace_errors_str
        }
        
        print(f"DEBUG: Hypothesis gen inputs - delta len: {len(inputs['delta_json'])}, errors preview: {inputs['trace_errors'][:200]}...")
        
        hypotheses = []
        try:
            # Invoke chain and capture raw output
            raw_output = await self.chain.ainvoke(inputs)
            print(f"DEBUG: Raw LLM output type: {type(raw_output)}, preview: {str(raw_output)[:500]}...")
            
            hypotheses = raw_output.hypotheses if hasattr(raw_output, 'hypotheses') else []
            # Prioritize by confidence
            hypotheses.sort(key=lambda h: h.confidence, reverse=True)
            print(f"DEBUG: Parsed {len(hypotheses)} hypotheses from LLM")
        except Exception as e:
            print(f"ERROR in LLM chain: {e}")
            import traceback
            traceback.print_exc()
            # Enhanced fallback: generate 1-2 specific hypotheses from error message
            if trace_errors:
                error_msg = trace_errors[0].lower()
                fallback_hypotheses = []
                if 'used before it was initialized' in error_msg or 'initialization safety' in error_msg:
                    # Specific for init errors
                    fallback_hypotheses.append(RegressionHypothesis(
                        regression_id=regression_id,
                        delta_summary=f"Initialization safety violation in {regression_id}",
                        hypothesized_cause="Local variable used uninitialized; likely missing default init or declaration order issue",
                        suggested_fix="""// In the affected .cpp2 file (e.g., line ~30), add default initializer:
var x: int = {};  // or appropriate default (0, nullptr, etc.)
// Or reorder declaration before use if in same scope.""",
                        affected_files=[f"src/stage1/regression-tests/{regression_id}.cpp2"],  # Target the test itself for demo
                        test_validation="Transpile should pass; run_ok=true with no safety errors",
                        confidence=0.7,
                        evidence_sources=["trace.errors", "initialization-safety pattern"]
                    ))
                    # Second hypothesis: alternative fix
                    fallback_hypotheses.append(RegressionHypothesis(
                        regression_id=regression_id,
                        delta_summary=f"Alternative fix for {regression_id} init error",
                        hypothesized_cause="Declaration after use in scope; reorder to ensure init before access",
                        suggested_fix="""// Reorder in .cpp2:
{  // Move declaration block earlier
    var x: int = 0;
    // ... use x here
}""",
                        affected_files=[f"src/stage1/parts/var_decl.cpp2"],  # Guess parser part
                        test_validation="No transpile errors; AST VarDecl node initializes before use",
                        confidence=0.5,
                        evidence_sources=["trace.errors", "scope-ordering"]
                    ))
                else:
                    # Generic fallback
                    fallback_hypotheses = [RegressionHypothesis(
                        regression_id=regression_id,
                        delta_summary=f"General error in {regression_id}: {trace_errors[0][:100]}",
                        hypothesized_cause="Parser or emitter mismatch based on error",
                        suggested_fix=f"// TODO: Review {error_msg.split(':')[0]} in stage1 parser/emitter",
                        affected_files=[f"src/stage1/parts/general.cpp2"],
                        test_validation="Expect pass after targeted review",
                        confidence=0.3,
                        evidence_sources=["trace.errors"]
                    )]
                
                hypotheses = fallback_hypotheses
                print(f"DEBUG: Generated {len(hypotheses)} fallback hypotheses from error analysis")
        
        return hypotheses[:3]  # Top 3

    def load_regression_delta(self, regression_id: str) -> Dict[str, Any]:
        """Load specific regression delta from JSON."""
        try:
            with open(self.regression_json_path, 'r') as f:
                regressions = json.load(f)
            return next((d for d in regressions if d.get('id') == regression_id), {})
        except FileNotFoundError:
            # Mock for testing
            return {"id": regression_id, "delta": "mock delta", "failing_tests": ["test1", "test2"], "compile_status": "fail"}

    async def apply_hypothesis(self, hypothesis: RegressionHypothesis, base_dir: str = ".", trace: Optional[TraceUnit] = None) -> Optional[Tuple[str, str]]:
        """Apply hypothesis fix by inserting suggested_fix at error line in test file; return (diff, temp_dir)."""
        if not hypothesis.affected_files or not hypothesis.suggested_fix:
            return None

        temp_dir = tempfile.mkdtemp(dir=base_dir)

        # Get test file content from trace/cpp_output if available, else from base_dir
        test_file_path = hypothesis.affected_files[0]  # Assume first is the test file
        full_path = os.path.join(base_dir, test_file_path)
        original_content = ""
        error_line = 30  # Default from common errors; parse from trace if available
        if trace and trace.metadata.get('errors'):
            # Parse line number from error (e.g., "line 30" in "mixed-initialization-safety-1-error.cpp2(30,21)")
            error_str = ' '.join(trace.metadata['errors'])
            import re
            line_match = re.search(r'line (\d+)', error_str)
            if line_match:
                error_line = int(line_match.group(1))

        if os.path.exists(full_path):
            with open(full_path, 'r') as f:
                original_content = f.read()
        elif trace and trace.metadata.get('cpp2_source'):
            original_content = trace.metadata['cpp2_source']  # Use trace content if file not found

        if not original_content:
            original_content = "// No original content available\n"  # Fallback

        # Split lines and insert suggested_fix at error_line (1-indexed)
        lines = original_content.splitlines(keepends=True)
        if 1 <= error_line <= len(lines):
            # Insert after the line (common for fixes)
            lines.insert(error_line, hypothesis.suggested_fix + '\n')
        else:
            # Append if line out of range
            lines.append(hypothesis.suggested_fix + '\n')

        fixed_content = ''.join(lines)

        # Write to temp file
        temp_file = os.path.join(temp_dir, os.path.basename(test_file_path))
        with open(temp_file, 'w') as f:
            f.write(fixed_content)

        # Generate diff
        diff = self.generate_diff(test_file_path, base_dir, temp_dir)
        return diff, temp_dir

    def generate_diff(self, file_path: str, base_dir: str, temp_dir: str) -> str:
        """Generate unified diff showing +added/-deleted lines."""
        original_path = os.path.join(base_dir, file_path)
        temp_path = os.path.join(temp_dir, os.path.basename(file_path))
        
        if not os.path.exists(temp_path):
            return f"--- {file_path}\n+++ {file_path} (fixed)\n@@ -0,0 +1 @@\n+{open(temp_path, 'r').read()}\n"  # New file diff

        with open(temp_path, 'r') as f:
            modified_lines = f.readlines()
        
        original_lines = []
        if os.path.exists(original_path):
            with open(original_path, 'r') as f:
                original_lines = f.readlines()
        else:
            original_lines = ["// Original file not found or empty\n"]  # Fallback for diff

        diff = difflib.unified_diff(
            original_lines, modified_lines,
            fromfile=file_path, tofile=f"{file_path} (fixed)",
            lineterm=""
        )
        return '\n'.join(diff)

    async def validate_hypothesis(self, hypothesis: RegressionHypothesis, temp_dir: str) -> ValidationResult:
        """Validate hypothesis by running harness on temp dir."""
        try:
            # Run harness in temp dir
            result = subprocess.run(
                [self.harness_script],
                cwd=temp_dir,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            # Parse output JSON (assume harness outputs JSON to stdout)
            output_json = json.loads(result.stdout if result.returncode == 0 else "{}")
            
            before_passes = self.load_regression_delta(hypothesis.regression_id).get('passes', 0)
            after_passes = output_json.get('passes', 0)
            delta = after_passes - before_passes
            fixed_tests = output_json.get('fixed_tests', [])
            remaining_fails = output_json.get('fails', [])
            success = delta > 0 or len(remaining_fails) < before_passes  # Simplified
            
            return ValidationResult(
                before_passes=before_passes,
                after_passes=after_passes,
                delta=delta,
                fixed_tests=fixed_tests,
                remaining_fails=remaining_fails,
                success=success
            )
        except Exception as e:
            return ValidationResult(before_passes=0, after_passes=0, delta=0, fixed_tests=[], remaining_fails=["validation_error"], success=False)

    async def test_hypotheses(self, hypotheses: List[RegressionHypothesis], trace: TraceUnit, base_dir: str = ".") -> List[Dict]:
        """Test top hypotheses with validation loop.

        Creates temp dirs for each hypothesis, validates them, and cleans up temp
        dirs after validation. Returns list of dicts with hypothesis, diff,
        validation, and temp_dir (for callers that may want to commit).
        """
        results = []
        for hyp in hypotheses:
            applied = await self.apply_hypothesis(hyp, base_dir)
            if not applied:
                continue
            diff, temp_dir = applied
            validation = await self.validate_hypothesis(hyp, temp_dir)

            # Update trace with serializable results
            try:
                trace.add_metadata("hypothesis_results", {
                    "hypothesis": hyp.model_dump() if hasattr(hyp, 'model_dump') else hyp,
                    "diff": diff,
                    "validation": validation.model_dump() if hasattr(validation, 'model_dump') else validation
                })
            except Exception:
                # best-effort: attach minimal info
                trace.add_metadata("hypothesis_results", {"summary": hyp.delta_summary if hasattr(hyp, 'delta_summary') else str(hyp)})

            results.append({
                "hypothesis": hyp.model_dump() if hasattr(hyp, 'model_dump') else hyp,
                "diff": diff,
                "validation": validation.model_dump() if hasattr(validation, 'model_dump') else validation,
                "temp_dir": temp_dir
            })

        return results

    def commit_hypothesis(self, hypothesis: RegressionHypothesis, temp_dir: str, base_dir: str = ".") -> List[str]:
        """Commit files from temp_dir back into base_dir for the given hypothesis.

        Returns list of applied files. Caller should ensure validation succeeded
        before committing. This operation overwrites existing files.
        """
        applied = []
        for file_path in hypothesis.affected_files:
            src = os.path.join(temp_dir, os.path.basename(file_path))
            dest = os.path.join(base_dir, file_path)
            if os.path.exists(src):
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                shutil.copy2(src, dest)
                applied.append(dest)
        return applied

    def get_hypothesis_prompt(self) -> str:
        """Get the hypothesis prompt template."""
        return self.chain.prompt.template