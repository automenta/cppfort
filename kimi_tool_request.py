#!/usr/bin/env python3
"""Ask Kimi what tools it needs for C++2 transpiler debugging"""

import json
import requests

nvidia_api_key = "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"
endpoint = "https://integrate.api.nvidia.com/v1/chat/completions"
model = "moonshotai/kimi-k2-instruct-0905"

prompt = """You are analyzing C++2 transpiler failures. What tools would you need?

List 5 specific tools with:
- Tool name
- What it does
- Required parameters
- Example usage

Keep it concise and practical for debugging transpiler errors."""

headers = {
    "Authorization": f"Bearer {nvidia_api_key}",
    "Content-Type": "application/json"
}

payload = {
    "model": model,
    "messages": [{"role": "user", "content": prompt}],
    "temperature": 0.2,
    "max_tokens": 1024
}

print("🤖 Asking Kimi what tools it needs...")

try:
    response = requests.post(endpoint, headers=headers, json=payload, timeout=30)
    response.raise_for_status()

    result = response.json()
    content = result.get("choices", [{}])[0].get("message", {}).get("content", "")

    print("\n" + "="*60)
    print("KIMI'S REQUESTED TOOLS:")
    print("="*60)
    print(content)

    # Save to file
    with open("build/kimi_requested_tools.md", "w") as f:
        f.write("# Tools Requested by Kimi\n\n")
        f.write(content)

    print("\n✅ Saved to build/kimi_requested_tools.md")

except Exception as e:
    print(f"❌ Error: {e}")