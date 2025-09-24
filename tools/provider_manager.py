#!/usr/bin/env python3
"""Provider discovery and caching for multi-provider quota management.

Behavior:
- Discover providers from a repo `providers.json` if present, or from common env vars.
- Optionally scan git config or repo files to find provider hints.
- Cache discovered providers to `tools/provider_cache.json` with timestamps.
- Expose selection APIs that prefer providers with remaining quota.
- Record usage events (decrement quotas) and persist cache.

This is intended to be small and dependency-free for easy CI usage.
"""

import json
import os
import time
from pathlib import Path
from typing import Dict, Any, List, Optional

ROOT = Path(__file__).resolve().parent.parent
CACHE_PATH = Path(__file__).resolve().parent / "provider_cache.json"
PROVIDERS_FILE = ROOT / "providers.json"


class ProviderManager:
    def __init__(self):
        self.providers: Dict[str, Dict[str, Any]] = {}
        self._load_cache()

    def _load_cache(self):
        if CACHE_PATH.exists():
            try:
                with open(CACHE_PATH, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.providers = data.get("providers", {})
            except Exception:
                self.providers = {}

    def _save_cache(self):
        try:
            with open(CACHE_PATH, "w", encoding="utf-8") as f:
                json.dump({"updated": int(time.time()), "providers": self.providers}, f, indent=2)
        except Exception:
            pass

    def discover(self) -> List[str]:
        """Discover providers from `providers.json`, environment, and simple repo heuristics.

        Returns list of provider keys discovered.
        """
        discovered = set(self.providers.keys())

        # 1) Load providers.json if present
        if PROVIDERS_FILE.exists():
            try:
                with open(PROVIDERS_FILE, "r", encoding="utf-8") as f:
                    cfg = json.load(f)
                    for name, entry in cfg.get("providers", {}).items():
                        discovered.add(name)
                        # normalize into cache shape if missing
                        if name not in self.providers:
                            self.providers[name] = {
                                "name": name,
                                "type": entry.get("type", "unknown"),
                                "quota": entry.get("quota", None),
                                "meta": entry.get("meta", {}),
                                "last_seen": int(time.time())
                            }
            except Exception:
                pass

        # 2) Environment variables hints
        env_map = {
            "OPENAI_API_KEY": "openai",
            "AZURE_OPENAI_KEY": "azure_openai",
            "HUGGINGFACE_API_KEY": "huggingface",
            "XAI_API_KEY": "xai",
            "NVIDIA_API_KEY": "nvidia",
            "OPENROUTER_API_KEY": "openrouter",
            "GOOGLE_API_KEY": "gemini",
            "GEMINI_API_KEY": "gemini",
            "ANTHROPIC_API_KEY": "anthropic",
        }
        for env, name in env_map.items():
            if os.getenv(env):
                discovered.add(name)
                if name not in self.providers:
                    self.providers[name] = {
                        "name": name,
                        "type": name,
                        "quota": None,
                        "meta": {"source": "env", "env_var": env},
                        "last_seen": int(time.time())
                    }

        # 3) Simple git-repo scan for provider hints in files
        try:
            for p in ROOT.rglob("*.py"):
                # scan first 200 chars for common provider hints
                try:
                    s = p.read_text(encoding="utf-8")[:200]
                    if "OpenAI" in s or "openai" in s:
                        discovered.add("openai")
                        if "openai" not in self.providers:
                            self.providers["openai"] = {"name": "openai", "type": "openai", "quota": None, "meta": {"source": "code-scan", "path": str(p)}, "last_seen": int(time.time())}
                    if "azure.openai" in s or "azure_openai" in s:
                        discovered.add("azure_openai")
                        if "azure_openai" not in self.providers:
                            self.providers["azure_openai"] = {"name": "azure_openai", "type": "azure_openai", "quota": None, "meta": {"source": "code-scan", "path": str(p)}, "last_seen": int(time.time())}
                except Exception:
                    continue
        except Exception:
            pass

        # update timestamp and save
        for k in discovered:
            self.providers.setdefault(k, {"name": k, "type": k, "quota": None, "meta": {"discovered_at": int(time.time())}, "last_seen": int(time.time())})

        self._save_cache()
        return list(discovered)

    def list_providers(self) -> Dict[str, Dict[str, Any]]:
        return self.providers

    def select_provider(self, prefer: Optional[List[str]] = None) -> Optional[str]:
        """Select a provider based on quota and preference list.

        prefer: ordered list of provider names to prefer (falls back to any available)
        Returns provider key or None.
        """
        # build list of candidates
        candidates = list(self.providers.items())
        # sort by quota if present (descending), then last_seen
        def score(item):
            _, v = item
            q = v.get("quota")
            if q is None:
                q_score = 0
            else:
                try:
                    q_score = float(q)
                except Exception:
                    q_score = 0
            return (q_score, v.get("last_seen", 0))

        candidates.sort(key=score, reverse=True)

        # respect preference
        if prefer:
            for p in prefer:
                if p in self.providers:
                    return p

        if candidates:
            return candidates[0][0]
        return None

    def record_usage(self, provider_name: str, amount: float = 1.0) -> bool:
        """Record usage against provider quota (if tracked). Returns True if recorded."""
        if provider_name not in self.providers:
            return False
        entry = self.providers[provider_name]
        q = entry.get("quota")
        if q is None:
            # no quota tracked; update last_seen
            entry["last_seen"] = int(time.time())
            self._save_cache()
            return True
        try:
            nq = float(q) - float(amount)
            entry["quota"] = max(nq, 0.0)
            entry["last_seen"] = int(time.time())
            self._save_cache()
            return True
        except Exception:
            entry["last_seen"] = int(time.time())
            self._save_cache()
            return False


def cli_discover():
    pm = ProviderManager()
    found = pm.discover()
    print("Discovered providers:")
    for k, v in pm.list_providers().items():
        print(f" - {k}: quota={v.get('quota')} meta={v.get('meta')}")


if __name__ == '__main__':
    cli_discover()
