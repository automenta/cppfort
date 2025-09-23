#!/usr/bin/env python3
"""
HuggingFace Model Discovery for Free LLMs
Automatically discover and cache available free models
"""

import json
import requests
import time
from typing import List, Dict, Any

class HFModelDiscovery:
    """Discover free models from HuggingFace and model providers"""

    def __init__(self):
        self.hf_api = "https://huggingface.co/api"
        self.openrouter_models_api = "https://openrouter.ai/api/v1/models"
        self.nvidia_catalog_api = "https://catalog.ngc.nvidia.com/api/v1/models"

        self.free_model_patterns = [
            ":free",
            "-free",
            "/free-",
            "community",
            "demo",
            "trial"
        ]

    def discover_openrouter_free_models(self) -> List[Dict[str, Any]]:
        """Discover all free models available on OpenRouter"""
        print("🔍 Discovering OpenRouter free models...", file=sys.stderr)

        try:
            # OpenRouter provides a models endpoint
            response = requests.get(self.openrouter_models_api, timeout=10)
            if response.status_code == 200:
                models_data = response.json()
                free_models = []

                for model in models_data.get("data", []):
                    model_id = model.get("id", "")
                    # Check if it's a free model
                    if any(pattern in model_id.lower() for pattern in self.free_model_patterns):
                        free_models.append({
                            "id": model_id,
                            "name": model.get("name", model_id),
                            "context_length": model.get("context_length", 4096),
                            "pricing": model.get("pricing", {}),
                            "provider": "openrouter"
                        })

                print(f"✅ Found {len(free_models)} free models on OpenRouter", file=sys.stderr)
                return free_models

        except Exception as e:
            print(f"⚠️ Failed to discover OpenRouter models: {e}", file=sys.stderr)

        return []

    def discover_hf_inference_models(self) -> List[Dict[str, Any]]:
        """Discover models available via HuggingFace Inference API"""
        print("🔍 Discovering HuggingFace Inference models...", file=sys.stderr)

        try:
            # Query HF for popular text-generation models
            response = requests.get(
                f"{self.hf_api}/models",
                params={
                    "filter": "text-generation",
                    "sort": "downloads",
                    "limit": 20,
                    "inference": "warm"  # Models with inference API ready
                },
                timeout=10
            )

            if response.status_code == 200:
                models = response.json()
                hf_models = []

                for model in models:
                    model_id = model.get("modelId", "")
                    # Filter for actually useful models
                    if any(keyword in model_id.lower() for keyword in ["llama", "mistral", "gpt", "falcon", "bloom", "opt"]):
                        hf_models.append({
                            "id": model_id,
                            "name": model.get("id", model_id),
                            "downloads": model.get("downloads", 0),
                            "likes": model.get("likes", 0),
                            "provider": "huggingface"
                        })

                print(f"✅ Found {len(hf_models)} inference-ready models on HuggingFace", file=sys.stderr)
                return hf_models

        except Exception as e:
            print(f"⚠️ Failed to discover HuggingFace models: {e}", file=sys.stderr)

        return []

    def generate_model_config(self, discovered_models: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate model configuration for warm_model_cache.py"""

        config = {}
        openrouter_key = "os.getenv('OPENROUTER_API_KEY', 'YOUR_KEY')"
        hf_key = "os.getenv('HF_API_KEY', 'YOUR_KEY')"

        for model in discovered_models:
            model_id = model["id"]
            safe_name = model_id.replace("/", "_").replace(":", "_").replace("-", "_")

            if model["provider"] == "openrouter":
                config[safe_name] = {
                    "endpoint": "https://openrouter.ai/api/v1/chat/completions",
                    "api_key": openrouter_key,
                    "model": model_id,
                    "status": "cold",
                    "context_length": model.get("context_length", 4096)
                }
            elif model["provider"] == "huggingface":
                config[safe_name] = {
                    "endpoint": f"https://api-inference.huggingface.co/models/{model_id}",
                    "api_key": hf_key,
                    "model": model_id,
                    "status": "cold",
                    "downloads": model.get("downloads", 0)
                }

        return config

    def save_discovered_models(self, models: List[Dict[str, Any]], filename: str = "build/discovered_models.json"):
        """Save discovered models to file"""

        ensure_dir("build")

        output = {
            "timestamp": time.time(),
            "total_models": len(models),
            "models": models,
            "config": self.generate_model_config(models)
        }

        with open(filename, "w") as f:
            json.dump(output, f, indent=2)

        print(f"💾 Saved {len(models)} models to {filename}", file=sys.stderr)

def ensure_dir(path: str):
    """Ensure directory exists"""
    import os
    os.makedirs(path, exist_ok=True)

def update_warm_model_cache():
    """Update warm_model_cache.py with discovered models"""

    discovery = HFModelDiscovery()

    # Discover models from all sources
    all_models = []

    openrouter_models = discovery.discover_openrouter_free_models()
    all_models.extend(openrouter_models)

    hf_models = discovery.discover_hf_inference_models()
    all_models.extend(hf_models)

    if all_models:
        discovery.save_discovered_models(all_models)

        print("\n📊 Model Discovery Summary:")
        print(f"   Total models found: {len(all_models)}")
        print(f"   OpenRouter free models: {len(openrouter_models)}")
        print(f"   HuggingFace models: {len(hf_models)}")

        # Show top models
        print("\n🌟 Top discovered models:")
        for model in all_models[:5]:
            print(f"   - {model['id']} ({model['provider']})")

        return True

    return False

if __name__ == "__main__":
    import sys

    if "--update" in sys.argv:
        # Update the warm_model_cache.py with discovered models
        if update_warm_model_cache():
            print("\n✅ Model discovery complete! Check build/discovered_models.json")
            print("Run: python3 warm_model_cache.py --from-discovery")
        else:
            print("\n❌ No models discovered")
            sys.exit(1)
    else:
        # Just discover and display
        discovery = HFModelDiscovery()

        print("🚀 Starting model discovery...")

        openrouter = discovery.discover_openrouter_free_models()
        hf = discovery.discover_hf_inference_models()

        total = len(openrouter) + len(hf)

        if total > 0:
            all_models = openrouter + hf
            discovery.save_discovered_models(all_models)
            print(f"\n✅ Discovered {total} models total")
        else:
            print("\n⚠️ No models discovered - check network/API access")