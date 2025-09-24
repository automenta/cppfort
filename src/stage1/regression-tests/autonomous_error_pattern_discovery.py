#!/usr/bin/env python3
"""
Autonomous Error Pattern Discovery System - Enables proper LCEL trap to discover new error patterns.
Learns from failures, generates new analysis tools, and improves pattern recognition autonomously.
"""

import asyncio
import json
import time
import uuid
import re
import ast
import statistics
from pathlib import Path
from typing import Dict, Any, List, Optional, Union, Callable, Set, Tuple, Pattern
from dataclasses import dataclass, field
from datetime import datetime
from collections import defaultdict, Counter, deque
from enum import Enum
import threading
import hashlib

# Import existing systems
try:
    from self_generating_mutation_engine import get_self_generating_mutation_engine, MutationType
    from adaptive_expertise_weighting import get_adaptive_expertise_engine, TaskType, PerformanceOutcome
    from shared_state_manager import get_shared_state_manager
    from agent_communication_protocol import get_communication_protocol, AgentMessage, MessageType
    from flexible_consensus_builder import get_flexible_consensus_builder
    INTEGRATION_AVAILABLE = True
except ImportError:
    INTEGRATION_AVAILABLE = False

class ErrorPatternType(str, Enum):
    """Types of error patterns that can be discovered"""
    SYNTAX_ERROR = "syntax_error"
    TEMPLATE_ERROR = "template_error"
    NAMESPACE_ERROR = "namespace_error"
    TYPE_ERROR = "type_error"
    INITIALIZATION_ERROR = "initialization_error"
    COMPILATION_ERROR = "compilation_error"
    PARSER_ERROR = "parser_error"
    SEMANTIC_ERROR = "semantic_error"
    UNKNOWN_ERROR = "unknown_error"

class PatternConfidence(str, Enum):
    """Confidence levels for discovered patterns"""
    HIGH = "high"        # > 0.8
    MEDIUM = "medium"    # 0.5 - 0.8
    LOW = "low"          # 0.2 - 0.5
    EXPERIMENTAL = "experimental"  # < 0.2

@dataclass
class DiscoveredErrorPattern:
    """A newly discovered error pattern"""
    pattern_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    pattern_name: str = ""
    pattern_type: ErrorPatternType = ErrorPatternType.UNKNOWN_ERROR

    # Pattern definition
    error_signature: str = ""  # Key signature that identifies this error
    code_patterns: List[str] = field(default_factory=list)  # Common code patterns that trigger this
    error_message_patterns: List[Pattern] = field(default_factory=list)  # Regex patterns for error messages
    contextual_clues: Dict[str, Any] = field(default_factory=dict)

    # Pattern statistics
    occurrences: int = 0
    successful_fixes: int = 0
    confidence_score: float = 0.0
    false_positive_rate: float = 0.0

    # Learning data
    examples: List[Dict[str, Any]] = field(default_factory=list)  # Examples that match this pattern
    counter_examples: List[Dict[str, Any]] = field(default_factory=list)  # Examples that don't match
    fix_strategies: List[Dict[str, Any]] = field(default_factory=list)

    # Discovery metadata
    discovered_by: str = "autonomous_discovery"
    discovered_at: float = field(default_factory=time.time)
    last_updated: float = field(default_factory=time.time)
    validation_status: str = "pending"  # pending, validated, deprecated

@dataclass
class ErrorAnalysisContext:
    """Context for error analysis"""
    cpp2_code: str
    error_message: str
    file_path: str
    compilation_context: Dict[str, Any] = field(default_factory=dict)

    # Analysis results
    identified_patterns: List[str] = field(default_factory=list)
    suggested_fixes: List[Dict[str, Any]] = field(default_factory=list)
    confidence_scores: Dict[str, float] = field(default_factory=dict)

class PatternExtractionEngine:
    """Extracts patterns from error data autonomously"""

    def __init__(self):
        self.text_patterns = {}
        self.code_structures = {}
        self.error_message_clusters = defaultdict(list)

    def extract_patterns_from_failure(self, error_context: ErrorAnalysisContext) -> List[DiscoveredErrorPattern]:
        """Extract potential patterns from a failure case"""

        patterns = []

        # Extract error message patterns
        error_msg_patterns = self._extract_error_message_patterns(error_context.error_message)

        # Extract code structure patterns
        code_structure_patterns = self._extract_code_structure_patterns(error_context.cpp2_code)

        # Extract contextual patterns
        contextual_patterns = self._extract_contextual_patterns(error_context)

        # Combine into discovered patterns
        for i, (msg_pattern, code_pattern, context_pattern) in enumerate(zip(error_msg_patterns, code_structure_patterns, contextual_patterns)):
            pattern = DiscoveredErrorPattern(
                pattern_name=f"auto_discovered_{int(time.time())}_{i}",
                pattern_type=self._infer_error_type(error_context),
                error_signature=self._generate_error_signature(error_context),
                code_patterns=code_pattern,
                error_message_patterns=[re.compile(msg_pattern, re.IGNORECASE)],
                contextual_clues=context_pattern,
                occurrences=1,
                examples=[{
                    "code": error_context.cpp2_code,
                    "error": error_context.error_message,
                    "context": error_context.compilation_context
                }]
            )
            patterns.append(pattern)

        return patterns

    def _extract_error_message_patterns(self, error_message: str) -> List[str]:
        """Extract patterns from error messages"""

        patterns = []

        # Common error message structures
        common_patterns = [
            r"error: (.+?) at line (\d+)",
            r"(.+?): (.+?) not found",
            r"template (.+?) error",
            r"parse error: (.+?)",
            r"undefined (.+?): (.+?)",
            r"syntax error (.+?) near (.+?)"
        ]

        # Try to match common patterns
        for pattern in common_patterns:
            if re.search(pattern, error_message, re.IGNORECASE):
                patterns.append(pattern)

        # Extract custom patterns by analyzing error structure
        words = error_message.split()
        if len(words) > 2:
            # Create patterns based on key error words
            key_words = ["error", "template", "struct", "namespace", "undefined", "syntax"]
            for key_word in key_words:
                if key_word in error_message.lower():
                    # Create a flexible pattern around the key word
                    pattern = self._create_flexible_pattern_around_keyword(error_message, key_word)
                    if pattern:
                        patterns.append(pattern)

        return patterns if patterns else [r".*" + re.escape(error_message[:20]) + r".*"]

    def _create_flexible_pattern_around_keyword(self, error_message: str, keyword: str) -> str:
        """Create a flexible regex pattern around a keyword"""

        # Find the keyword position
        lower_message = error_message.lower()
        keyword_pos = lower_message.find(keyword.lower())

        if keyword_pos == -1:
            return ""

        # Extract surrounding context
        start = max(0, keyword_pos - 20)
        end = min(len(error_message), keyword_pos + len(keyword) + 20)
        context = error_message[start:end]

        # Create flexible pattern
        # Replace specific names/numbers with wildcards
        pattern = re.sub(r'\b\w+\b', lambda m: r'\w+' if m.group() != keyword else keyword, context)
        pattern = re.sub(r'\d+', r'\\d+', pattern)

        return pattern

    def _extract_code_structure_patterns(self, cpp2_code: str) -> List[List[str]]:
        """Extract structural patterns from Cpp2 code"""

        patterns = []

        # Basic structural patterns
        code_lines = cpp2_code.strip().split('\n')

        structural_elements = []

        for line in code_lines:
            line = line.strip()
            if not line or line.startswith('//'):
                continue

            # Identify structural elements
            if 'template' in line:
                structural_elements.append('template_declaration')
            if 'struct' in line:
                structural_elements.append('struct_declaration')
            if 'class' in line:
                structural_elements.append('class_declaration')
            if 'namespace' in line:
                structural_elements.append('namespace_declaration')
            if '{' in line:
                structural_elements.append('block_start')
            if '}' in line:
                structural_elements.append('block_end')

        # Look for common problematic patterns
        problematic_patterns = []

        # Template followed by struct/class pattern
        for i in range(len(structural_elements) - 1):
            if (structural_elements[i] == 'template_declaration' and
                structural_elements[i + 1] in ['struct_declaration', 'class_declaration']):
                problematic_patterns.append('template_followed_by_struct_class')

        patterns.append(structural_elements)
        patterns.append(problematic_patterns)

        return [patterns]

    def _extract_contextual_patterns(self, error_context: ErrorAnalysisContext) -> List[Dict[str, Any]]:
        """Extract contextual patterns from the error context"""

        context_patterns = []

        pattern = {
            "file_type": Path(error_context.file_path).suffix if error_context.file_path else ".cpp2",
            "code_length": len(error_context.cpp2_code),
            "line_count": len(error_context.cpp2_code.split('\n')),
            "has_templates": "template" in error_context.cpp2_code.lower(),
            "has_namespaces": "namespace" in error_context.cpp2_code.lower(),
            "compilation_context": error_context.compilation_context
        }

        context_patterns.append(pattern)
        return context_patterns

    def _infer_error_type(self, error_context: ErrorAnalysisContext) -> ErrorPatternType:
        """Infer error type from context"""

        error_msg = error_context.error_message.lower()
        code = error_context.cpp2_code.lower()

        if "template" in error_msg or "template" in code:
            return ErrorPatternType.TEMPLATE_ERROR
        elif "syntax" in error_msg or "parse" in error_msg:
            return ErrorPatternType.SYNTAX_ERROR
        elif "namespace" in error_msg or "namespace" in code:
            return ErrorPatternType.NAMESPACE_ERROR
        elif "type" in error_msg:
            return ErrorPatternType.TYPE_ERROR
        elif "initialization" in error_msg or "uninitialized" in error_msg:
            return ErrorPatternType.INITIALIZATION_ERROR
        elif "compile" in error_msg:
            return ErrorPatternType.COMPILATION_ERROR
        elif "semantic" in error_msg:
            return ErrorPatternType.SEMANTIC_ERROR
        else:
            return ErrorPatternType.UNKNOWN_ERROR

    def _generate_error_signature(self, error_context: ErrorAnalysisContext) -> str:
        """Generate a unique signature for the error"""

        # Create signature from error message and code structure
        error_words = error_context.error_message.split()[:5]  # First 5 words
        code_keywords = []

        for keyword in ["template", "struct", "class", "namespace", "typedef"]:
            if keyword in error_context.cpp2_code.lower():
                code_keywords.append(keyword)

        signature_parts = error_words + code_keywords
        signature = "_".join(signature_parts)

        # Create hash for uniqueness
        signature_hash = hashlib.md5(signature.encode()).hexdigest()[:8]

        return f"{signature}_{signature_hash}"

class PatternValidationEngine:
    """Validates discovered patterns through testing and feedback"""

    def __init__(self):
        self.validation_history = {}
        self.validation_lock = threading.RLock()

    async def validate_pattern(self, pattern: DiscoveredErrorPattern, test_cases: List[ErrorAnalysisContext]) -> float:
        """Validate a discovered pattern against test cases"""

        with self.validation_lock:
            if not test_cases:
                return 0.0

            true_positives = 0
            false_positives = 0
            true_negatives = 0
            false_negatives = 0

            for test_case in test_cases:
                predicted_match = await self._pattern_matches(pattern, test_case)
                actual_error_type = self._infer_actual_error_type(test_case)

                expected_match = (actual_error_type == pattern.pattern_type)

                if predicted_match and expected_match:
                    true_positives += 1
                elif predicted_match and not expected_match:
                    false_positives += 1
                elif not predicted_match and expected_match:
                    false_negatives += 1
                else:
                    true_negatives += 1

            # Calculate validation metrics
            total_cases = len(test_cases)
            accuracy = (true_positives + true_negatives) / total_cases if total_cases > 0 else 0.0
            precision = true_positives / (true_positives + false_positives) if (true_positives + false_positives) > 0 else 0.0
            recall = true_positives / (true_positives + false_negatives) if (true_positives + false_negatives) > 0 else 0.0

            # F1 score as overall validation score
            validation_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0

            # Update pattern confidence
            pattern.confidence_score = validation_score
            pattern.false_positive_rate = false_positives / total_cases if total_cases > 0 else 0.0
            pattern.validation_status = "validated" if validation_score > 0.6 else "experimental"

            # Store validation results
            self.validation_history[pattern.pattern_id] = {
                "validation_score": validation_score,
                "accuracy": accuracy,
                "precision": precision,
                "recall": recall,
                "test_cases_count": total_cases,
                "validated_at": time.time()
            }

            return validation_score

    async def _pattern_matches(self, pattern: DiscoveredErrorPattern, test_case: ErrorAnalysisContext) -> bool:
        """Check if a pattern matches a test case"""

        # Check error message patterns
        for error_pattern in pattern.error_message_patterns:
            if error_pattern.search(test_case.error_message):
                return True

        # Check code patterns
        for code_pattern in pattern.code_patterns:
            if isinstance(code_pattern, str) and code_pattern in test_case.cpp2_code:
                return True

        # Check contextual clues
        if pattern.contextual_clues:
            context_match_count = 0
            total_context_clues = len(pattern.contextual_clues)

            test_context = {
                "has_templates": "template" in test_case.cpp2_code.lower(),
                "has_namespaces": "namespace" in test_case.cpp2_code.lower(),
                "code_length": len(test_case.cpp2_code),
                "line_count": len(test_case.cpp2_code.split('\n'))
            }

            for clue_key, clue_value in pattern.contextual_clues.items():
                if clue_key in test_context and test_context[clue_key] == clue_value:
                    context_match_count += 1

            # Pattern matches if most contextual clues match
            if context_match_count >= total_context_clues * 0.6:
                return True

        return False

    def _infer_actual_error_type(self, test_case: ErrorAnalysisContext) -> ErrorPatternType:
        """Infer the actual error type from test case (for validation)"""

        # This would ideally use ground truth, but for now use the same inference logic
        error_msg = test_case.error_message.lower()

        if "template" in error_msg:
            return ErrorPatternType.TEMPLATE_ERROR
        elif "syntax" in error_msg or "parse" in error_msg:
            return ErrorPatternType.SYNTAX_ERROR
        elif "namespace" in error_msg:
            return ErrorPatternType.NAMESPACE_ERROR
        elif "type" in error_msg:
            return ErrorPatternType.TYPE_ERROR
        else:
            return ErrorPatternType.UNKNOWN_ERROR

class DynamicToolGenerator:
    """Generates new analysis tools based on discovered patterns"""

    def __init__(self):
        self.generated_tools = {}
        self.tool_performance = defaultdict(list)

    async def generate_tool_for_pattern(self, pattern: DiscoveredErrorPattern) -> Optional[Callable]:
        """Generate a new analysis tool for a discovered pattern"""

        if pattern.confidence_score < 0.3:
            return None  # Don't generate tools for low-confidence patterns

        tool_name = f"analyze_{pattern.pattern_type}_{pattern.pattern_id[:8]}"

        # Generate tool implementation
        tool_code = self._generate_tool_implementation(pattern, tool_name)

        try:
            # Create the tool function dynamically
            exec(tool_code, globals())
            tool_function = globals()[tool_name]

            # Store generated tool
            self.generated_tools[pattern.pattern_id] = {
                "tool_name": tool_name,
                "tool_function": tool_function,
                "pattern": pattern,
                "generated_at": time.time(),
                "usage_count": 0
            }

            return tool_function

        except Exception as e:
            print(f"Error generating tool for pattern {pattern.pattern_id}: {e}")
            return None

    def _generate_tool_implementation(self, pattern: DiscoveredErrorPattern, tool_name: str) -> str:
        """Generate the implementation code for a tool"""

        # Generate pattern matching logic
        pattern_checks = []

        for error_pattern in pattern.error_message_patterns:
            pattern_checks.append(f'    if re.search(r"{error_pattern.pattern}", error_message, re.IGNORECASE): matches.append("error_message")')

        for code_pattern in pattern.code_patterns:
            if isinstance(code_pattern, str):
                pattern_checks.append(f'    if "{code_pattern}" in cpp2_code.lower(): matches.append("code_structure")')

        # Generate fix strategies
        fix_strategies = []
        for fix_strategy in pattern.fix_strategies[:3]:  # Top 3 strategies
            strategy_desc = fix_strategy.get("description", "Apply pattern-specific fix")
            fix_strategies.append(f'        "{strategy_desc}"')

        pattern_check_code = '\n'.join(pattern_checks) if pattern_checks else '    matches.append("generic")'
        fix_strategies_code = ',\n'.join(fix_strategies) if fix_strategies else '        "Apply general fix for this error pattern"'

        tool_code = f'''
def {tool_name}(cpp2_code: str, error_message: str):
    """
    Analyzes {pattern.pattern_type} errors - Auto-generated tool
    Pattern: {pattern.pattern_name}
    Confidence: {pattern.confidence_score:.2f}

    Args:
        cpp2_code (str): The Cpp2 source code with issues
        error_message (str): The error message from compilation

    Returns:
        str: Analysis and suggested fix for the error
    """
    import re

    matches = []

{pattern_check_code}

    if matches:
        analysis = {{
            "error_type": "{pattern.pattern_type}",
            "pattern_detected": "{pattern.pattern_name}",
            "confidence": {pattern.confidence_score:.2f},
            "matches": matches,
            "suggested_fixes": [
{fix_strategies_code}
            ]
        }}
    else:
        analysis = {{
            "error_type": "no_pattern_match",
            "pattern_detected": "none",
            "confidence": 0.0,
            "matches": [],
            "suggested_fixes": ["No specific fix available for this pattern"]
        }}

    return f"""
Auto-Generated Analysis ({pattern.pattern_type}):
- Pattern: {pattern.pattern_name}
- Matches: {{matches}}
- Confidence: {{analysis['confidence']:.2f}}
- Error: {{error_message}}

Suggested Fixes:
{{chr(10).join(analysis['suggested_fixes'])}}
"""
'''

        return tool_code

    def get_tool_for_pattern(self, pattern_id: str) -> Optional[Callable]:
        """Get the generated tool for a pattern"""
        tool_info = self.generated_tools.get(pattern_id)
        return tool_info["tool_function"] if tool_info else None

    def record_tool_usage(self, pattern_id: str, success: bool, performance_metrics: Dict[str, float]):
        """Record tool usage and performance"""
        if pattern_id in self.generated_tools:
            self.generated_tools[pattern_id]["usage_count"] += 1
            self.tool_performance[pattern_id].append({
                "success": success,
                "metrics": performance_metrics,
                "timestamp": time.time()
            })

class AutonomousErrorPatternDiscovery:
    """
    Main system for autonomous error pattern discovery in proper LCEL trap.
    Discovers patterns, validates them, and generates new analysis tools automatically.
    """

    def __init__(self):
        self.pattern_extractor = PatternExtractionEngine()
        self.pattern_validator = PatternValidationEngine()
        self.tool_generator = DynamicToolGenerator()

        # Pattern storage
        self.discovered_patterns: Dict[str, DiscoveredErrorPattern] = {}
        self.pattern_lock = threading.RLock()

        # Learning data
        self.error_history: deque = deque(maxlen=1000)  # Last 1000 errors
        self.success_feedback: Dict[str, List[Dict[str, Any]]] = defaultdict(list)

        # Integration with other systems
        if INTEGRATION_AVAILABLE:
            self.state_manager = get_shared_state_manager()
            self.mutation_engine = get_self_generating_mutation_engine()
            self.expertise_engine = get_adaptive_expertise_engine()
        else:
            self.state_manager = None
            self.mutation_engine = None
            self.expertise_engine = None

        # Background learning
        self.learning_active = True
        asyncio.create_task(self._background_pattern_learning())

        # Load existing patterns
        self._load_existing_patterns()

    def _load_existing_patterns(self):
        """Load existing discovered patterns from storage"""
        try:
            if self.state_manager:
                patterns_data = self.state_manager.get_state("error_patterns.discovered", default={})

                for pattern_id, pattern_data in patterns_data.items():
                    pattern = DiscoveredErrorPattern(
                        pattern_id=pattern_id,
                        pattern_name=pattern_data.get("pattern_name", ""),
                        pattern_type=ErrorPatternType(pattern_data.get("pattern_type", "unknown_error")),
                        error_signature=pattern_data.get("error_signature", ""),
                        code_patterns=pattern_data.get("code_patterns", []),
                        contextual_clues=pattern_data.get("contextual_clues", {}),
                        occurrences=pattern_data.get("occurrences", 0),
                        successful_fixes=pattern_data.get("successful_fixes", 0),
                        confidence_score=pattern_data.get("confidence_score", 0.0),
                        discovered_at=pattern_data.get("discovered_at", time.time())
                    )

                    # Recreate regex patterns
                    error_msg_patterns = pattern_data.get("error_message_patterns", [])
                    pattern.error_message_patterns = [re.compile(p, re.IGNORECASE) for p in error_msg_patterns]

                    self.discovered_patterns[pattern_id] = pattern

        except Exception as e:
            print(f"Pattern loading error: {e}")

    def _save_patterns(self):
        """Save discovered patterns to persistent storage"""
        try:
            if self.state_manager:
                patterns_data = {}

                for pattern_id, pattern in self.discovered_patterns.items():
                    patterns_data[pattern_id] = {
                        "pattern_name": pattern.pattern_name,
                        "pattern_type": pattern.pattern_type,
                        "error_signature": pattern.error_signature,
                        "code_patterns": pattern.code_patterns,
                        "error_message_patterns": [p.pattern for p in pattern.error_message_patterns],
                        "contextual_clues": pattern.contextual_clues,
                        "occurrences": pattern.occurrences,
                        "successful_fixes": pattern.successful_fixes,
                        "confidence_score": pattern.confidence_score,
                        "discovered_at": pattern.discovered_at,
                        "last_updated": pattern.last_updated
                    }

                self.state_manager.set_state(
                    "error_patterns.discovered",
                    patterns_data,
                    "autonomous_error_discovery",
                    {"save_timestamp": time.time(), "pattern_count": len(patterns_data)}
                )

        except Exception as e:
            print(f"Pattern saving error: {e}")

    async def discover_patterns_from_error(self, error_context: ErrorAnalysisContext) -> List[DiscoveredErrorPattern]:
        """Discover new patterns from an error case"""

        print(f"🔍 Discovering patterns from error: {error_context.error_message[:50]}...")

        # Add to error history
        self.error_history.append({
            "context": error_context,
            "timestamp": time.time()
        })

        # Extract potential patterns
        candidate_patterns = self.pattern_extractor.extract_patterns_from_failure(error_context)

        discovered_patterns = []

        with self.pattern_lock:
            for candidate in candidate_patterns:
                # Check if similar pattern already exists
                existing_pattern = self._find_similar_pattern(candidate)

                if existing_pattern:
                    # Update existing pattern
                    existing_pattern.occurrences += 1
                    existing_pattern.examples.append({
                        "code": error_context.cpp2_code,
                        "error": error_context.error_message,
                        "context": error_context.compilation_context
                    })
                    existing_pattern.last_updated = time.time()

                    # Recalculate confidence based on frequency
                    existing_pattern.confidence_score = min(0.9, existing_pattern.occurrences * 0.1)

                    discovered_patterns.append(existing_pattern)
                else:
                    # Add new pattern
                    self.discovered_patterns[candidate.pattern_id] = candidate
                    discovered_patterns.append(candidate)

        # Generate tools for high-confidence patterns
        for pattern in discovered_patterns:
            if pattern.confidence_score > 0.5:
                tool = await self.tool_generator.generate_tool_for_pattern(pattern)
                if tool:
                    print(f"   🔧 Generated new analysis tool for pattern: {pattern.pattern_name}")

        # Save patterns
        self._save_patterns()

        print(f"   📊 Discovered {len(discovered_patterns)} patterns")

        return discovered_patterns

    def _find_similar_pattern(self, candidate: DiscoveredErrorPattern) -> Optional[DiscoveredErrorPattern]:
        """Find similar existing pattern"""

        for existing_pattern in self.discovered_patterns.values():
            # Check error signature similarity
            if existing_pattern.error_signature == candidate.error_signature:
                return existing_pattern

            # Check pattern type and contextual similarity
            if (existing_pattern.pattern_type == candidate.pattern_type and
                self._calculate_contextual_similarity(existing_pattern, candidate) > 0.7):
                return existing_pattern

        return None

    def _calculate_contextual_similarity(self, pattern1: DiscoveredErrorPattern, pattern2: DiscoveredErrorPattern) -> float:
        """Calculate similarity between two patterns based on context"""

        similarity_scores = []

        # Code pattern similarity
        common_code_patterns = set(pattern1.code_patterns) & set(pattern2.code_patterns)
        total_code_patterns = set(pattern1.code_patterns) | set(pattern2.code_patterns)

        if total_code_patterns:
            code_similarity = len(common_code_patterns) / len(total_code_patterns)
            similarity_scores.append(code_similarity)

        # Contextual clue similarity
        common_clues = set(pattern1.contextual_clues.keys()) & set(pattern2.contextual_clues.keys())
        total_clues = set(pattern1.contextual_clues.keys()) | set(pattern2.contextual_clues.keys())

        if total_clues:
            clue_similarity = len(common_clues) / len(total_clues)
            similarity_scores.append(clue_similarity)

        return statistics.mean(similarity_scores) if similarity_scores else 0.0

    async def analyze_error_with_discovered_patterns(self, error_context: ErrorAnalysisContext) -> Dict[str, Any]:
        """Analyze an error using all discovered patterns"""

        analysis_results = {
            "matching_patterns": [],
            "confidence_scores": {},
            "suggested_fixes": [],
            "pattern_coverage": 0.0
        }

        # Test against all discovered patterns
        for pattern_id, pattern in self.discovered_patterns.items():
            if pattern.confidence_score > 0.3:  # Only use reasonably confident patterns
                matches = await self.pattern_validator._pattern_matches(pattern, error_context)

                if matches:
                    analysis_results["matching_patterns"].append({
                        "pattern_id": pattern_id,
                        "pattern_name": pattern.pattern_name,
                        "pattern_type": pattern.pattern_type,
                        "confidence": pattern.confidence_score
                    })
                    analysis_results["confidence_scores"][pattern_id] = pattern.confidence_score

                    # Add fix strategies from this pattern
                    for fix_strategy in pattern.fix_strategies:
                        if fix_strategy not in analysis_results["suggested_fixes"]:
                            analysis_results["suggested_fixes"].append(fix_strategy)

        # Calculate overall pattern coverage
        if self.discovered_patterns:
            analysis_results["pattern_coverage"] = len(analysis_results["matching_patterns"]) / len(self.discovered_patterns)

        return analysis_results

    async def provide_feedback(self, pattern_id: str, success: bool, fix_applied: str = None):
        """Provide feedback on pattern effectiveness"""

        if pattern_id not in self.discovered_patterns:
            return

        pattern = self.discovered_patterns[pattern_id]

        if success:
            pattern.successful_fixes += 1
            if fix_applied:
                # Add successful fix strategy
                fix_strategy = {
                    "description": fix_applied,
                    "success_count": 1,
                    "added_at": time.time()
                }
                pattern.fix_strategies.append(fix_strategy)

        # Recalculate confidence based on success rate
        if pattern.occurrences > 0:
            success_rate = pattern.successful_fixes / pattern.occurrences
            pattern.confidence_score = min(0.95, success_rate * 0.8 + pattern.confidence_score * 0.2)

        pattern.last_updated = time.time()

        # Store feedback
        self.success_feedback[pattern_id].append({
            "success": success,
            "fix_applied": fix_applied,
            "timestamp": time.time()
        })

        self._save_patterns()

    async def _background_pattern_learning(self):
        """Background task for continuous pattern learning and improvement"""

        while self.learning_active:
            try:
                # Validate patterns with recent error history
                if len(self.error_history) > 10:
                    recent_errors = list(self.error_history)[-50:]  # Last 50 errors
                    test_cases = [error_data["context"] for error_data in recent_errors]

                    for pattern_id, pattern in list(self.discovered_patterns.items()):
                        if pattern.validation_status == "pending":
                            validation_score = await self.pattern_validator.validate_pattern(pattern, test_cases)
                            print(f"🧪 Validated pattern {pattern.pattern_name}: {validation_score:.2f}")

                # Clean up low-quality patterns
                patterns_to_remove = []
                for pattern_id, pattern in self.discovered_patterns.items():
                    if (pattern.confidence_score < 0.1 and
                        pattern.occurrences < 2 and
                        (time.time() - pattern.discovered_at) > 7 * 24 * 3600):  # Older than 7 days
                        patterns_to_remove.append(pattern_id)

                for pattern_id in patterns_to_remove:
                    del self.discovered_patterns[pattern_id]
                    print(f"🗑️  Removed low-quality pattern: {pattern_id}")

                # Generate improvement mutations if integrated
                if self.mutation_engine and len(self.discovered_patterns) > 5:
                    await self._generate_improvement_mutations()

                await asyncio.sleep(3600)  # Run every hour

            except Exception as e:
                print(f"Background learning error: {e}")
                await asyncio.sleep(3600)

    async def _generate_improvement_mutations(self):
        """Generate mutations to improve error pattern discovery"""

        if not INTEGRATION_AVAILABLE:
            return

        # Request mutations for improving error pattern discovery
        mutations = await self.mutation_engine.request_agent_mutations(
            "error_pattern_discovery",
            {
                "discovered_patterns": len(self.discovered_patterns),
                "high_confidence_patterns": len([p for p in self.discovered_patterns.values() if p.confidence_score > 0.7]),
                "recent_error_count": len(self.error_history),
                "improvement_needed": True
            }
        )

        if mutations:
            print(f"🧬 Generated {len(mutations)} improvement mutations for error pattern discovery")

    def get_discovery_summary(self) -> Dict[str, Any]:
        """Get summary of error pattern discovery activity"""

        high_confidence_patterns = [p for p in self.discovered_patterns.values() if p.confidence_score > 0.7]
        validated_patterns = [p for p in self.discovered_patterns.values() if p.validation_status == "validated"]

        pattern_types = Counter([p.pattern_type for p in self.discovered_patterns.values()])

        return {
            "total_discovered_patterns": len(self.discovered_patterns),
            "high_confidence_patterns": len(high_confidence_patterns),
            "validated_patterns": len(validated_patterns),
            "generated_tools": len(self.tool_generator.generated_tools),
            "error_history_size": len(self.error_history),
            "pattern_type_distribution": dict(pattern_types),
            "average_confidence": statistics.mean([p.confidence_score for p in self.discovered_patterns.values()]) if self.discovered_patterns else 0.0,
            "learning_active": self.learning_active
        }

# Global instance
_autonomous_error_discovery = None

def get_autonomous_error_discovery() -> AutonomousErrorPatternDiscovery:
    """Get singleton autonomous error discovery system"""
    global _autonomous_error_discovery
    if _autonomous_error_discovery is None:
        _autonomous_error_discovery = AutonomousErrorPatternDiscovery()
    return _autonomous_error_discovery

# Convenience functions for integration with proper LCEL trap
async def discover_error_patterns(cpp2_code: str, error_message: str, file_path: str = "") -> List[DiscoveredErrorPattern]:
    """Discover error patterns from a failure case"""
    discovery_system = get_autonomous_error_discovery()
    error_context = ErrorAnalysisContext(
        cpp2_code=cpp2_code,
        error_message=error_message,
        file_path=file_path
    )
    return await discovery_system.discover_patterns_from_error(error_context)

async def analyze_with_discovered_patterns(cpp2_code: str, error_message: str, file_path: str = "") -> Dict[str, Any]:
    """Analyze error using all discovered patterns"""
    discovery_system = get_autonomous_error_discovery()
    error_context = ErrorAnalysisContext(
        cpp2_code=cpp2_code,
        error_message=error_message,
        file_path=file_path
    )
    return await discovery_system.analyze_error_with_discovered_patterns(error_context)

async def provide_pattern_feedback(pattern_id: str, success: bool, fix_applied: str = None):
    """Provide feedback on pattern effectiveness"""
    discovery_system = get_autonomous_error_discovery()
    await discovery_system.provide_feedback(pattern_id, success, fix_applied)

if __name__ == "__main__":
    # Test the autonomous error pattern discovery system
    async def test_error_discovery():
        discovery_system = AutonomousErrorPatternDiscovery()

        # Simulate discovering patterns from test errors
        test_errors = [
            {
                "code": "template <typename T> struct MyStruct { T value; };",
                "error": "Parse error: struct not allowed after template declaration",
                "file": "test1.cpp2"
            },
            {
                "code": "template <class U> union MyUnion { int a; float b; };",
                "error": "Template error: union declaration not supported",
                "file": "test2.cpp2"
            },
            {
                "code": "namespace ns { template <typename T> class MyClass {}; }",
                "error": "Namespace error: template inside namespace not parsed correctly",
                "file": "test3.cpp2"
            }
        ]

        for i, error in enumerate(test_errors):
            error_context = ErrorAnalysisContext(
                cpp2_code=error["code"],
                error_message=error["error"],
                file_path=error["file"]
            )

            patterns = await discovery_system.discover_patterns_from_error(error_context)
            print(f"Test {i+1}: Discovered {len(patterns)} patterns")

            # Test analysis with discovered patterns
            analysis = await discovery_system.analyze_error_with_discovered_patterns(error_context)
            print(f"  Analysis: {len(analysis['matching_patterns'])} matching patterns")

        # Get summary
        summary = discovery_system.get_discovery_summary()
        print(f"Discovery summary: {summary}")

    asyncio.run(test_error_discovery())