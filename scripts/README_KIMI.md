# Kimi stream helper

This folder contains `kimi_stream.py`, a small helper to stream output from the `langchain_nvidia_ai_endpoints.ChatNVIDIA` client.

Prerequisites
- Python 3.8+
- The package `langchain-nvidia-ai-endpoints` installed and importable. Install via pip if available:

```bash
python3 -m pip install langchain-nvidia-ai-endpoints
```

If that package is not available on PyPI for your environment, follow your organization's instructions for installing the NVIDIA LangChain integration or use a virtual environment with access to the package.

Usage

Set your API key in the env var `API_KEY_REQUIRED_IF_EXECUTING_OUTSIDE_NGC` or pass `--api-key`:

```bash
export API_KEY_REQUIRED_IF_EXECUTING_OUTSIDE_NGC="your_api_key_here"
python3 scripts/kimi_stream.py --prompt "Hello from Kimi"
```

Or interactively:

```bash
python3 scripts/kimi_stream.py
# then type/paste prompt and Ctrl-D to send
```

Notes
- The script expects the client to expose a `.stream(messages)` generator that yields chunk objects with `content` and optionally `additional_kwargs` containing `reasoning_content`.
- This mirrors the snippet provided by the user; adjust to match your installed client version if the API differs.
