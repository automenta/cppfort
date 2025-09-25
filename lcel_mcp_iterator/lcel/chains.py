"""LCEL chains for MCP iterator, with comprehensive agent registry for specialized Cpp2 agents."""

from langchain_core.runnables import RunnablePassthrough
from langchain_core.prompts import PromptTemplate, ChatPromptTemplate
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import StrOutputParser
from typing import Dict, Any, List
import sys
from pathlib import Path

# Import agents using absolute imports - fixed
import os
import openai_harmony as harmony
import subprocess
import importlib.util

def import_agent(agent_name: str):
    """Import agent dynamically to handle import issues."""
    agent_path = Path(__file__).parent.parent / "agents" / f"{agent_name}_agent.py"
    if agent_path.exists():
        spec = importlib.util.spec_from_file_location(f"{agent_name}_agent", agent_path)
        module = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(module)
            return getattr(module, f"{agent_name.title()}Agent")
        except Exception as e:
            print(f"Failed to import {agent_name}: {e}")
            return None
    return None

# Import trace schemas - simplified to avoid circular imports
from typing import Dict, Any as TraceUnit

# No mocks allowed - imports must work or fail clearly

class AgentRegistry:
    """Comprehensive registry for specialized Cpp2 analysis agents."""
    def __init__(self):
        self.agents: Dict[str, Any] = {}
        self.llm = ChatOpenAI(
            model="openai/gpt-oss-120b",
            openai_api_base="https://openrouter.ai/api/v1",
            openai_api_key=os.getenv("OPENROUTER_API_KEY"),
            temperature=0.1
        )
        self._register_agents()

    def _register_agents(self):
        """Register all specialized agents for comprehensive Cpp2 analysis."""
        agent_names = ['parser', 'emitter', 'regression', 'tokenizer', 'namespace',
                      'template', 'statement', 'type', 'syntax', 'integration',
                      'performance', 'security', 'validation']

        for name in agent_names:
            agent_class = import_agent(name)
            if agent_class:
                try:
                    self.agents[name] = agent_class()
                except Exception as e:
                    print(f"Failed to instantiate {name}: {e}")
                    raise RuntimeError(f"Agent {name} must work, no mocks allowed")

    def get_agent(self, agent_name: str) -> Any:
        """Get agent by name."""
        return self.agents.get(agent_name)

    def get_all_agents(self) -> List[str]:
        """Get list of all available agent names."""
        return list(self.agents.keys())

    async def sequence_agents(self, agent_sequence: List[str], trace: TraceUnit) -> Dict[str, Any]:
        """Sequence agents for a trace, collecting outputs with comprehensive analysis."""
        outputs = {}
        for agent_name in agent_sequence:
            agent = self.get_agent(agent_name)
            if agent:
                try:
                    if agent_name == 'parser':
                        outputs[agent_name] = await agent.diagnose_ast(trace)
                    elif agent_name == 'tokenizer':
                        outputs[agent_name] = await agent.analyze_tokens(trace)
                    elif agent_name == 'namespace':
                        outputs[agent_name] = await agent.analyze_namespace(trace)
                    elif agent_name == 'template':
                        outputs[agent_name] = await agent.analyze_templates(trace)
                    elif agent_name == 'statement':
                        outputs[agent_name] = await agent.analyze_statements(trace)
                    elif agent_name == 'type':
                        outputs[agent_name] = await agent.analyze_types(trace)
                    elif agent_name == 'syntax':
                        outputs[agent_name] = await agent.validate_syntax(trace)
                    elif agent_name == 'emitter':
                        outputs[agent_name] = await agent.analyze_emissions(trace)
                    elif agent_name == 'integration':
                        outputs[agent_name] = await agent.analyze_integration(trace)
                    elif agent_name == 'regression':
                        # Assume regression_id from metadata
                        reg_id = trace.metadata.get('regression_id', 'default')
                        outputs[agent_name] = await agent.generate_hypotheses(reg_id, trace)
                    elif agent_name == 'performance':
                        outputs[agent_name] = await agent.analyze_performance(trace)
                    elif agent_name == 'security':
                        outputs[agent_name] = await agent.analyze_security(trace)
                    elif agent_name == 'validation':
                        outputs[agent_name] = await agent.cross_validate(trace, outputs)
                except Exception as e:
                    outputs[f"{agent_name}_error"] = f"Agent failed: {str(e)}"
        return outputs

    def get_optimal_sequence(self, problem_type: str = "general") -> List[str]:
        """Get optimal agent sequence based on problem type."""
        sequences = {
            "parsing": ['tokenizer', 'parser', 'syntax', 'validation'],
            "emission": ['parser', 'emitter', 'template', 'integration', 'validation'],
            "regression": ['regression', 'parser', 'emitter', 'validation'],
            "namespace": ['namespace', 'parser', 'statement', 'validation'],
            "template": ['template', 'type', 'emitter', 'validation'],
            "statement": ['statement', 'parser', 'type', 'validation'],
            "performance": ['performance', 'parser', 'emitter', 'validation'],
            "security": ['security', 'parser', 'emitter', 'validation'],
            "comprehensive": ['tokenizer', 'parser', 'namespace', 'template', 'statement', 'type', 'syntax', 'emitter', 'integration', 'regression', 'performance', 'security', 'validation'],
            "general": ['parser', 'tokenizer', 'emitter', 'regression', 'validation']
        }
        return sequences.get(problem_type, sequences["general"])

# Basic LCEL chains for general use

# Meta-prompting registry extending AgentRegistry
class MetaPromptRegistry(AgentRegistry):
    """Registry with meta‑prompting capabilities for dynamic prompt generation."""
    def __init__(self):
        super().__init__()
        # Use the same LLM for meta‑prompting
        self.meta_llm = self.llm

    async def generate_optimal_prompt(self, task: str, context: dict, history: str = "") -> str:
        """Generate a context‑aware prompt using a meta‑prompt."""
        meta_prompt = ChatPromptTemplate.from_template(
                    '''Task: {task}
        Cpp2 Context: {context}
        Previous Results: {history}
        Generate the most effective prompt for this specific cpp2 debugging scenario.
        Consider: error patterns, AST structure, template complexity, namespace issues.
        '''
                )
        return await (meta_prompt | self.meta_llm | StrOutputParser()).ainvoke({
            "task": task,
            "context": context,
            "history": history,
        })
def create_build_analysis_chain(llm_model: str = "openai/gpt-oss-120b"):
    """Create chain for build analysis."""
    prompt = ChatPromptTemplate.from_template(
        "Analyze build output: {build_log}\nProvide strategy: {strategy_prompt}"
    )
    chain = (
        prompt
        | ChatOpenAI(
            model=llm_model,
            openai_api_base="https://openrouter.ai/api/v1",
            openai_api_key=os.getenv("OPENROUTER_API_KEY")
        )
        | StrOutputParser()
    )
    return chain

def create_conversation_chain(llm_model: str = "openai/gpt-oss-120b"):
    """Create conversation chain for LLM turns."""
    prompt = PromptTemplate(
        template="""Previous conversation: {history}
Current trace: {trace_summary}
Respond as {agent_role}: {user_input}""",
        input_variables=["history", "trace_summary", "agent_role", "user_input"]
    )
    chain = (
        {"history": RunnablePassthrough(), "trace_summary": RunnablePassthrough(), "agent_role": RunnablePassthrough(), "user_input": RunnablePassthrough()}
        | prompt
        | ChatOpenAI(
            model=llm_model,
            openai_api_base="https://openrouter.ai/api/v1",
            openai_api_key=os.getenv("OPENROUTER_API_KEY")
        )
        | StrOutputParser()
    )
    return chain

# Integration with registry
registry = MetaPromptRegistry()

# ----------------------------------------------------------------------
# Ninja Build Error Capture & LLM Analysis

import asyncio

async def analyze_ninja_build(build_dir: str, meta_registry: MetaPromptRegistry) -> str:
    """
    Run ``ninja`` in the specified ``build_dir`` and, on failure,
    feed the compiler error output to the meta‑prompting registry to obtain
    an LLM‑generated analysis.

    Returns a human‑readable string containing either the success message
    or the LLM analysis of the compile errors.
    """
    # Execute Ninja, capturing stdout/stderr
    proc = subprocess.run(
        ["ninja", "-C", build_dir],
        capture_output=True,
        text=True,
    )

    # If the build succeeded, simply report success
    if proc.returncode == 0:
        return "✅ Ninja build completed successfully."

    # Build failed – prepare context for meta‑prompting
    error_output = proc.stderr or proc.stdout
    task_desc = "Analyze Ninja compile errors and suggest remediation"
    context = {
        "build_directory": build_dir,
        "error_output": error_output,
    }

    # Generate a dynamic prompt using the MetaPromptRegistry
    dynamic_prompt = await meta_registry.generate_optimal_prompt(
        task=task_desc,
        context=context,
        history="",  # No prior history for this simple case
    )

    # Use the same LLM configuration as the rest of the system
    analysis_chain = (
        ChatPromptTemplate.from_template("{prompt}")
        | ChatOpenAI(
            model="openai/gpt-oss-120b",
            openai_api_base="https://openrouter.ai/api/v1",
            openai_api_key=os.getenv("OPENROUTER_API_KEY"),
            temperature=0.1,
        )
        | StrOutputParser()
    )

    # Invoke the chain with the generated prompt
    analysis = await analysis_chain.ainvoke({"prompt": dynamic_prompt})

    # Return the LLM's analysis prefixed with a clear marker
    return f"🚨 Ninja build failed. LLM analysis:\n\n{analysis}"


def run_ninja_and_analyze(build_dir: str) -> str:
    """
    Synchronous convenience wrapper around :func:`analyze_ninja_build`.

    Example:
        result = run_ninja_and_analyze("./build")
        print(result)
    """
    return asyncio.run(analyze_ninja_build(build_dir, registry))
# ----------------------------------------------------------------------
import subprocess
from typing import Optional

async def analyze_ninja_build(build_dir: str, meta_registry: MetaPromptRegistry) -> str:
    """
    Run ``ninja`` in the specified ``build_dir`` and, on failure,
    feed the compiler error output to the meta‑prompting registry to obtain
    an LLM‑generated analysis.

    Returns a human‑readable string containing either the success message
    or the LLM analysis of the compile errors.
    """
    # Execute Ninja, capturing stdout/stderr
    proc = subprocess.run(
        ["ninja", "-C", build_dir],
        capture_output=True,
        text=True,
    )

    # If the build succeeded, simply report success
    if proc.returncode == 0:
        return "✅ Ninja build completed successfully."

    # Build failed – prepare context for meta‑prompting
    error_output = proc.stderr or proc.stdout
    task_desc = "Analyze Ninja compile errors and suggest remediation"
    context = {
        "build_directory": build_dir,
        "error_output": error_output,
    }

    # Generate a dynamic prompt using the MetaPromptRegistry
    dynamic_prompt = await meta_registry.generate_optimal_prompt(
        task=task_desc,
        context=context,
        history="",  # No prior history for this simple case
    )

    # Use the same LLM configuration as the rest of the system
    analysis_chain = (
        ChatPromptTemplate.from_template("{prompt}")
        | ChatOpenAI(
            model="openai/gpt-oss-120b",
            openai_api_base="https://openrouter.ai/api/v1",
            openai_api_key=os.getenv("OPENROUTER_API_KEY"),
            temperature=0.1,
        )
        | StrOutputParser()
    )

    # Invoke the chain with the generated prompt
    analysis = await analysis_chain.ainvoke({"prompt": dynamic_prompt})

    # Return the LLM's analysis prefixed with a clear marker
    return f"🚨 Ninja build failed. LLM analysis:\n\n{analysis}"

async def cpp2_debug_chain(trace: TraceUnit, sequence: List[str] = None) -> Dict[str, Any]:
    """Chain for Cpp2 debugging using comprehensive agent sequence."""
    if sequence is None:
        sequence = registry.get_optimal_sequence("comprehensive")
    return await registry.sequence_agents(sequence, trace)

# ----------------------------------------------------------------------
# Harmony-based orchestration for dynamic agent selection
# ----------------------------------------------------------------------
from ..openai_harmony_shim import Pipeline, Context

async def harmony_cpp2_debug(trace: TraceUnit) -> Dict[str, Any]:
    """
    Dynamically select and run agents using Harmony based on a meta-prompt.

    Steps:
    1. Generate a meta-prompt that suggests an optimal agent sequence.
    2. Parse the returned comma-separated list of agent names.
    3. Build a Harmony ``Pipeline`` with the selected agents.
    4. Execute the pipeline in parallel, aggregating results into a Context.
    5. Return the aggregated Context as a plain dict.
    """
    # 1. Ask the meta-prompt registry for a suggested sequence
    meta_prompt = await registry.generate_optimal_prompt(
        task="Select agents for cpp2 debugging",
        context={"trace_summary": str(trace)},
    )
    # 2. Parse the response (expecting a comma‑separated list)
    selected_agents = [name.strip() for name in meta_prompt.split(",") if name.strip()]

    # 3. Resolve agent callables from the registry
    steps = []
    for name in selected_agents:
        agent = registry.get_agent(name)
        if agent and hasattr(agent, "run"):
            # Assume each agent implements an async ``run`` method accepting a Context
            steps.append(agent.run)
        elif agent:
            # Fallback: if the agent is callable directly (e.g., async function)
            steps.append(agent)

    if not steps:
        # Fallback to the default comprehensive sequence if meta‑prompt fails
        steps = [
            registry.get_agent(name).run
            for name in registry.get_optimal_sequence("comprehensive")
            if registry.get_agent(name) and hasattr(registry.get_agent(name), "run")
        ]

    # Build and execute the Harmony pipeline
    pipeline = Pipeline(steps=steps, parallel=True, retry_on_failure=True)
    result_context: Context = await pipeline.run(Context(trace=trace))

    # Return a plain dict for downstream consumption
    return dict(result_context)

# Example usage
if __name__ == "__main__":
    # Mock trace for testing
    from lcel_mcp_iterator.trace.collector import TraceCollector
    import asyncio
    
    async def test_integration():
        collector = TraceCollector("test")
        trace = await collector.create_trace_unit(
            "test_agent",
            TraceType.ANALYSIS,
            content="Test cpp2 debug",
            cpp2_tokens=[{"type": "ERROR", "value": "mismatch"}],
            cpp2_ast={"error": "namespace"}
        )
        outputs = cpp2_debug_chain(trace)
        print(outputs)
    
    asyncio.run(test_integration())