#!/usr/bin/env python3
"""
Run LCEL + Harmony pipeline on a TraceUnit JSON file.
Usage: python run_harmony_pipeline.py <trace_json_path>
"""

import sys, json, asyncio
from pathlib import Path
from lcel_mcp_iterator.lcel.chains import harmony_cpp2_debug

async def main():
    if len(sys.argv) != 2:
        print("Usage: python run_harmony_pipeline.py <trace_json_path>")
        return
    trace_path = Path(sys.argv[1])
    if not trace_path.is_file():
        print(f"Trace file not found: {trace_path}")
        return
    trace_data = json.loads(trace_path.read_text())
    # Assuming TraceUnit can be constructed from dict via **trace_data
    # Import TraceUnit
    from lcel_mcp_iterator.trace.schemas import TraceUnit
    trace = TraceUnit(**trace_data)
    result = await harmony_cpp2_debug(trace)
    print("\n=== LCEL + Harmony Debug Report ===")
    print(result.get("summary", "No summary available"))
    # Write detailed report
    out_path = trace_path.parent / f"{trace_path.stem}_harmony_report.json"
    out_path.write_text(json.dumps(result, indent=2))
    print(f"Report written to {out_path}")

if __name__ == "__main__":
    asyncio.run(main())