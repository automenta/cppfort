
# Harmony – A Force Multiplier for Agentic Workflows

## What is Harmony?

**Harmony** is a lightweight orchestration library designed to coordinate multiple autonomous agents (LLMs, tool‑driven workers, or custom Python functions) in a **cooperative, fault‑tolerant** manner.  
It provides:

| Feature | Benefit |
|---------|----------|
| **Parallel Execution** | Run many agents concurrently, maximizing CPU/GPU utilization. |
| **Dynamic Routing** | Decide at runtime which agent should handle a sub‑task based on context or confidence scores. |
| **Result Aggregation** | Merge outputs from heterogeneous agents into a single, coherent response. |
| **Retry & Fallback** | Automatic retries on failures and graceful fallback to a “human‑in‑the‑loop” agent. |
| **Stateful Coordination** | Share a mutable `Context` object across agents, enabling progressive refinement. |

These capabilities turn a collection of *individual* agents into a **collective intelligence** that can solve more complex problems than any single model could handle.

## Why Harmony is a Force Multiplier

1. **Scalability** – By parallelizing independent subtasks (e.g., parsing, validation, performance analysis), overall latency drops dramatically.
2. **Robustness** – If one agent fails, Harmony can automatically invoke a backup agent or a simpler heuristic, keeping the pipeline alive.
3. **Adaptivity** – Meta‑prompting (as added to `lcel_mcp_iterator`) can feed the **context** into Harmony, which then selects the optimal agent sequence on‑the‑fly.
4. **Composability** – Harmony’s `Pipeline` abstraction lets you plug‑in new agents without rewriting existing code, encouraging rapid experimentation.
5. **Observability** – Built‑in logging and tracing give you visibility into each agent’s decision, simplifying debugging and audit trails.

## Quick Start Example

```python
# harmony_example.py
from harmony import Pipeline, Context

# Define simple agents (could be LLM wrappers, tool calls, etc.)
async def parser_agent(ctx: Context):
    # ... parse AST ...
    ctx["parser"] = "parsed AST"
    return ctx

async def validation_agent(ctx: Context):
    # ... validate AST ...
    ctx["validation"] = "validation passed"
    return ctx

# Build a pipeline that runs both agents in parallel and aggregates results
pipeline = Pipeline(
    steps=[parser_agent, validation_agent],
    parallel=True,          # Run agents concurrently
    retry_on_failure=True, # Auto‑retry failed agents
)

# Execute the pipeline with an initial empty context
result = await pipeline.run(Context())
print(result)  # {'parser': 'parsed AST', 'validation': 'validation passed'}
```

## Integration with LCEL

The `MetaPromptRegistry` in `lcel_mcp_iterator/lcel/chains.py` already creates **dynamic prompts**. By feeding those prompts into a Harmony pipeline, you can:

- **Select** the most appropriate agent sequence based on the generated prompt.
- **Run** the chosen agents concurrently.
- **Collect** their outputs and feed them back into the LLM for a final, refined answer.

```python
# Inside lcel_mcp_iterator/lcel/chains.py
from harmony import Pipeline, Context

async def cpp2_debug_chain(trace, sequence=None):
    if sequence is None:
        # Use meta‑prompt to decide optimal sequence
        prompt = await registry.generate_optimal_prompt(
            task="Select agents for cpp2 debugging",
            context={"trace_summary": str(trace)},
        )
        # Assume the prompt returns a comma‑separated list of agent names
        sequence = prompt.split(",")

    # Build Harmony pipeline from the chosen agents
    steps = [registry.get_agent(name).run for name in sequence if registry.get_agent(name)]
    pipeline = Pipeline(steps=steps, parallel=True, retry_on_failure=True)
    return await pipeline.run(Context(trace=trace))
```

## Getting Started

```bash
pip install -r lcel_mcp_iterator/requirements.txt   # includes harmony>=0.1.0
```

Now you can import `harmony` anywhere in the project and start building **agentic orchestration pipelines** that are faster, more reliable, and easier to maintain.

---

*Harmony* turns a collection of agents into a **cohesive, self‑optimizing system**, amplifying the power of each individual component and delivering higher‑quality outcomes with less manual wiring.