#!/usr/bin/env python3
"""
Warm up model cache on launch
Preload LLM connections to avoid cold start timeouts
"""

import json
import requests
import time
import sys
import os
from concurrent.futures import ThreadPoolExecutor, as_completed

class ModelCacheWarmer:
    """Preload and cache model connections"""

    def __init__(self):
        # Get API keys from environment
        openrouter_key = os.getenv("OPENROUTER_API_KEY", "YOUR_OPENROUTER_KEY")
        nvidia_key = os.getenv("NVIDIA_API_KEY", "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")
        gemini_key = os.getenv("GEMINI_API_KEY", "YOUR_GEMINI_KEY")

        self.models = {
            # Premium Free Models - Your Requested Ones
            "grok_4_fast_free": {
                "endpoint": "https://openrouter.ai/api/v1/chat/completions",
                "api_key": openrouter_key,
                "model": "x-ai/grok-4-fast:free",  # Latest Grok free
                "status": "cold"
            },
            "deepseek_v3_1_free": {
                "endpoint": "https://openrouter.ai/api/v1/chat/completions",
                "api_key": openrouter_key,
                "model": "deepseek/deepseek-chat-v3.1:free",  # DeepSeek v3.1 free
                "status": "cold"
            },
            "openai_120b_free": {
                "endpoint": "https://openrouter.ai/api/v1/chat/completions",
                "api_key": openrouter_key,
                "model": "openai/gpt-oss-120b:free",  # OpenAI 120B free model
                "status": "cold"
            },
            "kimi_k2_free": {
                "endpoint": "https://openrouter.ai/api/v1/chat/completions",
                "api_key": openrouter_key,
                "model": "moonshotai/kimi-k2:free",  # Kimi K2 free
                "status": "cold"
            },
            "kimi_dev_72b_free": {
                "endpoint": "https://openrouter.ai/api/v1/chat/completions",
                "api_key": openrouter_key,
                "model": "moonshotai/kimi-dev-72b:free",  # Kimi Dev 72B free
                "status": "cold"
            },
            # DeepSeek R1 variants (newest reasoning models)
            "deepseek_r1_free": {
                "endpoint": "https://openrouter.ai/api/v1/chat/completions",
                "api_key": openrouter_key,
                "model": "deepseek/deepseek-r1:free",  # DeepSeek R1 reasoning
                "status": "cold"
            },
            # NVIDIA Distributed Models (separate quotas - can use in parallel!)
            "deepseek_v3_1_nvidia": {
                "endpoint": "https://integrate.api.nvidia.com/v1/chat/completions",
                "api_key": nvidia_key,
                "model": "deepseek/deepseek-chat-v3.1",  # DeepSeek v3.1 on NVIDIA
                "status": "cold"
            },
            "kimi_nvidia_free": {
                "endpoint": "https://integrate.api.nvidia.com/v1/chat/completions",
                "api_key": nvidia_key,
                "model": "moonshotai/kimi-k2-instruct-0905",  # Kimi on NVIDIA
                "status": "cold"
            },
            "qwen3_max_nvidia": {
                "endpoint": "https://integrate.api.nvidia.com/v1/chat/completions",
                "api_key": nvidia_key,
                "model": "alibaba/qwen3-max",  # Qwen3 Max on NVIDIA
                "status": "cold"
            },
            "llama_3_1_nvidia_free": {
                "endpoint": "https://integrate.api.nvidia.com/v1/chat/completions",
                "api_key": nvidia_key,
                "model": "meta/llama-3.1-8b-instruct",  # Llama 3.1 on NVIDIA
                "status": "cold"
            },
            # Additional Qwen3 on OpenRouter
            "qwen3_max_openrouter": {
                "endpoint": "https://openrouter.ai/api/v1/chat/completions",
                "api_key": openrouter_key,
                "model": "qwen/qwen-3-max:free",  # Qwen3 Max free on OpenRouter
                "status": "cold"
            },
            # Gemini 2.5 - Latest with massive context, use credits strategically
            "gemini_2_5_flash": {
                "endpoint": "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent",
                "api_key": gemini_key,
                "model": "gemini-2.5-flash",  # Fast, cheaper, 1M context
                "status": "cold",
                "context_limit": 1048576,  # 1M tokens
                "cost_tier": "low",
                "use_case": "routine analysis, quick debugging"
            },
            "gemini_2_5_pro": {
                "endpoint": "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-pro:generateContent",
                "api_key": gemini_key,
                "model": "gemini-2.5-pro",  # Premium, 2M context, best reasoning
                "status": "cold",
                "context_limit": 2097152,  # 2M tokens
                "cost_tier": "high",
                "use_case": "complex analysis, critical failures, massive logs"
            },
            # GLM Latest Large Models - Zhipu AI
            "glm_4_5_air_free": {
                "endpoint": "https://openrouter.ai/api/v1/chat/completions",
                "api_key": openrouter_key,
                "model": "z-ai/glm-4.5-air:free",  # GLM-4.5 Air free
                "status": "cold"
            },
            "glm_4_flash_free": {
                "endpoint": "https://openrouter.ai/api/v1/chat/completions",
                "api_key": openrouter_key,
                "model": "zhipuai/glm-4-flash:free",  # GLM-4 Flash free
                "status": "cold"
            },
            "glm_4_plus_free": {
                "endpoint": "https://openrouter.ai/api/v1/chat/completions",
                "api_key": openrouter_key,
                "model": "zhipuai/glm-4-plus:free",  # GLM-4 Plus free
                "status": "cold"
            },
            "glm_4_long_free": {
                "endpoint": "https://openrouter.ai/api/v1/chat/completions",
                "api_key": openrouter_key,
                "model": "zhipuai/glm-4-long:free",  # GLM-4 Long context free
                "status": "cold",
                "context_limit": 1048576  # 1M context like Gemini
            }
        }

        self.warmup_prompts = {
            "grok_4_fast_free": "List 5 tools for C++2 transpiler debugging. Format as JSON array.",
            "deepseek_v3_1_free": "What debugging tools would help analyze C++ transpilation failures? List 5.",
            "openai_120b_free": "Design 5 tools for debugging a C++2 to C++ transpiler with parameters.",
            "kimi_k2_free": "List 5 debugging tools. JSON: {\"tools\": [{\"name\": \"...\", \"purpose\": \"...\"}]}",
            "kimi_dev_72b_free": "What 5 advanced tools would optimize C++2 transpilation debugging?",
            "deepseek_r1_free": "Reason about 5 essential debugging tools for transpiler errors.",
            "deepseek_v3_1_nvidia": "Analyze what 5 tools are needed for C++2 debugging.",
            "kimi_nvidia_free": "List transpiler debugging tools in structured format.",
            "qwen3_max_nvidia": "Design 5 comprehensive debugging tools for C++ transpilation.",
            "llama_3_1_nvidia_free": "What 5 tools would debug C++2 transpilation errors?",
            "qwen3_max_openrouter": "Create 5 innovative debugging tools for transpiler analysis.",
            "gemini_2_5_flash": "Quick analysis: List 5 debugging tools for transpiler errors.",
            "gemini_2_5_pro": "Deep comprehensive analysis: Design advanced tools for massive transpiler logs with complex error patterns.",
            "glm_4_5_air_free": "Design 5 advanced debugging tools for C++2 transpiler analysis.",
            "glm_4_flash_free": "What 5 fast debugging tools would optimize transpiler error analysis?",
            "glm_4_plus_free": "Create 5 sophisticated tools for comprehensive transpiler debugging.",
            "glm_4_long_free": "With massive context: design tools for analyzing gigantic error logs."
        }

        self.cache = {}

    def warm_single_model(self, name: str, config: dict) -> dict:
        """Warm up a single model connection"""
        print(f"🔥 Warming {name}...", file=sys.stderr)
        start_time = time.time()

        try:
            # Base headers
            headers = {
                "Authorization": f"Bearer {config['api_key']}",
                "Content-Type": "application/json"
            }

            # Add OpenRouter-specific headers if using OpenRouter
            if "openrouter.ai" in config["endpoint"]:
                headers["HTTP-Referer"] = "https://github.com/cppfort"  # Required by OpenRouter
                headers["X-Title"] = "CPPFort Build Analysis"  # Required by OpenRouter

            payload = {
                "model": config["model"],
                "messages": [{"role": "user", "content": self.warmup_prompts.get(name, "Hello")}],
                "temperature": 0.1,
                "max_tokens": 256
            }

            # Short timeout for warmup
            response = requests.post(
                config["endpoint"],
                headers=headers,
                json=payload,
                timeout=10
            )

            if response.status_code == 200:
                latency = time.time() - start_time
                result = response.json()
                content = result.get("choices", [{}])[0].get("message", {}).get("content", "")

                # Cache the warmed connection info
                self.cache[name] = {
                    "status": "warm",
                    "latency": latency,
                    "response_preview": content[:100],
                    "warmed_at": time.time()
                }

                print(f"✅ {name} warmed in {latency:.2f}s", file=sys.stderr)
                return {"name": name, "success": True, "latency": latency}
            else:
                print(f"⚠️ {name} returned {response.status_code}", file=sys.stderr)
                return {"name": name, "success": False, "error": f"HTTP {response.status_code}"}

        except requests.Timeout:
            print(f"⏰ {name} timed out", file=sys.stderr)
            return {"name": name, "success": False, "error": "timeout"}
        except Exception as e:
            print(f"❌ {name} failed: {e}", file=sys.stderr)
            return {"name": name, "success": False, "error": str(e)}

    def warm_all_models(self, parallel: bool = True):
        """Warm all model caches"""
        print("🚀 Starting model cache warming...", file=sys.stderr)
        start_time = time.time()

        results = []

        if parallel:
            with ThreadPoolExecutor(max_workers=3) as executor:
                futures = {
                    executor.submit(self.warm_single_model, name, config): name
                    for name, config in self.models.items()
                }

                for future in as_completed(futures):
                    result = future.result()
                    results.append(result)
        else:
            for name, config in self.models.items():
                result = self.warm_single_model(name, config)
                results.append(result)

        total_time = time.time() - start_time
        success_count = sum(1 for r in results if r.get("success"))

        print(f"\n📊 Cache warming complete:", file=sys.stderr)
        print(f"   Total time: {total_time:.2f}s", file=sys.stderr)
        print(f"   Models warmed: {success_count}/{len(self.models)}", file=sys.stderr)

        # Save cache state
        with open("build/model_cache_state.json", "w") as f:
            json.dump({
                "cache": self.cache,
                "results": results,
                "total_time": total_time,
                "timestamp": time.time()
            }, f, indent=2)

        return {
            "success": success_count == len(self.models),
            "results": results,
            "cache": self.cache
        }

    def get_warm_model(self, name: str):
        """Get a warmed model from cache"""
        if name in self.cache and self.cache[name]["status"] == "warm":
            age = time.time() - self.cache[name]["warmed_at"]
            if age < 300:  # Cache valid for 5 minutes
                return self.cache[name]

        # Re-warm if needed
        if name in self.models:
            self.warm_single_model(name, self.models[name])
            return self.cache.get(name)

        return None

    def choose_gemini_model(self, log_size: int, complexity: str = "medium") -> str:
        """Smart routing between Gemini Flash and Pro based on task complexity and log size"""

        # Use Pro for:
        # - Massive logs (>1MB or >100k lines)
        # - High complexity analysis
        # - Critical failures
        if log_size > 1048576 or complexity == "high":  # >1MB
            print("🧠 Using Gemini 2.5 Pro for complex/massive analysis", file=sys.stderr)
            return "gemini_2_5_pro"

        # Use Flash for:
        # - Regular logs (<1MB)
        # - Quick debugging
        # - Routine analysis
        else:
            print("⚡ Using Gemini 2.5 Flash for quick analysis", file=sys.stderr)
            return "gemini_2_5_flash"

    def get_best_model_for_task(self, task_type: str = "general", log_size: int = 0):
        """Get the best model for a specific task type"""

        if task_type == "massive_log" and log_size > 10000000:  # >10MB
            return self.choose_gemini_model(log_size, "high")
        elif task_type == "reasoning":
            return "deepseek_r1_free"  # Best reasoning model
        elif task_type == "speed":
            return "grok_4_fast_free"  # Fastest model
        elif task_type == "context":
            return "glm_4_long_free"  # Large context free
        elif task_type == "premium":
            return "gemini_2_5_pro"  # Best quality
        else:
            return "deepseek_v3_1_free"  # Good general purpose


def integrate_with_mcp():
    """Integrate cache warming with MCP LCEL system"""

    print("🔧 Integrating model cache with MCP...", file=sys.stderr)

    # Create initialization script
    init_script = """#!/bin/bash
# Initialize model cache before running MCP integration

echo "🚀 Initializing model cache..."
python3 ./warm_model_cache.py

if [ $? -eq 0 ]; then
    echo "✅ Model cache ready"
    export MODEL_CACHE_WARM=1
else
    echo "⚠️ Model cache warming failed, continuing anyway"
    export MODEL_CACHE_WARM=0
fi

# Now run the actual integration
exec python3 ./mcp_lcel_integration.py "$@"
"""

    with open("mcp_with_cache.sh", "w") as f:
        f.write(init_script)

    import subprocess
    subprocess.run(["chmod", "+x", "mcp_with_cache.sh"])

    print("✅ Created mcp_with_cache.sh wrapper", file=sys.stderr)


if __name__ == "__main__":
    warmer = ModelCacheWarmer()

    if len(sys.argv) > 1 and sys.argv[1] == "--integrate":
        integrate_with_mcp()
    else:
        # Warm the cache
        result = warmer.warm_all_models(parallel=True)

        if result["success"]:
            print("\n✅ All models warmed and cached successfully")

            # Test the tools query with warmed cache
            print("\n🤖 Testing with warmed cache...")

            # Ask about tools using the warmed connection
            if "nvidia_kimi" in warmer.cache:
                print("📝 Kimi's tool response preview:")
                print(warmer.cache["nvidia_kimi"]["response_preview"])
        else:
            print("\n⚠️ Some models failed to warm")

        sys.exit(0 if result["success"] else 1)