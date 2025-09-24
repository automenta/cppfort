"""BMAD LCEL Agents - production-focused LCEL agent wrappers.

This module selects an LLM provider using `tools.provider_manager.ProviderManager`,
constructs a LangChain `ChatOpenAI` client (for OpenAI provider) and exposes a
small `BMADLCELAgent` class that records provider usage after each call.

Design goals:
- Fail-fast in production: require real provider keys or a configured providers.json
- Use `ProviderManager` to select provider and record usage
- Keep the call surface small and defensive to work across LangChain versions
"""
from __future__ import annotations

import os
import time
import math
from typing import Optional

try:
    # LangChain runtime pieces (production dependencies)
    from langchain_core.messages import HumanMessage, AIMessage
    from langchain_core.output_parsers import StrOutputParser
    from langchain_core.prompts import ChatPromptTemplate
    # Chat client - prefer langchain_openai or langchain.chat_models depending on env
    try:
        from langchain_openai import ChatOpenAI
    except Exception:
        try:
            # sometimes installed as part of langchain.chat_models
            from langchain.chat_models import ChatOpenAI
        except Exception:
            ChatOpenAI = None
except Exception as e:  # pragma: no cover - production import failures should be surfaced
    raise ImportError(
        "LangChain dependencies are required for production LCEL agents.\n"
        "Install with: pip install 'langchain_core' 'langchain-openai'\n"
        f"(inner error: {e})"
    )

try:
    # Provider manager (our discovery + cache layer)
    from tools.provider_manager import ProviderManager
except Exception:
    ProviderManager = None


class BMADLCELAgent:
    """Lightweight LCEL agent wrapper that selects a provider and records usage.

    Behavior:
    - Uses ProviderManager (if available) to discover/select providers.
    - For provider 'openai' requires `OPENAI_API_KEY` env var.
    - Constructs a ChatOpenAI client and exposes `chat()`.
    - After each call, records usage (approx tokens -> units) via ProviderManager.record_usage().
    """

    def __init__(self, name: str = "bmad-agent", prefer: Optional[list[str]] = None, *, model: str = "gpt-4", temperature: float = 0.1):
        self.name = name
        self.model = model
        self.temperature = temperature
        self.provider_name: Optional[str] = None
        self.provider_manager = None
        self.llm = None

        # Discover providers if ProviderManager available
        if ProviderManager is not None:
            self.provider_manager = ProviderManager()
            try:
                self.provider_manager.discover()
            except Exception:
                # discovery is best-effort; continue to env fallback
                pass

        # Select provider (prefer list if provided)
        selected = None
        if self.provider_manager is not None:
            try:
                selected = self.provider_manager.select_provider(prefer=prefer)
            except Exception:
                selected = None

        # If provider selected, ensure api key exists (or fallback to env)
        api_key = None
        if selected:
            self.provider_name = selected.get("name") if isinstance(selected, dict) else selected
            if isinstance(selected, dict) and selected.get("meta"):
                api_key = selected.get("meta", {}).get("api_key") or selected.get("api_key")

        # Env fallback for OpenAI
        if not api_key and os.getenv("OPENAI_API_KEY"):
            api_key = os.getenv("OPENAI_API_KEY")
            self.provider_name = self.provider_name or "openai"

        # If provider determined and client is ChatOpenAI available, create client
        if self.provider_name in ("openai", None):
            if ChatOpenAI is None:
                raise ImportError("ChatOpenAI client not available; install 'langchain-openai' for OpenAI provider")
            if not api_key:
                # Production requirement: OpenAI key required
                raise EnvironmentError("OPENAI_API_KEY environment variable is required for production runs.\n"
                                       "Set it with: export OPENAI_API_KEY=your_key_here")

            # Construct ChatOpenAI: many LangChain wrappers accept openai_api_key kwarg
            try:
                self.llm = ChatOpenAI(model=self.model, temperature=self.temperature, openai_api_key=api_key)
            except TypeError:
                # fallback if param name differs or ChatOpenAI reads env var
                self.llm = ChatOpenAI(model=self.model, temperature=self.temperature)

            # persist api_key in provider_manager cache if available
            if self.provider_manager is not None and self.provider_name:
                try:
                    self.provider_manager.record_provider_api_key(self.provider_name, api_key)
                except Exception:
                    pass
        else:
            # For unrecognized provider types, be explicit: production expects OpenAI for now
            raise EnvironmentError(f"Unsupported provider selected: {self.provider_name}.\n"
                                   "Currently only 'openai' provider is supported for production builds.")

    def chat(self, message: str) -> str:
        """Send a message to the configured LLM and return the textual response.

        Also records approximate usage via ProviderManager when available.
        """
        if self.llm is None:
            raise RuntimeError("LLM client not initialized")

        # Build a HumanMessage and call the llm. Use different call semantics defensively.
        human = HumanMessage(content=message)

        # Depending on LangChain version, client call signatures vary. Try a couple.
        response_text = None
        try:
            # preferred: generate with messages
            gen = self.llm.generate([human])
            # Try to extract text from generations
            try:
                response_text = gen.generations[0][0].text
            except Exception:
                # alternate location
                response_text = str(gen)
        except Exception:
            try:
                # fallback: direct call -> returns BaseOutput or string
                out = self.llm([human])
                # different versions return list/dict
                if isinstance(out, list) and out:
                    response_text = getattr(out[0], "text", str(out[0]))
                elif hasattr(out, "generations"):
                    response_text = out.generations[0][0].text
                else:
                    response_text = str(out)
            except Exception as e:  # pragma: no cover - runtime behavior depends on environment
                raise RuntimeError(f"LLM invocation failed: {e}")

        # Record approximate usage: naive tokens estimate -> units
        if self.provider_manager is not None and self.provider_name:
            try:
                # simple token estimate: 1 token ≈ 4 characters (rough). Units = tokens/1000 * cost factor
                tokens = max(1, math.ceil(len(response_text) / 4)) if response_text else 1
                units = max(1.0, tokens / 1000.0)
                # persist recorded usage (best-effort)
                self.provider_manager.record_usage(self.provider_name, units)
            except Exception:
                # don't fail call just because usage recording failed
                pass

        return response_text


class BMADLCELOrchestrator:
    """Simple orchestrator to manage multiple BMAD LCEL agents."""

    def __init__(self, agent_names: Optional[list[str]] = None):
        self.agents = []
        names = agent_names or ["analyst", "architect", "dev", "qa"]
        for n in names:
            try:
                self.agents.append(BMADLCELAgent(name=n))
            except Exception:
                # if any agent fails to initialize, skip it (caller can decide)
                pass

    def run_round(self, prompt: str) -> dict:
        """Run a single round of messages through all available agents and collect replies."""
        results = {}
        for a in self.agents:
            try:
                results[a.name] = a.chat(prompt)
            except Exception as e:
                results[a.name] = f"ERROR: {e}"
        return results


if __name__ == "__main__":
    # Quick smoke test when run as script - enforces production key presence
    if not os.getenv("OPENAI_API_KEY"):
        raise EnvironmentError(
            "OPENAI_API_KEY environment variable is required for production runs.\n"
            "Set it with: export OPENAI_API_KEY=your_key_here"
        )

    agent = BMADLCELAgent(name="cli-agent")
    print(agent.chat("Hello from BMAD LCEL agent"))
