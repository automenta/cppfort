#!/usr/bin/env python3
"""
Flexible Agent Capability Registry - Dynamic Type Inference System

Builds agent types dynamically from discovered patterns rather than hardcoded classifications.
Creates flexible capability-based routing without predetermined agent types.
"""

import os
import ast
import json
from typing import List, Dict, Any, Set, Optional, Tuple
from pathlib import Path
from datetime import datetime
from collections import defaultdict, Counter
import re

class FlexibleAgentRegistry:
    """
    Flexible registry that dynamically infers agent types from capabilities and patterns.
    No hardcoded types - all classifications emerge from actual agent behavior.
    """

    def __init__(self):
        self.agents: List[Dict[str, Any]] = []
        self.capability_patterns: Dict[str, Set[str]] = defaultdict(set)
        self.dynamic_types: Dict[str, Dict[str, Any]] = {}
        self.type_inference_rules: Dict[str, float] = {}

    def scan_directory(self, directory: str) -> None:
        """Scan directory and build flexible registry with dynamic type inference"""
        directory_path = Path(directory)
        for py_file in directory_path.rglob("*.py"):
            self._parse_file_flexible(py_file)

        # After scanning all files, perform dynamic type inference
        self._infer_agent_types()
        self._build_capability_clusters()

    def _parse_file_flexible(self, file_path: Path) -> None:
        """Parse file with flexible pattern extraction"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                source = f.read()
            tree = ast.parse(source)

            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    if self._is_agent_class_flexible(node):
                        agent_info = self._extract_agent_info_flexible(node, file_path, source)
                        if agent_info:
                            self.agents.append(agent_info)
                            self._update_capability_patterns(agent_info)

                elif isinstance(node, ast.FunctionDef):
                    if self._is_tool_function_flexible(node):
                        agent_info = self._extract_tool_info_flexible(node, file_path, source)
                        if agent_info:
                            self.agents.append(agent_info)
                            self._update_capability_patterns(agent_info)

        except (SyntaxError, Exception) as e:
            print(f"Warning: Could not parse {file_path}: {e}")

    def _is_agent_class_flexible(self, node: ast.ClassDef) -> bool:
        """Flexible agent class detection using multiple signals"""
        signals = []

        # Name-based signals (more flexible than hardcoded)
        name_signals = ['agent', 'trap', 'builder', 'engine', 'system', 'iterator',
                       'orchestr', 'consensus', 'evolution', 'registry']
        if any(signal in node.name.lower() for signal in name_signals):
            signals.append(0.6)

        # Decorator-based signals
        for decorator in node.decorator_list:
            if isinstance(decorator, ast.Name):
                if decorator.id in ['tool', 'agent', 'trap']:
                    signals.append(0.8)

        # Base class signals
        for base in node.bases:
            if isinstance(base, ast.Name):
                base_signals = ['agent', 'trap', 'builder', 'state', 'config']
                if any(signal in base.id.lower() for signal in base_signals):
                    signals.append(0.7)

        # Method-based signals (check for agent-like methods)
        method_signals = ['execute', 'run', 'process', 'analyze', 'build', 'generate']
        for item in node.body:
            if isinstance(item, ast.FunctionDef):
                if any(signal in item.name.lower() for signal in method_signals):
                    signals.append(0.4)

        # Return True if total signal strength is above threshold
        return sum(signals) >= 0.8 if signals else False

    def _is_tool_function_flexible(self, node: ast.FunctionDef) -> bool:
        """Flexible tool function detection"""
        # @tool decorator
        for decorator in node.decorator_list:
            if isinstance(decorator, ast.Name) and decorator.id == 'tool':
                return True

        # Function name patterns
        tool_patterns = ['analyze_', 'generate_', 'process_', 'build_', 'create_']
        if any(node.name.startswith(pattern) for pattern in tool_patterns):
            return True

        return False

    def _extract_agent_info_flexible(self, node: ast.ClassDef, file_path: Path, source: str) -> Optional[Dict[str, Any]]:
        """Extract agent info with flexible capability and pattern analysis"""
        docstring = ast.get_docstring(node)

        # Extract capabilities from multiple sources
        capabilities = self._extract_capabilities_flexible(docstring, node, source)

        # Extract behavioral patterns
        behavior_patterns = self._extract_behavior_patterns(node, source)

        # Extract domain context
        domain_context = self._extract_domain_context(docstring, node, source)

        agent_info = {
            'name': node.name,
            'file': str(file_path),
            'line': node.lineno,
            'docstring': docstring,
            'capabilities': list(capabilities),
            'behavior_patterns': behavior_patterns,
            'domain_context': domain_context,
            'type': 'flexible_pending',  # Will be inferred later
            'is_trap': self._detect_trap_pattern(node.name, docstring, source),
            'is_agent': self._detect_agent_pattern(node.name, docstring, source),
            'is_tool': False,
            'complexity_score': self._calculate_complexity_score(node),
            'interaction_patterns': self._extract_interaction_patterns(node, source)
        }

        return agent_info

    def _extract_tool_info_flexible(self, node: ast.FunctionDef, file_path: Path, source: str) -> Optional[Dict[str, Any]]:
        """Extract tool info with flexible analysis"""
        docstring = ast.get_docstring(node)
        capabilities = self._extract_capabilities_flexible(docstring, node, source)

        return {
            'name': node.name,
            'file': str(file_path),
            'line': node.lineno,
            'docstring': docstring,
            'capabilities': list(capabilities),
            'behavior_patterns': ['tool_function'],
            'domain_context': self._extract_domain_context(docstring, node, source),
            'type': 'tool_function',
            'is_trap': 'trap' in node.name.lower(),
            'is_agent': False,
            'is_tool': True,
            'complexity_score': self._calculate_complexity_score(node),
            'interaction_patterns': ['synchronous_call']
        }

    def _extract_capabilities_flexible(self, docstring: str, node: ast.AST, source: str) -> Set[str]:
        """Extract capabilities using multiple flexible methods"""
        capabilities = set()

        # Method 1: Docstring analysis (enhanced)
        if docstring:
            capabilities.update(self._parse_docstring_capabilities(docstring))

        # Method 2: Method name analysis
        if isinstance(node, ast.ClassDef):
            for item in node.body:
                if isinstance(item, ast.FunctionDef):
                    capabilities.update(self._infer_capabilities_from_method_name(item.name))

        # Method 3: Source code pattern analysis
        capabilities.update(self._analyze_source_patterns(node, source))

        return capabilities

    def _parse_docstring_capabilities(self, docstring: str) -> Set[str]:
        """Enhanced docstring capability extraction"""
        capabilities = set()
        if not docstring:
            return capabilities

        # Enhanced capability patterns with more comprehensive coverage
        capability_patterns = {
            'analyze': r'analyz[es]?|inspect[s]?|examin[es]?|investiga[tes]?',
            'generate': r'generat[es]?|creat[es]?|build[s]?|produc[es]?|construct[s]?',
            'mutate': r'mutat[es]?|evolv[es]?|modif[yi]|transform[s]?|alter[s]?',
            'consensus': r'consensus|vote[s]?|agreement|voting|decid[es]?|consolidat[es]?',
            'trace': r'trac[es]?|track[s]?|monitor[s]?|observ[es]?|watch[es]?',
            'orchestrate': r'orchestrat[es]?|coordinat[es]?|manag[es]?|route[s]?|dispatch[es]?',
            'parse': r'pars[es]?|parsing|syntax|tokeniz[es]?|lex[es]?',
            'emit': r'emit[s]?|generat[es]?|output[s]?|produc[es]?|render[s]?',
            'template': r'templat[es]?|generic[s]?|instantiat[es]?|substitut[es]?',
            'regression': r'regression|test[s]?|failure[s]?|error[s]?|bug[s]?|fix[es]?',
            'validation': r'validat[es]?|verif[yi]|check[s]?|ensur[es]?|confirm[s]?',
            'optimize': r'optimi[zs][es]?|improv[es]?|enhanc[es]?|refin[es]?',
            'learn': r'learn[s]?|adapt[s]?|train[s]?|discover[s]?',
            'plan': r'plan[s]?|schedul[es]?|strateg[yi]|design[s]?',
            'execute': r'execut[es]?|run[s]?|perform[s]?|carry|conduct[s]?'
        }

        text_lower = docstring.lower()
        for capability, pattern in capability_patterns.items():
            if re.search(pattern, text_lower):
                capabilities.add(capability)

        return capabilities

    def _infer_capabilities_from_method_name(self, method_name: str) -> Set[str]:
        """Infer capabilities from method names"""
        capabilities = set()
        name_lower = method_name.lower()

        capability_prefixes = {
            'analyze': ['analyze', 'inspect', 'examine'],
            'generate': ['generate', 'create', 'build', 'make'],
            'parse': ['parse', 'tokenize', 'lex'],
            'emit': ['emit', 'output', 'render', 'produce'],
            'validate': ['validate', 'verify', 'check'],
            'execute': ['execute', 'run', 'perform'],
            'mutate': ['mutate', 'evolve', 'modify'],
            'orchestrate': ['orchestrate', 'coordinate', 'manage'],
            'trace': ['trace', 'track', 'monitor']
        }

        for capability, prefixes in capability_prefixes.items():
            if any(name_lower.startswith(prefix) for prefix in prefixes):
                capabilities.add(capability)

        return capabilities

    def _analyze_source_patterns(self, node: ast.AST, source: str) -> Set[str]:
        """Analyze source code patterns for capability hints"""
        capabilities = set()

        # Extract relevant source section around the node
        lines = source.split('\n')
        start_line = getattr(node, 'lineno', 1) - 1
        end_line = start_line + 50  # Look at reasonable context

        relevant_source = '\n'.join(lines[start_line:end_line]).lower()

        # Pattern-based capability detection
        if 'async' in relevant_source and 'await' in relevant_source:
            capabilities.add('orchestrate')

        if 'subprocess' in relevant_source or 'run(' in relevant_source:
            capabilities.add('execute')

        if 'json.dump' in relevant_source or 'json.load' in relevant_source:
            capabilities.add('validate')

        if 'ast.parse' in relevant_source or 'ast.walk' in relevant_source:
            capabilities.add('parse')

        if 'llm' in relevant_source or 'model' in relevant_source:
            capabilities.add('analyze')

        return capabilities

    def _extract_behavior_patterns(self, node: ast.AST, source: str) -> List[str]:
        """Extract behavioral patterns from code structure"""
        patterns = []

        if isinstance(node, ast.ClassDef):
            # Check for state management
            if any(isinstance(item, ast.Assign) for item in node.body):
                patterns.append('stateful')
            else:
                patterns.append('stateless')

            # Check for async patterns
            if any(isinstance(item, ast.AsyncFunctionDef) for item in node.body):
                patterns.append('async_capable')

            # Check for method complexity
            method_count = sum(1 for item in node.body if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)))
            if method_count > 5:
                patterns.append('complex')
            elif method_count > 2:
                patterns.append('moderate')
            else:
                patterns.append('simple')

        return patterns

    def _extract_domain_context(self, docstring: str, node: ast.AST, source: str) -> List[str]:
        """Extract domain-specific context"""
        domains = set()

        # Domain keywords from docstring
        if docstring:
            domain_keywords = {
                'cpp2': ['cpp2', 'template', 'class', 'struct'],
                'compilation': ['compile', 'transpile', 'emit', 'syntax'],
                'testing': ['test', 'regression', 'failure', 'bug'],
                'consensus': ['consensus', 'vote', 'agreement', 'team'],
                'evolution': ['evolution', 'mutate', 'iterate', 'learn'],
                'orchestration': ['orchestrate', 'coordinate', 'workflow', 'pipeline']
            }

            docstring_lower = docstring.lower()
            for domain, keywords in domain_keywords.items():
                if any(keyword in docstring_lower for keyword in keywords):
                    domains.add(domain)

        return list(domains)

    def _detect_trap_pattern(self, name: str, docstring: str, source: str) -> bool:
        """Detect trap pattern flexibly"""
        trap_indicators = ['trap' in name.lower()]
        if docstring:
            trap_indicators.append('trap' in docstring.lower())
        trap_indicators.append('capture' in source.lower() or 'execute_trap' in source.lower())
        return any(trap_indicators)

    def _detect_agent_pattern(self, name: str, docstring: str, source: str) -> bool:
        """Detect agent pattern flexibly"""
        agent_indicators = ['agent' in name.lower()]
        if docstring:
            agent_indicators.append(any(word in docstring.lower() for word in ['agent', 'analyze', 'process']))
        return any(agent_indicators)

    def _calculate_complexity_score(self, node: ast.AST) -> float:
        """Calculate complexity score for routing decisions"""
        if isinstance(node, ast.ClassDef):
            method_count = sum(1 for item in node.body if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)))
            return min(1.0, method_count / 10.0)  # Normalize to 0-1 range
        else:
            return 0.3  # Default for functions

    def _extract_interaction_patterns(self, node: ast.AST, source: str) -> List[str]:
        """Extract how agents interact"""
        patterns = []

        if 'async' in source and 'await' in source:
            patterns.append('async_interaction')
        if 'subprocess' in source:
            patterns.append('external_process')
        if 'json' in source:
            patterns.append('data_exchange')
        if 'llm' in source.lower() or 'model' in source.lower():
            patterns.append('llm_interaction')

        return patterns

    def _update_capability_patterns(self, agent_info: Dict[str, Any]) -> None:
        """Update global capability patterns for type inference"""
        for capability in agent_info['capabilities']:
            self.capability_patterns[capability].add(agent_info['name'])

    def _infer_agent_types(self) -> None:
        """Dynamically infer agent types from discovered patterns"""
        # Cluster agents by capability similarity
        capability_clusters = self._build_capability_clusters()

        # Infer types from clusters
        for cluster_id, cluster_agents in capability_clusters.items():
            cluster_type = self._infer_cluster_type(cluster_agents)

            # Update agent types
            for agent_name in cluster_agents:
                for agent in self.agents:
                    if agent['name'] == agent_name:
                        agent['type'] = cluster_type
                        agent['cluster_id'] = cluster_id

        # Create dynamic type definitions
        self._create_dynamic_type_definitions()

    def _build_capability_clusters(self) -> Dict[str, List[str]]:
        """Build clusters of agents with similar capabilities"""
        from itertools import combinations

        # Calculate capability similarity matrix
        agent_names = [agent['name'] for agent in self.agents]
        agent_capabilities = {agent['name']: set(agent['capabilities']) for agent in self.agents}

        # Simple clustering based on capability overlap
        clusters = {}
        cluster_id = 0
        processed = set()

        for agent_name in agent_names:
            if agent_name in processed:
                continue

            # Find similar agents
            similar_agents = [agent_name]
            agent_caps = agent_capabilities[agent_name]

            for other_name in agent_names:
                if other_name != agent_name and other_name not in processed:
                    other_caps = agent_capabilities[other_name]
                    # Calculate Jaccard similarity
                    if agent_caps and other_caps:
                        similarity = len(agent_caps.intersection(other_caps)) / len(agent_caps.union(other_caps))
                        if similarity >= 0.3:  # Similarity threshold
                            similar_agents.append(other_name)

            clusters[f"cluster_{cluster_id}"] = similar_agents
            processed.update(similar_agents)
            cluster_id += 1

        return clusters

    def _infer_cluster_type(self, cluster_agents: List[str]) -> str:
        """Infer type name for a cluster of agents"""
        # Get common capabilities across cluster
        cluster_capabilities = []
        for agent_name in cluster_agents:
            for agent in self.agents:
                if agent['name'] == agent_name:
                    cluster_capabilities.extend(agent['capabilities'])

        # Find most common capabilities
        capability_counts = Counter(cluster_capabilities)
        top_capabilities = [cap for cap, count in capability_counts.most_common(3)]

        # Generate type name from top capabilities
        if 'consensus' in top_capabilities:
            return 'consensus_type'
        elif 'evolution' in top_capabilities or 'mutate' in top_capabilities:
            return 'evolution_type'
        elif 'orchestrate' in top_capabilities:
            return 'orchestration_type'
        elif 'parse' in top_capabilities and 'emit' in top_capabilities:
            return 'transpiler_type'
        elif 'analyze' in top_capabilities and 'regression' in top_capabilities:
            return 'analysis_type'
        elif 'template' in top_capabilities:
            return 'template_type'
        else:
            return f"capability_type_{'-'.join(top_capabilities[:2])}"

    def _create_dynamic_type_definitions(self) -> None:
        """Create dynamic type definitions based on discovered patterns"""
        for agent in self.agents:
            agent_type = agent.get('type', 'unknown')
            if agent_type not in self.dynamic_types:
                self.dynamic_types[agent_type] = {
                    'common_capabilities': [],
                    'behavior_patterns': [],
                    'domain_contexts': [],
                    'complexity_range': (0.0, 1.0),
                    'agents': []
                }

            self.dynamic_types[agent_type]['agents'].append(agent['name'])

        # Calculate type characteristics
        for type_name, type_def in self.dynamic_types.items():
            type_agents = [agent for agent in self.agents if agent.get('type') == type_name]

            if type_agents:
                # Common capabilities (appear in >50% of type agents)
                all_capabilities = []
                for agent in type_agents:
                    all_capabilities.extend(agent['capabilities'])
                capability_counts = Counter(all_capabilities)
                threshold = len(type_agents) * 0.5
                type_def['common_capabilities'] = [
                    cap for cap, count in capability_counts.items() if count >= threshold
                ]

                # Common behavior patterns
                all_behaviors = []
                for agent in type_agents:
                    all_behaviors.extend(agent.get('behavior_patterns', []))
                behavior_counts = Counter(all_behaviors)
                type_def['behavior_patterns'] = [
                    behavior for behavior, count in behavior_counts.most_common(3)
                ]

                # Complexity range
                complexities = [agent.get('complexity_score', 0.0) for agent in type_agents]
                type_def['complexity_range'] = (min(complexities), max(complexities))

    def get_dynamic_routing_table(self) -> Dict[str, Any]:
        """Get flexible routing table based on discovered patterns"""
        routing_table = {
            'capability_routing': defaultdict(list),
            'type_routing': defaultdict(list),
            'pattern_routing': defaultdict(list),
            'complexity_routing': defaultdict(list)
        }

        for agent in self.agents:
            agent_name = agent['name']

            # Capability-based routing
            for capability in agent['capabilities']:
                routing_table['capability_routing'][capability].append(agent_name)

            # Type-based routing
            agent_type = agent.get('type', 'unknown')
            routing_table['type_routing'][agent_type].append(agent_name)

            # Pattern-based routing
            for pattern in agent.get('behavior_patterns', []):
                routing_table['pattern_routing'][pattern].append(agent_name)

            # Complexity-based routing
            complexity = agent.get('complexity_score', 0.0)
            if complexity < 0.3:
                routing_table['complexity_routing']['simple'].append(agent_name)
            elif complexity < 0.7:
                routing_table['complexity_routing']['moderate'].append(agent_name)
            else:
                routing_table['complexity_routing']['complex'].append(agent_name)

        return dict(routing_table)

    def export_flexible_registry(self, filepath: str) -> None:
        """Export flexible registry with all dynamic information"""
        registry_data = {
            'agents': self.agents,
            'dynamic_types': self.dynamic_types,
            'routing_table': self.get_dynamic_routing_table(),
            'capability_patterns': {k: list(v) for k, v in self.capability_patterns.items()},
            'discovery_timestamp': datetime.now().isoformat(),
            'total_agents': len(self.agents),
            'total_dynamic_types': len(self.dynamic_types),
            'registry_type': 'flexible_dynamic'
        }

        with open(filepath, 'w') as f:
            json.dump(registry_data, f, indent=2)

    def print_flexible_registry(self) -> None:
        """Print the flexible registry"""
        print("Flexible LCEL Agent Registry (Dynamic Types):")
        print(f"Total agents: {len(self.agents)}")
        print(f"Dynamic types discovered: {len(self.dynamic_types)}")
        print()

        for type_name, type_def in self.dynamic_types.items():
            print(f"Type: {type_name}")
            print(f"  Agents: {', '.join(type_def['agents'])}")
            print(f"  Common capabilities: {', '.join(type_def['common_capabilities'])}")
            print(f"  Behavior patterns: {', '.join(type_def['behavior_patterns'])}")
            print(f"  Complexity range: {type_def['complexity_range']}")
            print()


def main():
    """Demonstrate the flexible registry system"""
    registry = FlexibleAgentRegistry()
    registry.scan_directory(".")
    registry.print_flexible_registry()

    # Export flexible registry
    registry.export_flexible_registry("flexible_agent_registry.json")
    print("Flexible agent registry exported to flexible_agent_registry.json")

    # Show routing capabilities
    routing = registry.get_dynamic_routing_table()
    print(f"\nFlexible routing table capabilities:")
    print(f"  Capability routes: {len(routing['capability_routing'])}")
    print(f"  Type routes: {len(routing['type_routing'])}")
    print(f"  Pattern routes: {len(routing['pattern_routing'])}")
    print(f"  Complexity routes: {len(routing['complexity_routing'])}")

if __name__ == "__main__":
    main()