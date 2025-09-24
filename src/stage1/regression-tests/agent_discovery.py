#!/usr/bin/env python3
"""
Dynamic Agent Discovery System for LCEL Traps.

Scans the regression-tests directory for Python files containing agent or trap classes,
extracts their names, locations, and basic capabilities from docstrings and comments.
Registers them in a flexible registry without hardcoding types.

This system allows the LCEL orchestration to discover available agents dynamically.
"""

import os
import ast
import json
from typing import List, Dict, Any
from pathlib import Path
from datetime import datetime

class AgentRegistry:
    """
    Flexible registry for discovered LCEL agents and traps.
    Supports dynamic loading and capability extraction.
    """
    def __init__(self):
        self.agents: List[Dict[str, Any]] = []
        from collections import defaultdict
        self.capabilities_index: Dict[str, List[str]] = defaultdict(list)

    def scan_directory(self, directory: str) -> None:
        """
        Scan the directory for Python files and discover agent classes.
        """
        directory_path = Path(directory)
        for py_file in directory_path.rglob("*.py"):
            self._parse_file(py_file)

    def _parse_file(self, file_path: Path) -> None:
        """
        Parse a single Python file for agent/trap classes and @tool functions.
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                source = f.read()
            tree = ast.parse(source)
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    if self._is_agent_class(node):
                        agent_info = self._extract_agent_info(node, file_path)
                        self.agents.append(agent_info)
                        self._index_capabilities(agent_info)
                elif isinstance(node, ast.FunctionDef):
                    if self._is_tool_function(node):
                        agent_info = self._extract_tool_info(node, file_path)
                        self.agents.append(agent_info)
                        self._index_capabilities(agent_info)
        except SyntaxError as e:
            print(f"Warning: Syntax error in {file_path}: {e}")
        except Exception as e:
            print(f"Warning: Could not parse {file_path}: {e}")

    def _is_agent_class(self, node: ast.ClassDef) -> bool:
        """
        Determine if a class definition is an agent or trap.
        Looks for keywords in name, decorators, or base classes.
        """
        # Check class name for keywords
        if any(keyword in node.name for keyword in ['Agent', 'Trap', 'LCEL', 'Consensus', 'Evolution']):
            return True
        # Check for @tool decorator
        for decorator in node.decorator_list:
            if isinstance(decorator, ast.Name) and decorator.id == 'tool':
                return True
        # Check base classes for agent-like names
        for base in node.bases:
            if isinstance(base, ast.Name) and any(keyword in base.id for keyword in ['Agent', 'Trap']):
                return True
        return False

    def _is_tool_function(self, node: ast.FunctionDef) -> bool:
        """
        Determine if a function definition has @tool decorator.
        """
        for decorator in node.decorator_list:
            if isinstance(decorator, ast.Name) and decorator.id == 'tool':
                return True
        return False

    def _extract_tool_info(self, node: ast.FunctionDef, file_path: Path) -> Dict[str, Any]:
        """
        Extract information from a @tool function definition.
        """
        docstring = ast.get_docstring(node)
        capabilities = self._parse_capabilities(docstring)
        return {
            'name': node.name,
            'file': str(file_path),
            'line': node.lineno,
            'docstring': docstring,
            'capabilities': capabilities,
            'type': 'tool_function',
            'is_trap': 'trap' in node.name.lower(),
            'is_agent': 'agent' in node.name.lower(),
            'is_tool': True
        }

    def _extract_agent_info(self, node: ast.ClassDef, file_path: Path) -> Dict[str, Any]:
        """
        Extract information from a class definition.
        """
        docstring = ast.get_docstring(node)
        capabilities = self._parse_capabilities(docstring)
        return {
            'name': node.name,
            'file': str(file_path),
            'line': node.lineno,
            'docstring': docstring,
            'capabilities': capabilities,
            'type': self._classify_type(node.name),
            'is_trap': 'Trap' in node.name,
            'is_agent': 'Agent' in node.name,
            'is_tool': False
        }

    def _classify_type(self, class_name: str) -> str:
        """
        Classify the agent type based on name.
        """
        if 'Consensus' in class_name:
            return 'consensus'
        if 'Evolution' in class_name:
            return 'evolution'
        if 'Orchestration' in class_name:
            return 'orchestration'
        if 'Regression' in class_name:
            return 'regression'
        if 'Team' in class_name:
            return 'team'
        return 'general'

    def _parse_capabilities(self, docstring: str) -> List[str]:
        """
        Parse capabilities from docstring and code patterns.
        Extract actual functional capabilities, not just keywords.
        """
        if not docstring:
            return []

        capabilities = set()
        lines = docstring.split('\n')

        # Extract specific action verbs and capabilities
        capability_patterns = {
            'analyze': ['analyze', 'analyzes', 'analysis', 'inspect'],
            'generate': ['generate', 'creates', 'builds', 'produces'],
            'mutate': ['mutate', 'evolve', 'modify', 'transform'],
            'consensus': ['consensus', 'vote', 'agreement', 'voting'],
            'trace': ['trace', 'track', 'monitor', 'observe'],
            'orchestrate': ['orchestrate', 'coordinate', 'manage', 'route'],
            'parse': ['parse', 'parser', 'parsing', 'syntax'],
            'emit': ['emit', 'generate', 'output', 'produce'],
            'template': ['template', 'generic', 'instantiate'],
            'regression': ['regression', 'test', 'failure', 'error'],
            'validation': ['validate', 'verify', 'check', 'ensure']
        }

        for line in lines:
            line_lower = line.lower().strip()
            for capability, patterns in capability_patterns.items():
                if any(pattern in line_lower for pattern in patterns):
                    capabilities.add(capability)

        return list(capabilities)

    def _index_capabilities(self, agent_info: Dict[str, Any]) -> None:
        """
        Index agents by their capabilities for quick lookup.
        """
        for cap in agent_info['capabilities']:
            self.capabilities_index[cap].append(agent_info['name'])

    def get_agents(self) -> List[Dict[str, Any]]:
        """
        Get all discovered agents.
        """
        return self.agents

    def get_agents_by_capability(self, capability: str) -> List[Dict[str, Any]]:
        """
        Get full agent info by capability, not just names.
        """
        matching_agents = []
        for agent in self.agents:
            if capability in agent.get('capabilities', []):
                matching_agents.append(agent)
        return matching_agents

    def get_routing_table(self) -> Dict[str, List[str]]:
        """
        Get complete routing table for failure pattern matching.
        """
        routing_table = {}
        for agent in self.agents:
            for capability in agent.get('capabilities', []):
                if capability not in routing_table:
                    routing_table[capability] = []
                routing_table[capability].append(agent['name'])
        return routing_table

    def export_agent_registry(self, filepath: str) -> None:
        """
        Export agent registry to JSON for orchestration engine.
        """
        registry_data = {
            'agents': self.agents,
            'routing_table': self.get_routing_table(),
            'discovery_timestamp': datetime.now().isoformat(),
            'total_agents': len(self.agents)
        }

        with open(filepath, 'w') as f:
            json.dump(registry_data, f, indent=2)

    def print_registry(self) -> None:
        """
        Print the registry in a readable format.
        """
        print("Discovered LCEL Agents and Traps:")
        for agent in self.agents:
            print(f"- {agent['name']} ({agent['type']}) in {agent['file']}:{agent['line']}")
            if agent['capabilities']:
                print(f"  Capabilities: {', '.join(agent['capabilities'])}")
            print()

def main():
    """
    Main function to demonstrate the discovery system.
    """
    registry = AgentRegistry()
    # Since we're running from the regression-tests directory, scan current directory
    registry.scan_directory(".")
    registry.print_registry()
    print(f"Total agents discovered: {len(registry.agents)}")

    # Export registry for orchestration engine
    registry.export_agent_registry("agent_registry.json")
    print("Agent registry exported to agent_registry.json")

    # Print routing table
    routing_table = registry.get_routing_table()
    print(f"\nRouting table has {len(routing_table)} capabilities:")
    for capability, agents in routing_table.items():
        print(f"  {capability}: {', '.join(agents)}")

if __name__ == "__main__":
    main()