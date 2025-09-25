# =============================================================================
# openai_harmony_shim.py – Fallback shim for the openai_harmony package.
# The real openai_harmony 0.0.4 wheel does not expose the high‑level Pipeline
# and Context classes that the LCEL iterator expects.  This shim provides minimal
# stand‑in implementations so that the iterator can run without raising an
# ImportError.  When a newer openai_harmony version ships the real symbols,
# this shim can be removed.
# =============================================================================

from typing import Any, Dict, List

class Context(dict):
    """A lightweight placeholder for the Harmony Context.

    In the real library this would hold structured results from a Pipeline.
    Here we simply inherit from dict so callers can treat it like a mapping.
    """
    def __init__(self, **kwargs: Any):
        super().__init__(**kwargs)

class Pipeline:
    """A lightweight wrapper that uses the real LCEL agent registry.

    If the full openai‑harmony package is unavailable, we fall back to the
    built‑in agent registry (`lcel_mcp_iterator.lcel.chains.registry`) and
    execute the default “comprehensive” agent sequence.  This provides a
    visible, interactive agent run instead of a no‑op stub.
    """

    def __init__(self, steps: List[Any] = None, *_, **__):
        # Accept and ignore any unexpected positional or keyword arguments (e.g., 'parallel')
        # to stay compatible with the original openai_harmony Pipeline API.
        # If explicit steps are supplied we keep them; otherwise we load
        # the default comprehensive sequence from the registry.
        if steps is not None:
            self.steps = steps
        else:
            try:
                # Import the registry lazily to avoid circular imports.
                from .lcel.chains import registry
                # The registry knows how to resolve a named sequence.
                self.steps = [
                    registry.get_agent(name).run
                    for name in registry.get_optimal_sequence("comprehensive")
                    if registry.get_agent(name) is not None
                ]
            except Exception as e:
                # Fallback to an empty list if anything goes wrong.
                self.steps = []
                # Log the issue for debugging (printing is fine in the shim).
                print(f"[openai_harmony_shim] Failed to load registry: {e}")

    async def run(self, *args, **kwargs) -> Context:
        """
        Execute each registered agent step sequentially, aggregating their
        outputs into a single Context dictionary.
        """
        result = Context()
        for step in self.steps:
            # Each step is expected to be an async callable returning a dict‑like object.
            step_result = await step(*args, **kwargs)
            if isinstance(step_result, dict):
                result.update(step_result)
        return result

    # Compatibility API used by some Harmony codebases
    def __call__(self, *args, **kwargs):
        """Allow the Pipeline instance to be called directly as a shortcut."""
        return self.run(*args, **kwargs)