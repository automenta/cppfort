"""Pattern analyzer for discovering agent specialization from test code.

Copyright (C) 2025 CppFort Trustless Compiler Project

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU Affero General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU Affero General Public License for more details.

You should have received a copy of the GNU Affero General Public License
along with this program.  If not, see <https://www.gnu.org/licenses/>.
"""

import ast
import json
from pathlib import Path
from typing import Dict, List, Set, Any, Optional, Tuple
from collections import defaultdict, Counter
import re
from .regional_isolation_bridge import RegionalIsolationBridge


class TestPattern:
    """Represents a discovered pattern in test code."""

    def __init__(self, pattern_type: str, name: str, complexity: float,
                 imports: Set[str], functions: List[str], keywords: Set[str]):
        self.pattern_type = pattern_type
        self.name = name
        self.complexity = complexity
        self.imports = imports
        self.functions = functions
        self.keywords = keywords
        self.files = []
        self.frequency = 0


class PatternAnalyzer:
    """Analyzes test patterns using AST without execution."""

    def __init__(self):
        # Initialize bridge to existing C++ regional isolation system
        self.regional_bridge = RegionalIsolationBridge()

        # Pattern keywords that indicate different specializations
        self.pattern_keywords = {
            'consensus': {'consensus', 'agreement', 'vote', 'majority', 'quorum', 'decision'},
            'communication': {'message', 'send', 'receive', 'protocol', 'channel', 'broadcast'},
            'resource': {'resource', 'allocation', 'memory', 'cpu', 'quota', 'capacity'},
            'error_handling': {'error', 'exception', 'fail', 'retry', 'fallback', 'recovery'},
            'monitoring': {'monitor', 'track', 'observe', 'metric', 'log', 'watch'},
            'coordination': {'coordinate', 'schedule', 'orchestrate', 'workflow', 'pipeline'},
            'adaptation': {'adapt', 'learn', 'evolve', 'optimize', 'improve', 'adjust'},
            'discovery': {'discover', 'find', 'search', 'detect', 'identify', 'scan'},
        }

        self.complexity_indicators = {
            'async', 'await', 'threading', 'multiprocessing', 'concurrent',
            'queue', 'lock', 'semaphore', 'event', 'condition',
            'exception', 'try', 'except', 'finally', 'with',
            'class', 'inheritance', 'decorator', 'metaclass',
            'lambda', 'generator', 'comprehension', 'contextmanager'
        }

    def analyze_tests(self, test_dir: str) -> Dict[str, Any]:
        """Analyze test patterns in directory without execution."""
        test_path = Path(test_dir)
        if not test_path.exists():
            return {'error': f'Test directory {test_dir} not found'}

        patterns = {}
        file_patterns = {}
        regional_analysis = {}

        python_files = list(test_path.glob("*.py"))
        if not python_files:
            return {'error': f'No Python files found in {test_dir}'}

        for test_file in python_files:
            try:
                # Use existing C++ regional decomposition for each file
                decomp_result = self.regional_bridge.decompose_file_into_regions(str(test_file))

                # Analyze pattern with regional context
                pattern = self._analyze_file(test_file)
                if pattern:
                    # Enhance pattern with regional isolation data
                    pattern['regional_isolation'] = {
                        'regions_created': decomp_result.regions_created,
                        'total_complexity': decomp_result.total_complexity,
                        'max_region_complexity': decomp_result.max_region_complexity,
                        'protected_patterns': decomp_result.protected_patterns,
                        'assumption_fraying': decomp_result.assumption_fraying_detected,
                        'validation_errors': decomp_result.validation_errors,
                        'regional_decomposition_success': decomp_result.success
                    }
                    patterns[test_file.name] = pattern
                    file_patterns[test_file.name] = pattern
                    regional_analysis[test_file.name] = decomp_result
            except Exception as e:
                patterns[test_file.name] = {'error': str(e)}

        # Discover clusters with regional context
        clusters = self._discover_clusters(file_patterns)

        # Calculate statistics enhanced with regional data
        stats = self._calculate_statistics(file_patterns, clusters)

        # Add regional isolation summary
        regional_summary = {
            'total_regions_created': sum(r.regions_created for r in regional_analysis.values() if r.success),
            'files_with_protected_patterns': len([r for r in regional_analysis.values() if r.protected_patterns]),
            'files_with_assumption_fraying': len([r for r in regional_analysis.values() if r.assumption_fraying_detected]),
            'average_complexity_per_file': sum(r.total_complexity for r in regional_analysis.values() if r.success) / max(1, len(regional_analysis)),
            'max_region_complexity_found': max((r.max_region_complexity for r in regional_analysis.values() if r.success), default=0)
        }

        return {
            'total_files': len(python_files),
            'analyzed_files': len([p for p in patterns.values() if 'error' not in p]),
            'file_patterns': patterns,
            'clusters': clusters,
            'statistics': stats,
            'regional_analysis_summary': regional_summary,
            'regional_decomposition_details': {k: v.__dict__ for k, v in regional_analysis.items()},
            'specialization_suggestions': self._suggest_specializations(clusters, stats)
        }

    def _analyze_file(self, file_path: Path) -> Optional[Dict[str, Any]]:
        """Analyze a single test file using AST."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            tree = ast.parse(content)

            # Extract patterns
            imports = self._extract_imports(tree)
            functions = self._extract_functions(tree)
            classes = self._extract_classes(tree)
            keywords = self._extract_keywords(content)
            complexity = self._calculate_complexity(tree, content)

            # Determine primary pattern type
            pattern_type = self._classify_pattern_type(imports, functions, keywords)

            return {
                'file_path': str(file_path),
                'pattern_type': pattern_type,
                'imports': list(imports),
                'functions': functions,
                'classes': classes,
                'keywords': list(keywords),
                'complexity_score': complexity,
                'line_count': len(content.split('\n')),
                'contains_async': self._contains_async(tree),
                'contains_classes': len(classes) > 0,
                'main_function': self._has_main_function(tree)
            }

        except SyntaxError as e:
            return {'error': f'Syntax error: {e}'}
        except Exception as e:
            return {'error': f'Analysis error: {e}'}

    def _extract_imports(self, tree: ast.AST) -> Set[str]:
        """Extract import names from AST."""
        imports = set()

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.add(alias.name.split('.')[0])  # Root module name
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    imports.add(node.module.split('.')[0])

        return imports

    def _extract_functions(self, tree: ast.AST) -> List[str]:
        """Extract function names from AST."""
        functions = []

        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                functions.append(node.name)
            elif isinstance(node, ast.AsyncFunctionDef):
                functions.append(f"async_{node.name}")

        return functions

    def _extract_classes(self, tree: ast.AST) -> List[str]:
        """Extract class names from AST."""
        classes = []

        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                classes.append(node.name)

        return classes

    def _extract_keywords(self, content: str) -> Set[str]:
        """Extract relevant keywords from file content."""
        keywords = set()
        content_lower = content.lower()

        # Extract words that might indicate specialization
        words = re.findall(r'\b[a-z_][a-z0-9_]*\b', content_lower)

        for word in words:
            for pattern_type, pattern_keywords in self.pattern_keywords.items():
                if word in pattern_keywords:
                    keywords.add(word)

        return keywords

    def _calculate_complexity(self, tree: ast.AST, content: str) -> float:
        """Calculate complexity score for the file."""
        complexity = 0.0
        content_lower = content.lower()

        # AST-based complexity
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                complexity += 1.0
            elif isinstance(node, ast.ClassDef):
                complexity += 2.0
            elif isinstance(node, ast.AsyncFunctionDef):
                complexity += 1.5
            elif isinstance(node, ast.Try):
                complexity += 0.5
            elif isinstance(node, ast.For) or isinstance(node, ast.While):
                complexity += 0.3
            elif isinstance(node, ast.If):
                complexity += 0.2

        # Keyword-based complexity
        for indicator in self.complexity_indicators:
            if indicator in content_lower:
                complexity += 0.1

        return min(complexity, 10.0)  # Cap at 10.0

    def _classify_pattern_type(self, imports: Set[str], functions: List[str],
                             keywords: Set[str]) -> str:
        """Classify the primary pattern type based on analysis."""
        scores = defaultdict(float)

        # Score based on keywords
        for word in keywords:
            for pattern_type, pattern_keywords in self.pattern_keywords.items():
                if word in pattern_keywords:
                    scores[pattern_type] += 1.0

        # Score based on imports
        import_patterns = {
            'communication': {'asyncio', 'threading', 'multiprocessing', 'queue'},
            'resource': {'psutil', 'resource', 'memory_profiler', 'sys'},
            'monitoring': {'logging', 'time', 'datetime', 'statistics'},
            'error_handling': {'traceback', 'logging', 'warnings'},
            'consensus': {'random', 'statistics', 'collections'},
            'coordination': {'asyncio', 'concurrent', 'threading', 'queue'},
        }

        for pattern_type, import_keywords in import_patterns.items():
            for imp in imports:
                if imp in import_keywords:
                    scores[pattern_type] += 0.5

        # Score based on function names
        for func in functions:
            func_lower = func.lower()
            for pattern_type, pattern_keywords in self.pattern_keywords.items():
                for keyword in pattern_keywords:
                    if keyword in func_lower:
                        scores[pattern_type] += 0.3

        # Return highest scoring pattern or 'general'
        if scores:
            return max(scores.items(), key=lambda x: x[1])[0]
        else:
            return 'general'

    def _contains_async(self, tree: ast.AST) -> bool:
        """Check if file contains async code."""
        for node in ast.walk(tree):
            if isinstance(node, (ast.AsyncFunctionDef, ast.Await)):
                return True
        return False

    def _has_main_function(self, tree: ast.AST) -> bool:
        """Check if file has main function or __main__ block."""
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name == 'main':
                return True
            elif isinstance(node, ast.If):
                # Check for if __name__ == '__main__'
                if (isinstance(node.test, ast.Compare) and
                    isinstance(node.test.left, ast.Name) and
                    node.test.left.id == '__name__'):
                    return True
        return False

    def _discover_clusters(self, file_patterns: Dict[str, Dict]) -> Dict[str, Any]:
        """Discover clusters of similar files."""
        clusters = defaultdict(list)

        # Group by pattern type
        for filename, pattern in file_patterns.items():
            if 'error' not in pattern:
                pattern_type = pattern.get('pattern_type', 'general')
                clusters[pattern_type].append({
                    'file': filename,
                    'complexity': pattern.get('complexity_score', 0),
                    'functions': len(pattern.get('functions', [])),
                    'classes': len(pattern.get('classes', [])),
                    'keywords': pattern.get('keywords', [])
                })

        # Calculate cluster statistics
        cluster_stats = {}
        for cluster_type, files in clusters.items():
            if files:
                complexities = [f['complexity'] for f in files]
                cluster_stats[cluster_type] = {
                    'file_count': len(files),
                    'files': [f['file'] for f in files],
                    'avg_complexity': sum(complexities) / len(complexities),
                    'total_functions': sum(f['functions'] for f in files),
                    'total_classes': sum(f['classes'] for f in files),
                    'common_keywords': self._find_common_keywords(files)
                }

        return cluster_stats

    def _find_common_keywords(self, files: List[Dict]) -> List[str]:
        """Find keywords common across files in cluster."""
        if not files:
            return []

        keyword_counts = Counter()
        for file_info in files:
            for keyword in file_info.get('keywords', []):
                keyword_counts[keyword] += 1

        # Return keywords that appear in at least 30% of files
        threshold = max(1, len(files) * 0.3)
        return [keyword for keyword, count in keyword_counts.items() if count >= threshold]

    def _calculate_statistics(self, file_patterns: Dict[str, Dict],
                            clusters: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate overall statistics."""
        valid_patterns = [p for p in file_patterns.values() if 'error' not in p]

        if not valid_patterns:
            return {'error': 'No valid patterns found'}

        complexities = [p.get('complexity_score', 0) for p in valid_patterns]
        line_counts = [p.get('line_count', 0) for p in valid_patterns]

        return {
            'total_valid_files': len(valid_patterns),
            'cluster_count': len(clusters),
            'avg_complexity': sum(complexities) / len(complexities) if complexities else 0,
            'max_complexity': max(complexities) if complexities else 0,
            'avg_line_count': sum(line_counts) / len(line_counts) if line_counts else 0,
            'async_files': len([p for p in valid_patterns if p.get('contains_async', False)]),
            'class_files': len([p for p in valid_patterns if p.get('contains_classes', False)]),
            'main_files': len([p for p in valid_patterns if p.get('main_function', False)]),
            'pattern_distribution': {
                cluster_type: stats['file_count']
                for cluster_type, stats in clusters.items()
            }
        }

    def _suggest_specializations(self, clusters: Dict[str, Any],
                               stats: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Suggest agent specializations based on analysis."""
        suggestions = []

        for cluster_type, cluster_info in clusters.items():
            if cluster_info['file_count'] >= 2:  # At least 2 files to suggest specialization
                effectiveness = min(1.0, cluster_info['file_count'] / 10.0)  # Scale with file count

                suggestion = {
                    'specialization_type': cluster_type,
                    'agent_count_needed': min(3, max(1, cluster_info['file_count'] // 3)),
                    'files_covered': cluster_info['files'],
                    'effectiveness_estimate': effectiveness,
                    'complexity_level': 'high' if cluster_info['avg_complexity'] > 5.0 else 'medium',
                    'key_capabilities': cluster_info['common_keywords'][:5],  # Top 5
                    'estimated_performance_gain': f"{int(effectiveness * 25)}%"
                }
                suggestions.append(suggestion)

        # Sort by effectiveness
        suggestions.sort(key=lambda x: x['effectiveness_estimate'], reverse=True)

        return suggestions