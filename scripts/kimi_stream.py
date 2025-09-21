#!/usr/bin/env python3
"""
Simple streamer for NVIDIA ChatNVIDIA model (Kimi example).

Usage:
  - export API_KEY_REQUIRED_IF_EXECUTING_OUTSIDE_NGC="your_api_key"
  - pip install the package (see README)
  - python3 scripts/kimi_stream.py --prompt "Hello" 

This script mirrors the streaming loop from the user's snippet and
adds robust CLI, env var support, and graceful handling.
"""
from __future__ import annotations

import argparse
import os
import sys
import json
from typing import Optional

try:
    from langchain_nvidia_ai_endpoints import ChatNVIDIA
except Exception as e:
    ChatNVIDIA = None
    _import_err = e


def build_client(model: str, api_key: Optional[str], temperature: float, top_p: float, max_tokens: int):
    if ChatNVIDIA is None:
        raise RuntimeError(
            "Missing dependency: cannot import langchain_nvidia_ai_endpoints. "
            "Install it (see scripts/README_KIMI.md) and ensure it's importable. "
            f"Underlying error: {_import_err}"
        )

    client = ChatNVIDIA(
        model=model,
        api_key=api_key,
        temperature=temperature,
        top_p=top_p,
        max_tokens=max_tokens,
    )
    return client


def stream_prompt(client: ChatNVIDIA, prompt: str):
    # Accepts a single prompt string. Wrap into role structure used by the snippet.
    messages = [{"role": "user", "content": prompt}]
    try:
        for chunk in client.stream(messages):
            # Some clients supply extra reasoning content in additional_kwargs
            additional = getattr(chunk, "additional_kwargs", None)
            if additional and isinstance(additional, dict) and "reasoning_content" in additional:
                # Flush reasoning content immediately
                sys.stdout.write(additional["reasoning_content"])
                sys.stdout.flush()
            # Main content portion
            content = getattr(chunk, "content", None)
            if content:
                sys.stdout.write(content)
                sys.stdout.flush()
        # After stream ends, ensure newline
        print()
    except KeyboardInterrupt:
        print("\n[INFO] Interrupted by user.")
    except Exception as exc:
        print(f"\n[ERROR] Streaming failed: {exc}", file=sys.stderr)


def main(argv=None):
    p = argparse.ArgumentParser(prog="kimi_stream.py", description="Stream to NVIDIA ChatNVIDIA models (Kimi)")
    p.add_argument("--model", default="moonshotai/kimi-k2-instruct-0905", help="Model id to use")
    p.add_argument("--prompt", default=None, help="Prompt text to send. If omitted, reads stdin")
    p.add_argument("--api-key", default=None, help="API key override (or set env var API_KEY_REQUIRED_IF_EXECUTING_OUTSIDE_NGC)")
    p.add_argument("--temperature", type=float, default=0.6)
    p.add_argument("--top-p", type=float, default=0.9)
    p.add_argument("--max-tokens", type=int, default=4096)
    args = p.parse_args(argv)

    api_key = args.api_key or os.environ.get("API_KEY_REQUIRED_IF_EXECUTING_OUTSIDE_NGC")
    if not api_key:
        print("[ERROR] API key not set. Provide via --api-key or env var API_KEY_REQUIRED_IF_EXECUTING_OUTSIDE_NGC", file=sys.stderr)
        sys.exit(2)

    try:
        client = build_client(args.model, api_key, args.temperature, args.top_p, args.max_tokens)
    except Exception as e:
        print(f"[ERROR] Failed to construct client: {e}", file=sys.stderr)
        sys.exit(3)

    if args.prompt is None:
        # Read from stdin until EOF
        print("Enter prompt (Ctrl-D to end):")
        prompt = sys.stdin.read()
        if not prompt.strip():
            print("[ERROR] Empty prompt.", file=sys.stderr)
            sys.exit(4)
    else:
        prompt = args.prompt

    print(f"[INFO] Streaming to model {args.model}...\n")
    stream_prompt(client, prompt)


if __name__ == "__main__":
    main()
