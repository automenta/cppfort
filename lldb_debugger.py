#!/usr/bin/env python3
"""
LLDB Debugger Wrapper for Cppfort Regressions.
Runs executable under LLDB, captures crash stack trace as JSON for MCP handoff.
Requires LLDB (e.g., brew install llvm on macOS; use lldb from llvm).
Adapted for C++/Cpp2: Debugs post-transpile .cpp exes or native C++.
"""

import lldb
import sys
import json
import subprocess
from typing import List, Dict, Any, Optional

def get_crash_stacktrace(executable_path: str, args: List[str] = []) -> Dict[str, Any]:
    """
    Launch executable under LLDB, return structured stack trace on crash/exit.
    Returns JSON-friendly dict with frames, vars, exit status.
    """
    # Create debugger instance
    debugger = lldb.SBDebugger.Create()
    if not debugger:
        return {"error": "Failed to create LLDB debugger"}

    # Redirect output to avoid console spam (optional: log to file)
    # debugger.SetOutputFileHandle(open('/tmp/lldb_out.log', 'w').fileno(), False)
    # debugger.SetErrorFileHandle(open('/tmp/lldb_err.log', 'w').fileno(), False)

    # Create target from executable (for Cpp2: post-transpile .cpp; for C++: native)
    target = debugger.CreateTarget(executable_path)
    if not target:
        return {"error": f"Failed to create target for {executable_path}"}

    # Launch process with args (use current cwd)
    launch_info = lldb.SBLaunchInfo(args)
    launch_info.SetLaunchFlags(lldb.eLaunchFlagDebug)  # Enable debug
    error = lldb.SBError()
    process = target.Launch(launch_info, error)
    if error.Fail():
        return {"error": f"Launch failed: {error.GetCString()}"}

    if not process:
        return {"error": "Process launch returned None"}

    # Get state after launch
    state = process.GetState()
    if state == lldb.eStateExited:
        return {
            "exit_status": process.GetExitStatus(),
            "exit_description": process.GetExitDescription(),
            "frames": [],
            "note": "Process exited normally (no crash)"
        }

    # If crashed (stopped on exception/signal), get backtrace
    stack_trace = []
    thread = process.GetSelectedThread()
    if thread and thread.GetNumFrames() > 0:
        for frame_idx in range(thread.GetNumFrames()):
            frame = thread.GetFrameAtIndex(frame_idx)
            if frame.IsValid():
                function = frame.GetFunction()
                line_entry = frame.GetLineEntry()
                frame_info = {
                    "frame_index": frame_idx,
                    "function": function.GetName() if function else "unknown",
                    "module": frame.GetModule().GetFileSpec().GetFilename() if frame.GetModule() else "unknown",
                    "file": line_entry.GetFileSpec().GetFilename() if line_entry.IsValid() else "unknown",
                    "line": line_entry.GetLine() if line_entry.IsValid() else 0,
                    "column": line_entry.GetColumn() if line_entry.IsValid() else 0,
                    "stop_reason": thread.GetStopReasonAsString() if thread else "unknown",
                    "local_vars": []
                }
                # Capture local variables (simple: name=value)
                for var in frame.GetVariables(True, True, True, True):  # globals, statics, locals, args
                    if var.IsValid():
                        name = var.GetName()
                        value = var.GetValue()
                        if value:  # Skip uninitialized
                            frame_info["local_vars"].append({"name": name, "value": value, "type": var.GetTypeName()})
                stack_trace.append(frame_info)

    # Clean up
    process.Destroy()
    debugger.DeleteTarget(target)

    return {
        "executable": executable_path,
        "args": args,
        "exit_status": process.GetExitStatus() if state == lldb.eStateExited else -1,
        "state": lldb.SBProcess.GetStateAsCString(state),
        "stack_trace": stack_trace,
        "num_frames": len(stack_trace)
    }

def main():
    if len(sys.argv) < 2:
        print(json.dumps({"error": "Usage: python lldb_debugger.py <executable> [args...]"}), file=sys.stderr)
        sys.exit(1)

    exe = sys.argv[1]
    args = sys.argv[2:] if len(sys.argv) > 2 else []

    if not os.path.exists(exe):
        print(json.dumps({"error": f"Executable not found: {exe}"}), file=sys.stderr)
        sys.exit(1)

    trace = get_crash_stacktrace(exe, args)
    print(json.dumps(trace, indent=2))

if __name__ == "__main__":
    main()