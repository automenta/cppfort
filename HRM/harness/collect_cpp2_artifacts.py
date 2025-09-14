import os
import json
import glob
import re
import argparse
from pathlib import Path
import networkx as nx

def parse_dot_graph(dot_path):
    """Parse parse_events.dot to extract orbits, thermal paths, confidence. Skip if pydot not available."""
    try:
        from networkx.drawing.nx_pydot import read_dot
        G = read_dot(dot_path)
        artifacts = {
            'orbits': {'template': [], 'function': [], 'class': [], 'default': []},
            'thermal_paths': {'hot': [], 'cold': [], 'warm': []},
            'edges': []  # For confidence
        }
        for node in G.nodes(data=True):
            label = node[1].get('label', '')
            color = node[1].get('color', 'black')
            if 'template' in label.lower() or color == 'blue':
                artifacts['orbits']['template'].append(node[0])
            elif 'function' in label.lower() or color == 'green':
                artifacts['orbits']['function'].append(node[0])
            elif 'class' in label.lower():
                artifacts['orbits']['class'].append(node[0])
            else:
                artifacts['orbits']['default'].append(node[0])
        for edge in G.edges(data=True):
            style = edge[2].get('style', 'solid')
            label = edge[2].get('label', '1.0')  # Confidence score
            src, tgt = edge[0], edge[1]
            artifacts['edges'].append({'from': src, 'to': tgt, 'confidence': label, 'style': style})
            if style == 'bold':
                artifacts['thermal_paths']['hot'].append((src, tgt))
            elif style == 'dashed':
                artifacts['thermal_paths']['cold'].append((src, tgt))
            else:
                artifacts['thermal_paths']['warm'].append((src, tgt))
        return artifacts
    except ImportError:
        print(f"Warning: pydot not available; skipping DOT parsing for {dot_path}")
        return {'orbits': {}, 'thermal_paths': {}, 'edges': []}
    except Exception as e:
        print(f"Error parsing DOT: {e}; skipping.")
        return {'orbits': {}, 'thermal_paths': {}, 'edges': []}

def extract_includes(file_path):
    """Extract #include lines from .cpp2/.h2 files."""
    includes = []
    with open(file_path, 'r') as f:
        for line in f:
            include_match = re.match(r'#include\s*[<"]([^>"]+)[>"]', line.strip())
            if include_match:
                includes.append(include_match.group(1))
    return includes

def scan_errors(file_path):
    """Enhanced static scan for cpp2 errors (e.g., missing : in declarations, contracts, orbits)."""
    errors = []
    with open(file_path, 'r') as f:
        lines = f.readlines()
        for i, line in enumerate(lines, 1):
            line = line.strip()
            # Detect potential syntax: declarations without :
            if re.search(r'\b[A-Za-z_][A-Za-z0-9_]*\s+[A-Za-z_][A-Za-z0-9_]*\s*(?![=:])', line) and ':' not in line:
                errors.append({'line': i, 'type': 'warning', 'msg': 'Potential declaration missing colon (:)?', 'raised': True})
            # Missing contracts (pre/post)
            if 'function' in line.lower() and 'pre(' not in line and 'post(' not in line:
                errors.append({'line': i, 'type': 'suggestion', 'msg': 'Consider adding contracts (pre/post)', 'raised': False})
            # Orbit without proper structure
            if 'orbit' in line and not re.search(r'orbit\s*:\s*\(', line):
                errors.append({'line': i, 'type': 'warning', 'msg': 'Orbit declaration may need : ( ) structure', 'raised': True})
    return errors

def collect_artifacts(workspace_root):
    """Main collector: Parse DOT (if possible), scan files for includes/errors."""
    root = Path(workspace_root)
    artifacts = {'files': []}
    
    # Parse DOT
    dot_path = root / 'parse_events.dot'
    if dot_path.exists():
        print(f"Parsing DOT at {dot_path}")
        artifacts['global_parse'] = parse_dot_graph(str(dot_path))
    else:
        print(f"DOT file not found at {dot_path}; skipping global parse.")
        artifacts['global_parse'] = {'orbits': {}, 'thermal_paths': {}, 'edges': []}
    
    # Scan src/, main/, include/ for .cpp2/.h2
    patterns = ['src/**/*.cpp2', 'src/**/*.h2', 'main/cpp2/**/*.cpp2', 'include/**/*.h2', 'orbits/**/*.cpp2']
    for pattern in patterns:
        for file_path in glob.glob(str(root / pattern), recursive=True):
            if os.path.isfile(file_path):
                file_art = {
                    'file': file_path,
                    'includes': extract_includes(file_path),
                    'errors': scan_errors(file_path),
                    'orbits': artifacts['global_parse']['orbits'],  # Merge global; TODO: file-specific
                    'thermal': artifacts['global_parse']['thermal_paths']
                }
                artifacts['files'].append(file_art)
                print(f"Processed {file_path}: {len(file_art['includes'])} includes, {len(file_art['errors'])} issues")
    
    return artifacts

def main():
    parser = argparse.ArgumentParser(description='Collect cpp2 compilation artifacts for HRM training.')
    parser.add_argument('--workspace', default='/Users/jim/work/cppfort', help='Workspace root path')
    parser.add_argument('--output', default='dataset/cpp2_harness/cpp2_artifacts.json', help='Output JSON file')
    args = parser.parse_args()
    
    data = collect_artifacts(args.workspace)
    output_path = Path(args.output)
    output_path.parent.mkdir(exist_ok=True, parents=True)
    with open(output_path, 'w') as f:
        json.dump(data, f, indent=2)
    print(f'Collected artifacts to {output_path}. Total files: {len(data["files"])}')

if __name__ == '__main__':
    main()
