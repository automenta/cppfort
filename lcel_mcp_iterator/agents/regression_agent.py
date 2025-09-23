"""RegressionAgent for hypothesis generation from regression deltas in Cpp2 debugging."""

from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from langchain_openai import ChatOpenAI
from langchain_core.runnables import RunnablePassthrough, RunnableLambda
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
import json
import subprocess
import tempfile
import difflib
import os
from lcel_mcp_iterator.trace.schemas import TraceUnit, TraceType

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
    def __init__(self, llm_model: str = "grok-4-fast", regression_json_path: str = "build/regression_results.json", harness_script: str = "scripts/ci_test_harness.sh"):
        self.llm = ChatOpenAI(model=llm_model, temperature=0.2)
        self.parser = JsonOutputParser(pydantic_object=RegressionHypothesisList)
        self.regression_json_path = regression_json_path
        self.harness_script = harness_script
        
        prompt = PromptTemplate(
            template="""You are a Cpp2 Regression Expert. Generate hypotheses for fixing Stage1 transpiler regressions.

Context: Use regression_results.json deltas and trace evidence to hypothesize fixes. Focus on common issues: tokenizer parity, namespace parsing, template/macro decl, statement AST (VarDecl, ForLoop), runtime shims.

Regression Data:
- Delta JSON: {delta_json}
- Trace: {trace_data}

From the delta, identify failing tests and hypothesize cpp2 causes/fixes. Consider trace evidence:
- Tokens for lexer issues
- AST for parser problems
- Emissions for emitter bugs
- Merkle hashes for integrity

For each major delta, provide RegressionHypothesis with regression_id, delta_summary, hypothesized_cause, suggested_fix, affected_files, test_validation, confidence, evidence_sources.

Output list of hypotheses, prioritized by impact (high confidence first).

Issues: {format_instructions}""",
            input_variables=["delta_json", "trace_data"],
            partial_variables={"format_instructions": self.parser.get_format_instructions()}
        )
        
        self.chain = (
            {
                "delta_json": RunnablePassthrough(),
                "trace_data": RunnablePassthrough()
            }
            | prompt
            | self.llm
            | self.parser
        )

    async def generate_hypotheses(self, regression_id: str, trace: Optional[TraceUnit] = None) -> List[RegressionHypothesis]:
        """Generate hypotheses for a regression ID using trace evidence."""
        delta = self.load_regression_delta(regression_id)
        if not delta:
            return []
        
        trace_data = trace.model_dump() if trace else {}
        
        inputs = {
            "delta_json": json.dumps(delta),
            "trace_data": trace_data
        }
        
        try:
            hypotheses = await self.chain.ainvoke(inputs)
            # Prioritize by confidence
            hypotheses.sort(key=lambda h: h.confidence, reverse=True)
            return hypotheses[:3]  # Top 3
        except Exception as e:
            return []

    def load_regression_delta(self, regression_id: str) -> Dict[str, Any]:
        """Load specific regression delta from JSON."""
        try:
            with open(self.regression_json_path, 'r') as f:
                regressions = json.load(f)
            return next((d for d in regressions if d.get('id') == regression_id), {})
        except FileNotFoundError:
            # Mock for testing
            return {"id": regression_id, "delta": "mock delta", "failing_tests": ["test1", "test2"], "compile_status": "fail"}

    async def apply_hypothesis(self, hypothesis: RegressionHypothesis, base_dir: str = ".") -> Optional[str]:
        """Apply hypothesis fix and return temp dir path with changes."""
        if not hypothesis.affected_files or not hypothesis.suggested_fix:
            return None
        
        with tempfile.TemporaryDirectory(dir=base_dir) as temp_dir:
            # Copy relevant files to temp (simplified; in real, copy project)
            for file_path in hypothesis.affected_files:
                full_path = os.path.join(base_dir, file_path)
                if os.path.exists(full_path):
                    with open(full_path, 'r') as f:
                        original = f.read()
                    # Apply suggested fix (simple replace for demo; real would parse diff)
                    fixed = original.replace("old_code", hypothesis.suggested_fix)  # Simplified
                    temp_file = os.path.join(temp_dir, os.path.basename(file_path))
                    with open(temp_file, 'w') as f:
                        f.write(fixed)
            
            # Generate diff for record
            diff = self.generate_diff(hypothesis.affected_files[0], base_dir, temp_dir)
            return diff, temp_dir  # Return diff and temp dir for validation

    def generate_diff(self, file_path: str, base_dir: str, temp_dir: str) -> str:
        """Generate unified diff for a file."""
        original_path = os.path.join(base_dir, file_path)
        temp_path = os.path.join(temp_dir, os.path.basename(file_path))
        
        if not os.path.exists(original_path) or not os.path.exists(temp_path):
            return ""
        
        with open(original_path, 'r') as f:
            original_lines = f.readlines()
        with open(temp_path, 'r') as f:
            modified_lines = f.readlines()
        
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
        """Test top hypotheses with validation loop."""
        results = []
        for hyp in hypotheses:
            diff, temp_dir = await self.apply_hypothesis(hyp, base_dir)
            if temp_dir:
                validation = await self.validate_hypothesis(hyp, temp_dir)
                # Update trace with results
                trace.add_metadata("hypothesis_results", {
                    "hypothesis": hyp.model_dump(),
                    "diff": diff,
                    "validation": validation.model_dump()
                })
                results.append({
                    "hypothesis": hyp,
                    "diff": diff,
                    "validation": validation
                })
        return results

    def get_hypothesis_prompt(self) -> str:
        """Get the hypothesis prompt template."""
        return self.chain.prompt.template