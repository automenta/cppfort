#!/usr/bin/env python3
"""Python MCP-LCEL bridge CLI — lightweight replacement for the Node bridge.

This script provides a small dispatch layer that runs existing Python LCEL
harnesses and build iterator scripts. It is intentionally minimal and meant
to avoid a Node.js dependency.
"""
import argparse
import shlex
import subprocess
import sys
from typing import List


def run_cmd(cmd: List[str], cwd: str = None) -> int:
    try:
        proc = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        out, err = proc.communicate()
        if out:
            print(out)
        if err:
            print(err, file=sys.stderr)
        return proc.returncode
    except FileNotFoundError as e:
        print(f"Command not found: {cmd[0]}", file=sys.stderr)
        return 127


def call_lcel_build_analysis(args):
    # Calls: python3 ../lcel_mcp_build_harness.py analyze <analysis_type> <build_output>
    cmd = ["python3", "../lcel_mcp_build_harness.py", "analyze", args.analysis_type, args.build_output]
    return run_cmd(cmd)


def call_lcel_grammar_improvement(args):
    cmd = ["python3", "../quick_grammar_fix.py", args.grammar_errors]
    if args.context:
        cmd.append(args.context)
    return run_cmd(cmd)


def call_lcel_parser_analysis(args):
    cmd = ["python3", "../lcel_mcp_parser_analyzer.py", args.focus_area, args.parser_output]
    return run_cmd(cmd)


def call_lcel_diverse_quota_analysis(args):
    # python3 ../lcel_mcp_build_harness_diverse.py analyze <analysis_type> <content> [providers...]
    cmd = ["python3", "../lcel_mcp_build_harness_diverse.py", "analyze", args.analysis_type, args.content]
    if args.providers:
        cmd.extend(args.providers)
    return run_cmd(cmd)


def call_run_build_iterator(args):
    mapping = {
        'basic': './build_mcp_iterator.sh',
        'enhanced': './enhanced_mcp_iterator.sh',
        'marathon': './mcp_marathon_demo.py',
        'smart': './smart_mcp_iterator.sh'
    }
    script = mapping.get(args.iterator_type)
    if script is None:
        print(f"Unknown iterator type: {args.iterator_type}", file=sys.stderr)
        return 2
    # If script is python, call python3, otherwise shell-execute
    if script.endswith('.py'):
        cmd = ["python3", f"../{script}"]
    else:
        cmd = ["bash", "-c", f"../{script} {shlex.quote(args.test_filter) if args.test_filter else ''}"]
    return run_cmd(cmd)


def call_run_mcp_iterator(args):
    # wrapper for the python iterator script
    cmd = ["python3", "../mcp_lcel_iterator.py", args.mode]
    if args.mode == 'log' and args.logfile:
        cmd.append(args.logfile)
    return run_cmd(cmd)


def call_shell_command(args):
    return run_cmd(["bash", "-c", args.command], cwd=(args.cwd or "."))


def main(argv=None):
    parser = argparse.ArgumentParser(prog='mcp_lcel_bridge', description='Python MCP-LCEL bridge (minimal)')
    sub = parser.add_subparsers(dest='tool')

    p = sub.add_parser('lcel_build_analysis')
    p.add_argument('--analysis_type', default='summary')
    p.add_argument('--build_output', required=True)
    p.set_defaults(func=call_lcel_build_analysis)

    p = sub.add_parser('lcel_grammar_improvement')
    p.add_argument('--grammar_errors', required=True)
    p.add_argument('--context', default='')
    p.set_defaults(func=call_lcel_grammar_improvement)

    p = sub.add_parser('lcel_parser_analysis')
    p.add_argument('--parser_output', required=True)
    p.add_argument('--focus_area', default='performance')
    p.set_defaults(func=call_lcel_parser_analysis)

    p = sub.add_parser('lcel_diverse_quota_analysis')
    p.add_argument('--content', required=True)
    p.add_argument('--analysis_type', required=True)
    p.add_argument('--providers', nargs='*')
    p.set_defaults(func=call_lcel_diverse_quota_analysis)

    p = sub.add_parser('run_build_iterator')
    p.add_argument('--iterator_type', required=True, choices=['basic', 'enhanced', 'marathon', 'smart'])
    p.add_argument('--test_filter', default='')
    p.set_defaults(func=call_run_build_iterator)

    p = sub.add_parser('run_mcp_iterator')
    p.add_argument('--mode', required=True, choices=['cycle', 'log'])
    p.add_argument('--logfile')
    p.set_defaults(func=call_run_mcp_iterator)

    p = sub.add_parser('shell')
    p.add_argument('--command', required=True)
    p.add_argument('--cwd')
    p.set_defaults(func=call_shell_command)

    args = parser.parse_args(argv)
    if not hasattr(args, 'func'):
        parser.print_help()
        return 1
    return args.func(args)


if __name__ == '__main__':
    sys.exit(main())
#!/usr/bin/env python3
"""
MCP-LCEL Bridge Server (Python)

Lightweight stdio-based MCP-compatible bridge that exposes LCEL tools
and dispatches to local Python scripts and shell commands.

Usage: run this script and speak the MCP JSON messages on stdin/stdout.
This is intentionally minimal: it supports "list_tools" and "call_tool"
requests with a simple JSON envelope: {"id":..., "method":"list_tools", "params":{}}.
"""
import sys
import json
import shlex
import subprocess
import os
from typing import Any, Dict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


TOOLS = [
    {
        "name": "lcel_build_analysis",
        "description": "Run build analysis with LCEL-powered analysis using Python scripts",
        "inputSchema": {"type": "object"}
    },
    {
        "name": "lcel_grammar_improvement",
        "description": "Generate grammar improvement recommendations using LCEL analysis",
        "inputSchema": {"type": "object"}
    },
    {
        "name": "lcel_parser_analysis",
        "description": "Analyze parser behavior and grammar patterns using LCEL",
        "inputSchema": {"type": "object"}
    },
    {
        "name": "lcel_diverse_quota_analysis",
        "description": "Multi-provider analysis with quota management using diverse LLM providers",
        "inputSchema": {"type": "object"}
    },
    {
        "name": "run_build_iterator",
        "description": "Execute the MCP build iterator for regression testing",
        "inputSchema": {"type": "object"}
    },
    {
        "name": "shell_run_command",
        "description": "Execute arbitrary shell commands in the project directory",
        "inputSchema": {"type": "object"}
    },
    {
        "name": "shell_run_build",
        "description": "Execute ninja build targets for the C++ project",
        "inputSchema": {"type": "object"}
    },
    {
        "name": "shell_run_tests",
        "description": "Execute test scripts and validation commands",
        "inputSchema": {"type": "object"}
    },
    {
        "name": "shell_file_operations",
        "description": "Perform basic file operations (read, write, list, check)",
        "inputSchema": {"type": "object"}
    },
    {
        "name": "shell_git_operations",
        "description": "Execute git commands for version control",
        "inputSchema": {"type": "object"}
    },
    {
        "name": "guided_regression_debug",
        "description": "MCP-guided regression test debugging with turn-taking",
        "inputSchema": {"type": "object"}
    },
    {
        "name": "lcel_regression_loop",
        "description": "Tight LCEL locked loop for regression tests",
        "inputSchema": {"type": "object"}
    },
    {
        "name": "run_mcp_iterator",
        "description": "Run the Python MCP-LCEL iterator (single cycle or analyze a log file)",
        "inputSchema": {"type": "object"}
    }
]


def send(resp: Dict[str, Any]):
    sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def run_cmd(cmd: str, cwd: str = ROOT, timeout: int = 30):
    proc = subprocess.Popen(cmd, shell=True, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        out, err = proc.communicate()
        raise RuntimeError(f"Command timeout: {cmd}\n{err}")
    if proc.returncode != 0:
        raise RuntimeError(f"Command failed ({proc.returncode}): {cmd}\n{err}\n{out}")
    return out, err


def handle_call(tool_name: str, params: Dict[str, Any]):
    try:
        if tool_name == 'lcel_build_analysis':
            build_output = params.get('build_output', '')
            mode = params.get('analysis_type', 'summary')
            out, _ = run_cmd(f"python3 lcel_mcp_build_harness.py analyze {shlex.quote(mode)} {shlex.quote(build_output)}")
            return {'content': out}

        if tool_name == 'lcel_grammar_improvement':
            errors = params.get('grammar_errors', '')
            ctx = params.get('context', '')
            out, _ = run_cmd(f"python3 quick_grammar_fix.py {shlex.quote(errors)} {shlex.quote(ctx)}")
            return {'content': out}

        if tool_name == 'run_mcp_iterator':
            mode = params.get('mode')
            if mode == 'cycle':
                out, _ = run_cmd("python3 mcp_lcel_iterator.py cycle")
                return {'content': out}
            elif mode == 'log':
                logfile = params.get('logfile')
                if not logfile:
                    raise ValueError('logfile required when mode=log')
                out, _ = run_cmd(f"python3 mcp_lcel_iterator.py log {shlex.quote(logfile)}")
                return {'content': out}

        if tool_name == 'shell_run_command':
            command = params.get('command')
            cwd = params.get('cwd', ROOT)
            timeout = params.get('timeout', 30)
            out, err = run_cmd(command, cwd=cwd, timeout=timeout)
            return {'content': out + ("\nStderr:\n" + err if err else '')}

        if tool_name == 'shell_file_operations':
            op = params.get('operation')
            path = params.get('path')
            if op == 'read':
                with open(path, 'r', encoding='utf8') as f:
                    return {'content': f.read()}
            if op == 'exists':
                return {'content': str(os.path.exists(path))}
            if op == 'list':
                return {'content': '\n'.join(os.listdir(path))}
            raise ValueError(f'Unsupported file operation: {op}')

        # Fallback for other tools: call scripts by name if present
        script = f"{tool_name}.py"
        script_path = os.path.join(ROOT, script)
        if os.path.exists(script_path):
            args = params.get('args', [])
            cmd = f"python3 {shlex.quote(script_path)} {' '.join(shlex.quote(str(a)) for a in args)}"
            out, err = run_cmd(cmd)
            return {'content': out}

        raise ValueError(f'Unknown tool or handler not implemented: {tool_name}')
    except Exception as e:
        return {'error': str(e)}


def main_loop():
    for raw in sys.stdin:
        raw = raw.strip()
        if not raw:
            continue
        try:
            msg = json.loads(raw)
        except Exception as e:
            send({'error': f'invalid json: {e}', 'raw': raw})
            continue

        mid = msg.get('id')
        method = msg.get('method')
        params = msg.get('params', {})

        if method == 'list_tools':
            send({'id': mid, 'result': {'tools': TOOLS}})
            continue

        if method == 'call_tool':
            tool = params.get('name')
            args = params.get('arguments', {})
            res = handle_call(tool, args)
            send({'id': mid, 'result': res})
            continue

        send({'id': mid, 'error': f'unknown method: {method}'})


if __name__ == '__main__':
    # Simple info on start
    sys.stderr.write('MCP-LCEL Bridge (python) starting...\n')
    sys.stderr.flush()
    main_loop()
