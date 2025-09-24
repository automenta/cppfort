#!/usr/bin/env python3
"""Simulate multiple LCEL conversation traces and collect analysis outputs.

This script creates several synthetic trace JSON files, calls the local
`run_lcel_mcp_bridge.sh` wrapper (which runs `lcel_mcp_bridge.py`), captures
the analysis JSON, and appends it to `build/lcel_analytics.jsonl`.

Use this to produce reams of analytics quickly for debugging and QA.
"""
import json
import os
import subprocess
import sys
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parents[1]
TMP = ROOT / "tmp"
OUT = ROOT / "build"
WRAPPER = ROOT / "run_lcel_mcp_bridge.sh"


def make_trace(i: int) -> Path:
    t = {
        "trace_id": f"sim-{i}-{int(datetime.utcnow().timestamp())}",
        "turns": [
            {"role": "user", "text": f"Hello LCEL, here's turn {i} start."},
            {"role": "assistant", "text": f"Acknowledged turn {i}."},
        ],
        "meta": {"sim": True, "index": i},
    }
    p = TMP / f"trace_sim_{i}.json"
    p.write_text(json.dumps(t), encoding="utf-8")
    return p


def run_bridge_with_trace(trace_path: Path) -> dict:
    # Call the wrapper which handles PYTHONWARNINGS and executes the bridge.
    proc = subprocess.run([str(WRAPPER), str(trace_path)], capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Bridge failed: rc={proc.returncode} stderr={proc.stderr!r}")
    # stdout should be JSON
    out = proc.stdout.strip()
    if not out:
        # maybe the wrapper printed to stderr; include that in exception
        raise RuntimeError(f"Bridge produced no output. stderr={proc.stderr!r}")
    return json.loads(out)


def main(count: int = 5):
    TMP.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    analytics_file = OUT / "lcel_analytics.jsonl"

    with analytics_file.open("a", encoding="utf-8") as af:
        for i in range(1, count + 1):
            trace_p = make_trace(i)
            try:
                analysis = run_bridge_with_trace(trace_p)
            except Exception as e:
                print(f"[!] trace {i} failed: {e}", file=sys.stderr)
                continue
            # attach provenance
            record = {
                "collected_at": datetime.utcnow().isoformat() + "Z",
                "trace_file": str(trace_p),
                "analysis": analysis,
            }
            af.write(json.dumps(record, ensure_ascii=False) + "\n")
            print(f"✓ trace {i} processed, analysis summary: {analysis.get('analysis_results', {}).get('summary')}")


if __name__ == "__main__":
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    main(count)
