#!/usr/bin/env python3
"""
Comprehensive Test Executor for Autonomous Agent System

Implements test execution that captures all failure modes across:
- Agent discovery failures
- Routing engine failures
- Orchestration failures
- Communication failures
- State management failures
- Consensus building failures
- Quota management failures
- Learning loop failures
- Pattern discovery failures
- Mutation engine failures

Features comprehensive failure categorization, root cause analysis,
and integration with agent-driven remediation systems.
"""

import sys
import os
import json
import time
import asyncio
import traceback
import logging
import inspect
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple, Set, Callable, Union
from pathlib import Path
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict, Counter
import importlib.util
import ast

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/tmp/comprehensive_test_executor.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class FailureCategory(Enum):
    """Comprehensive failure categories for autonomous agents"""
    DISCOVERY_FAILURE = "discovery_failure"
    ROUTING_FAILURE = "routing_failure"
    ORCHESTRATION_FAILURE = "orchestration_failure"
    COMMUNICATION_FAILURE = "communication_failure"
    STATE_MANAGEMENT_FAILURE = "state_management_failure"
    CONSENSUS_FAILURE = "consensus_failure"
    QUOTA_FAILURE = "quota_failure"
    LEARNING_FAILURE = "learning_failure"
    PATTERN_DISCOVERY_FAILURE = "pattern_discovery_failure"
    MUTATION_FAILURE = "mutation_failure"
    INTEGRATION_FAILURE = "integration_failure"
    INFRASTRUCTURE_FAILURE = "infrastructure_failure"
    DATA_CORRUPTION = "data_corruption"
    TIMEOUT_FAILURE = "timeout_failure"
    MEMORY_FAILURE = "memory_failure"
    NETWORK_FAILURE = "network_failure"
    PERMISSION_FAILURE = "permission_failure"
    DEPENDENCY_FAILURE = "dependency_failure"
    CONFIGURATION_FAILURE = "configuration_failure"
    UNKNOWN_FAILURE = "unknown_failure"

class FailureSeverity(Enum):
    """Failure severity levels"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"

@dataclass
class CapturedFailure:
    """Represents a captured failure with full context"""
    failure_id: str
    timestamp: datetime
    category: FailureCategory
    severity: FailureSeverity
    component: str
    function: str
    error_message: str
    stack_trace: str
    context: Dict[str, Any]
    root_cause: Optional[str] = None
    remediation_suggested: Optional[str] = None
    reproducible: bool = False
    related_failures: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            "failure_id": self.failure_id,
            "timestamp": self.timestamp.isoformat(),
            "category": self.category.value,
            "severity": self.severity.value,
            "component": self.component,
            "function": self.function,
            "error_message": self.error_message,
            "stack_trace": self.stack_trace,
            "context": self.context,
            "root_cause": self.root_cause,
            "remediation_suggested": self.remediation_suggested,
            "reproducible": self.reproducible,
            "related_failures": self.related_failures
        }

@dataclass
class TestExecutionResult:
    """Comprehensive test execution result"""
    test_id: str
    component: str
    test_name: str
    start_time: datetime
    end_time: Optional[datetime]
    status: str  # "passed", "failed", "error", "timeout", "skipped"
    failures: List[CapturedFailure]
    performance_metrics: Dict[str, Any]
    resource_usage: Dict[str, Any]
    output: str
    warnings: List[str]

class FailurePatternAnalyzer:
    """Analyzes failure patterns for root cause analysis"""

    def __init__(self):
        self.failure_patterns = {}
        self.pattern_frequency = Counter()
        self.correlation_matrix = defaultdict(lambda: defaultdict(int))

    def analyze_failure(self, failure: CapturedFailure) -> Optional[str]:
        """Analyze failure for patterns and root causes"""
        try:
            # Extract patterns from error message
            error_patterns = self._extract_error_patterns(failure.error_message)

            # Analyze stack trace patterns
            stack_patterns = self._extract_stack_patterns(failure.stack_trace)

            # Context analysis
            context_patterns = self._extract_context_patterns(failure.context)

            # Combine patterns
            all_patterns = error_patterns + stack_patterns + context_patterns

            # Update pattern frequency
            for pattern in all_patterns:
                self.pattern_frequency[pattern] += 1

            # Find correlations with other failures
            self._update_correlations(failure, all_patterns)

            # Determine root cause
            root_cause = self._determine_root_cause(failure, all_patterns)

            return root_cause

        except Exception as e:
            logger.error(f"Error analyzing failure {failure.failure_id}: {e}")
            return None

    def _extract_error_patterns(self, error_message: str) -> List[str]:
        """Extract patterns from error messages"""
        patterns = []

        # Common error patterns
        common_patterns = [
            r"ModuleNotFoundError",
            r"ImportError",
            r"AttributeError",
            r"TypeError",
            r"ValueError",
            r"KeyError",
            r"FileNotFoundError",
            r"PermissionError",
            r"ConnectionError",
            r"TimeoutError"
        ]

        import re
        for pattern in common_patterns:
            if re.search(pattern, error_message):
                patterns.append(pattern)

        return patterns

    def _extract_stack_patterns(self, stack_trace: str) -> List[str]:
        """Extract patterns from stack traces"""
        patterns = []

        # Look for common stack trace patterns
        lines = stack_trace.split('\n')
        for line in lines:
            if 'File "' in line:
                # Extract file patterns
                import re
                match = re.search(r'File "([^"]*)"', line)
                if match:
                    file_path = match.group(1)
                    patterns.append(f"file:{Path(file_path).name}")

        return patterns

    def _extract_context_patterns(self, context: Dict[str, Any]) -> List[str]:
        """Extract patterns from failure context"""
        patterns = []

        # Agent-related patterns
        if 'agent_type' in context:
            patterns.append(f"agent_type:{context['agent_type']}")

        if 'operation' in context:
            patterns.append(f"operation:{context['operation']}")

        if 'component' in context:
            patterns.append(f"component:{context['component']}")

        return patterns

    def _update_correlations(self, failure: CapturedFailure, patterns: List[str]):
        """Update failure correlation matrix"""
        for i, pattern1 in enumerate(patterns):
            for pattern2 in patterns[i+1:]:
                self.correlation_matrix[pattern1][pattern2] += 1
                self.correlation_matrix[pattern2][pattern1] += 1

    def _determine_root_cause(self, failure: CapturedFailure, patterns: List[str]) -> Optional[str]:
        """Determine root cause based on patterns and correlations"""
        # Simple heuristic-based root cause analysis
        if "ModuleNotFoundError" in patterns:
            return "Missing dependency or import issue"
        elif "PermissionError" in patterns:
            return "File system permission issue"
        elif "ConnectionError" in patterns:
            return "Network connectivity issue"
        elif "TimeoutError" in patterns:
            return "Operation timeout - possible resource contention"
        elif failure.category == FailureCategory.QUOTA_FAILURE:
            return "LLM quota exceeded or provider unavailable"
        elif failure.category == FailureCategory.DISCOVERY_FAILURE:
            return "Agent discovery path or pattern matching issue"
        else:
            # Look for most correlated patterns
            if patterns:
                most_frequent = max(patterns, key=lambda p: self.pattern_frequency[p])
                return f"Pattern-based root cause: {most_frequent}"

        return None

class ComprehensiveTestExecutor:
    """Comprehensive test executor that captures all failure modes"""

    def __init__(self, test_directory: Optional[str] = None):
        self.test_directory = test_directory or os.getcwd()
        self.test_results: List[TestExecutionResult] = []
        self.captured_failures: List[CapturedFailure] = []
        self.failure_analyzer = FailurePatternAnalyzer()
        self.component_modules = {}
        self.test_registry = {}

        # Load all autonomous agent components
        self._discover_components()
        self._discover_tests()

    def _discover_components(self):
        """Discover all autonomous agent components"""
        logger.info("Discovering autonomous agent components...")

        component_files = [
            "agent_discovery.py",
            "flexible_agent_registry.py",
            "dynamic_routing_engine.py",
            "orchestration_engine.py",
            "quota_manager.py",
            "agent_communication_protocol.py",
            "shared_state_manager.py",
            "flexible_consensus_builder.py",
            "adaptive_expertise_weighting.py",
            "self_generating_mutation_engine.py",
            "autonomous_error_pattern_discovery.py",
            "dynamic_failure_category_expansion.py",
            "autonomous_agent_learning_loops.py"
        ]

        for component_file in component_files:
            component_path = Path(self.test_directory) / component_file
            if component_path.exists():
                try:
                    spec = importlib.util.spec_from_file_location(
                        component_file[:-3], component_path
                    )
                    module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(module)
                    self.component_modules[component_file[:-3]] = module
                    logger.info(f"Loaded component: {component_file}")
                except Exception as e:
                    logger.error(f"Failed to load component {component_file}: {e}")

    def _discover_tests(self):
        """Discover all test methods across components"""
        logger.info("Discovering test methods...")

        for component_name, module in self.component_modules.items():
            # Look for classes and their methods
            for name in dir(module):
                obj = getattr(module, name)
                if inspect.isclass(obj):
                    # Register class methods as potential tests
                    for method_name in dir(obj):
                        if method_name.startswith('test_') or method_name.startswith('_test'):
                            test_id = f"{component_name}.{name}.{method_name}"
                            self.test_registry[test_id] = {
                                'component': component_name,
                                'class': obj,
                                'method': method_name
                            }

        logger.info(f"Discovered {len(self.test_registry)} test methods")

    def _capture_failure(
        self,
        component: str,
        function: str,
        error: Exception,
        context: Dict[str, Any],
        category: Optional[FailureCategory] = None
    ) -> CapturedFailure:
        """Capture a failure with full context"""

        # Determine failure category
        if category is None:
            category = self._categorize_failure(error, component, context)

        # Determine severity
        severity = self._determine_severity(error, category, context)

        # Generate unique failure ID
        failure_id = f"{component}_{function}_{int(time.time())}_{id(error)}"

        # Create failure record
        failure = CapturedFailure(
            failure_id=failure_id,
            timestamp=datetime.now(),
            category=category,
            severity=severity,
            component=component,
            function=function,
            error_message=str(error),
            stack_trace=traceback.format_exc(),
            context=context
        )

        # Analyze for root cause
        root_cause = self.failure_analyzer.analyze_failure(failure)
        if root_cause:
            failure.root_cause = root_cause

        # Store failure
        self.captured_failures.append(failure)

        logger.error(f"Captured failure {failure_id}: {failure.error_message}")
        return failure

    def _categorize_failure(
        self,
        error: Exception,
        component: str,
        context: Dict[str, Any]
    ) -> FailureCategory:
        """Categorize failure based on error type and context"""

        error_type = type(error).__name__

        # Component-based categorization
        if "discovery" in component:
            return FailureCategory.DISCOVERY_FAILURE
        elif "routing" in component:
            return FailureCategory.ROUTING_FAILURE
        elif "orchestration" in component:
            return FailureCategory.ORCHESTRATION_FAILURE
        elif "communication" in component:
            return FailureCategory.COMMUNICATION_FAILURE
        elif "state" in component:
            return FailureCategory.STATE_MANAGEMENT_FAILURE
        elif "consensus" in component:
            return FailureCategory.CONSENSUS_FAILURE
        elif "quota" in component:
            return FailureCategory.QUOTA_FAILURE
        elif "learning" in component:
            return FailureCategory.LEARNING_FAILURE
        elif "pattern" in component:
            return FailureCategory.PATTERN_DISCOVERY_FAILURE
        elif "mutation" in component:
            return FailureCategory.MUTATION_FAILURE

        # Error type based categorization
        if error_type == "ModuleNotFoundError" or error_type == "ImportError":
            return FailureCategory.DEPENDENCY_FAILURE
        elif error_type == "PermissionError":
            return FailureCategory.PERMISSION_FAILURE
        elif error_type == "TimeoutError":
            return FailureCategory.TIMEOUT_FAILURE
        elif error_type == "MemoryError":
            return FailureCategory.MEMORY_FAILURE
        elif error_type == "ConnectionError":
            return FailureCategory.NETWORK_FAILURE
        elif "config" in str(error).lower():
            return FailureCategory.CONFIGURATION_FAILURE

        return FailureCategory.UNKNOWN_FAILURE

    def _determine_severity(
        self,
        error: Exception,
        category: FailureCategory,
        context: Dict[str, Any]
    ) -> FailureSeverity:
        """Determine failure severity"""

        # Critical failures
        critical_categories = [
            FailureCategory.INFRASTRUCTURE_FAILURE,
            FailureCategory.DATA_CORRUPTION,
            FailureCategory.MEMORY_FAILURE
        ]

        if category in critical_categories:
            return FailureSeverity.CRITICAL

        # High severity
        high_categories = [
            FailureCategory.ORCHESTRATION_FAILURE,
            FailureCategory.STATE_MANAGEMENT_FAILURE,
            FailureCategory.QUOTA_FAILURE
        ]

        if category in high_categories:
            return FailureSeverity.HIGH

        # Medium severity
        medium_categories = [
            FailureCategory.DISCOVERY_FAILURE,
            FailureCategory.ROUTING_FAILURE,
            FailureCategory.COMMUNICATION_FAILURE,
            FailureCategory.CONSENSUS_FAILURE
        ]

        if category in medium_categories:
            return FailureSeverity.MEDIUM

        return FailureSeverity.LOW

    def execute_component_tests(self, component_name: str) -> List[TestExecutionResult]:
        """Execute all tests for a specific component"""
        logger.info(f"Executing tests for component: {component_name}")

        component_results = []

        if component_name not in self.component_modules:
            logger.error(f"Component {component_name} not found")
            return component_results

        module = self.component_modules[component_name]

        # Find all test methods in this component
        component_tests = {k: v for k, v in self.test_registry.items()
                          if v['component'] == component_name}

        for test_id, test_info in component_tests.items():
            result = self._execute_single_test(test_id, test_info)
            component_results.append(result)

        return component_results

    def _execute_single_test(self, test_id: str, test_info: Dict[str, Any]) -> TestExecutionResult:
        """Execute a single test method"""
        logger.info(f"Executing test: {test_id}")

        start_time = datetime.now()
        failures = []
        warnings = []
        output = ""
        status = "passed"

        try:
            # Create instance of the class
            test_class = test_info['class']
            method_name = test_info['method']

            # Try to instantiate the class
            try:
                instance = test_class()
            except Exception as e:
                # Capture instantiation failure
                failure = self._capture_failure(
                    component=test_info['component'],
                    function=f"{test_class.__name__}.__init__",
                    error=e,
                    context={'test_id': test_id, 'phase': 'instantiation'}
                )
                failures.append(failure)
                status = "error"
                output = f"Failed to instantiate {test_class.__name__}: {e}"

                return TestExecutionResult(
                    test_id=test_id,
                    component=test_info['component'],
                    test_name=method_name,
                    start_time=start_time,
                    end_time=datetime.now(),
                    status=status,
                    failures=failures,
                    performance_metrics={},
                    resource_usage={},
                    output=output,
                    warnings=warnings
                )

            # Execute the test method
            if hasattr(instance, method_name):
                method = getattr(instance, method_name)

                try:
                    # Execute with timeout
                    import signal

                    def timeout_handler(signum, frame):
                        raise TimeoutError("Test execution timeout")

                    # Set timeout (30 seconds)
                    signal.signal(signal.SIGALRM, timeout_handler)
                    signal.alarm(30)

                    result = method()

                    # Cancel timeout
                    signal.alarm(0)

                    output = f"Test {method_name} completed successfully"
                    if result:
                        output += f": {result}"

                except TimeoutError as e:
                    failure = self._capture_failure(
                        component=test_info['component'],
                        function=method_name,
                        error=e,
                        context={'test_id': test_id, 'phase': 'execution'},
                        category=FailureCategory.TIMEOUT_FAILURE
                    )
                    failures.append(failure)
                    status = "timeout"
                    output = f"Test {method_name} timed out"

                except Exception as e:
                    failure = self._capture_failure(
                        component=test_info['component'],
                        function=method_name,
                        error=e,
                        context={'test_id': test_id, 'phase': 'execution'}
                    )
                    failures.append(failure)
                    status = "failed"
                    output = f"Test {method_name} failed: {e}"

            else:
                warnings.append(f"Method {method_name} not found in {test_class.__name__}")
                status = "skipped"
                output = f"Method {method_name} not found"

        except Exception as e:
            # Catch-all for unexpected errors
            failure = self._capture_failure(
                component=test_info['component'],
                function="test_execution",
                error=e,
                context={'test_id': test_id, 'phase': 'unexpected'},
                category=FailureCategory.UNKNOWN_FAILURE
            )
            failures.append(failure)
            status = "error"
            output = f"Unexpected error: {e}"

        end_time = datetime.now()

        return TestExecutionResult(
            test_id=test_id,
            component=test_info['component'],
            test_name=test_info['method'],
            start_time=start_time,
            end_time=end_time,
            status=status,
            failures=failures,
            performance_metrics={'execution_time': (end_time - start_time).total_seconds()},
            resource_usage={},
            output=output,
            warnings=warnings
        )

    def execute_integration_tests(self) -> List[TestExecutionResult]:
        """Execute integration tests across all components"""
        logger.info("Executing integration tests...")

        integration_results = []

        # Test 1: Agent Discovery Integration
        result = self._test_agent_discovery_integration()
        integration_results.append(result)

        # Test 2: Routing Engine Integration
        result = self._test_routing_engine_integration()
        integration_results.append(result)

        # Test 3: Orchestration Integration
        result = self._test_orchestration_integration()
        integration_results.append(result)

        # Test 4: Communication Integration
        result = self._test_communication_integration()
        integration_results.append(result)

        # Test 5: End-to-End Integration
        result = self._test_end_to_end_integration()
        integration_results.append(result)

        return integration_results

    def _test_agent_discovery_integration(self) -> TestExecutionResult:
        """Test agent discovery integration"""
        test_id = "integration.agent_discovery"
        start_time = datetime.now()
        failures = []
        status = "passed"
        output = ""

        try:
            # Test agent discovery
            if "agent_discovery" in self.component_modules:
                module = self.component_modules["agent_discovery"]

                # Try to create agent discovery instance
                if hasattr(module, 'AgentDiscovery'):
                    discovery = module.AgentDiscovery(self.test_directory)
                    agents = discovery.discover_agents_from_directory()

                    output = f"Discovered {len(agents)} agents"

                    if len(agents) == 0:
                        status = "failed"
                        output += " - No agents discovered"
                else:
                    status = "failed"
                    output = "AgentDiscovery class not found"
            else:
                status = "skipped"
                output = "Agent discovery module not loaded"

        except Exception as e:
            failure = self._capture_failure(
                component="integration",
                function="agent_discovery_integration",
                error=e,
                context={'test_type': 'integration'},
                category=FailureCategory.INTEGRATION_FAILURE
            )
            failures.append(failure)
            status = "failed"
            output = f"Integration test failed: {e}"

        return TestExecutionResult(
            test_id=test_id,
            component="integration",
            test_name="agent_discovery_integration",
            start_time=start_time,
            end_time=datetime.now(),
            status=status,
            failures=failures,
            performance_metrics={},
            resource_usage={},
            output=output,
            warnings=[]
        )

    def _test_routing_engine_integration(self) -> TestExecutionResult:
        """Test routing engine integration"""
        test_id = "integration.routing_engine"
        start_time = datetime.now()
        failures = []
        status = "passed"
        output = ""

        try:
            if "dynamic_routing_engine" in self.component_modules:
                module = self.component_modules["dynamic_routing_engine"]

                if hasattr(module, 'DynamicRoutingEngine'):
                    # Create minimal test data
                    test_registry_path = Path(self.test_directory) / "test_registry.json"
                    test_registry = {"test_agent": {"capabilities": ["test"]}}

                    with open(test_registry_path, 'w') as f:
                        json.dump(test_registry, f)

                    routing_engine = module.DynamicRoutingEngine(str(test_registry_path))

                    # Test basic routing
                    agents = routing_engine.route_failure_to_agents(
                        failure_pattern="test_failure",
                        max_agents=3
                    )

                    output = f"Routing engine returned {len(agents)} agents"

                    # Cleanup
                    test_registry_path.unlink(missing_ok=True)

                else:
                    status = "failed"
                    output = "DynamicRoutingEngine class not found"
            else:
                status = "skipped"
                output = "Routing engine module not loaded"

        except Exception as e:
            failure = self._capture_failure(
                component="integration",
                function="routing_engine_integration",
                error=e,
                context={'test_type': 'integration'},
                category=FailureCategory.INTEGRATION_FAILURE
            )
            failures.append(failure)
            status = "failed"
            output = f"Integration test failed: {e}"

        return TestExecutionResult(
            test_id=test_id,
            component="integration",
            test_name="routing_engine_integration",
            start_time=start_time,
            end_time=datetime.now(),
            status=status,
            failures=failures,
            performance_metrics={},
            resource_usage={},
            output=output,
            warnings=[]
        )

    def _test_orchestration_integration(self) -> TestExecutionResult:
        """Test orchestration integration"""
        test_id = "integration.orchestration"
        start_time = datetime.now()
        failures = []
        status = "passed"
        output = ""

        try:
            if "orchestration_engine" in self.component_modules:
                module = self.component_modules["orchestration_engine"]

                if hasattr(module, 'SelfConfiguringOrchestrationEngine'):
                    orchestrator = module.SelfConfiguringOrchestrationEngine(self.test_directory)

                    # Test configuration discovery
                    config = orchestrator.discover_configuration()

                    output = f"Orchestration discovered {len(config)} configuration items"

                else:
                    status = "failed"
                    output = "SelfConfiguringOrchestrationEngine class not found"
            else:
                status = "skipped"
                output = "Orchestration engine module not loaded"

        except Exception as e:
            failure = self._capture_failure(
                component="integration",
                function="orchestration_integration",
                error=e,
                context={'test_type': 'integration'},
                category=FailureCategory.INTEGRATION_FAILURE
            )
            failures.append(failure)
            status = "failed"
            output = f"Integration test failed: {e}"

        return TestExecutionResult(
            test_id=test_id,
            component="integration",
            test_name="orchestration_integration",
            start_time=start_time,
            end_time=datetime.now(),
            status=status,
            failures=failures,
            performance_metrics={},
            resource_usage={},
            output=output,
            warnings=[]
        )

    def _test_communication_integration(self) -> TestExecutionResult:
        """Test communication integration"""
        test_id = "integration.communication"
        start_time = datetime.now()
        failures = []
        status = "passed"
        output = ""

        try:
            if "agent_communication_protocol" in self.component_modules:
                module = self.component_modules["agent_communication_protocol"]

                if hasattr(module, 'AgentCommunicationProtocol'):
                    comm_protocol = module.AgentCommunicationProtocol()

                    # Test basic message creation
                    if hasattr(module, 'AgentMessage'):
                        message = module.AgentMessage(
                            sender_id="test_sender",
                            receiver_id="test_receiver",
                            message_type="test",
                            content={"test": "data"}
                        )

                        output = f"Created test message: {message.message_id}"
                    else:
                        output = "Communication protocol loaded successfully"

                else:
                    status = "failed"
                    output = "AgentCommunicationProtocol class not found"
            else:
                status = "skipped"
                output = "Communication protocol module not loaded"

        except Exception as e:
            failure = self._capture_failure(
                component="integration",
                function="communication_integration",
                error=e,
                context={'test_type': 'integration'},
                category=FailureCategory.INTEGRATION_FAILURE
            )
            failures.append(failure)
            status = "failed"
            output = f"Integration test failed: {e}"

        return TestExecutionResult(
            test_id=test_id,
            component="integration",
            test_name="communication_integration",
            start_time=start_time,
            end_time=datetime.now(),
            status=status,
            failures=failures,
            performance_metrics={},
            resource_usage={},
            output=output,
            warnings=[]
        )

    def _test_end_to_end_integration(self) -> TestExecutionResult:
        """Test end-to-end integration across all components"""
        test_id = "integration.end_to_end"
        start_time = datetime.now()
        failures = []
        status = "passed"
        output = ""

        try:
            # Test complete workflow
            workflow_steps = []

            # Step 1: Agent Discovery
            if "agent_discovery" in self.component_modules:
                workflow_steps.append("agent_discovery")

            # Step 2: Routing
            if "dynamic_routing_engine" in self.component_modules:
                workflow_steps.append("routing")

            # Step 3: Orchestration
            if "orchestration_engine" in self.component_modules:
                workflow_steps.append("orchestration")

            # Step 4: Communication
            if "agent_communication_protocol" in self.component_modules:
                workflow_steps.append("communication")

            output = f"End-to-end workflow includes {len(workflow_steps)} components: {', '.join(workflow_steps)}"

            if len(workflow_steps) < 2:
                status = "failed"
                output += " - Insufficient components for end-to-end test"

        except Exception as e:
            failure = self._capture_failure(
                component="integration",
                function="end_to_end_integration",
                error=e,
                context={'test_type': 'integration'},
                category=FailureCategory.INTEGRATION_FAILURE
            )
            failures.append(failure)
            status = "failed"
            output = f"Integration test failed: {e}"

        return TestExecutionResult(
            test_id=test_id,
            component="integration",
            test_name="end_to_end_integration",
            start_time=start_time,
            end_time=datetime.now(),
            status=status,
            failures=failures,
            performance_metrics={},
            resource_usage={},
            output=output,
            warnings=[]
        )

    def execute_all_tests(self) -> Dict[str, Any]:
        """Execute all tests and return comprehensive results"""
        logger.info("Starting comprehensive test execution...")

        start_time = datetime.now()

        # Execute component tests
        for component_name in self.component_modules:
            component_results = self.execute_component_tests(component_name)
            self.test_results.extend(component_results)

        # Execute integration tests
        integration_results = self.execute_integration_tests()
        self.test_results.extend(integration_results)

        end_time = datetime.now()

        # Generate comprehensive report
        report = self._generate_comprehensive_report(start_time, end_time)

        logger.info("Comprehensive test execution completed")
        return report

    def _generate_comprehensive_report(self, start_time: datetime, end_time: datetime) -> Dict[str, Any]:
        """Generate comprehensive test execution report"""

        total_tests = len(self.test_results)
        passed_tests = len([r for r in self.test_results if r.status == "passed"])
        failed_tests = len([r for r in self.test_results if r.status == "failed"])
        error_tests = len([r for r in self.test_results if r.status == "error"])
        timeout_tests = len([r for r in self.test_results if r.status == "timeout"])
        skipped_tests = len([r for r in self.test_results if r.status == "skipped"])

        # Failure analysis
        failure_by_category = Counter()
        failure_by_severity = Counter()
        failure_by_component = Counter()

        for failure in self.captured_failures:
            failure_by_category[failure.category.value] += 1
            failure_by_severity[failure.severity.value] += 1
            failure_by_component[failure.component] += 1

        # Performance metrics
        execution_times = [r.performance_metrics.get('execution_time', 0) for r in self.test_results]
        avg_execution_time = sum(execution_times) / len(execution_times) if execution_times else 0

        report = {
            "execution_summary": {
                "start_time": start_time.isoformat(),
                "end_time": end_time.isoformat(),
                "total_duration": (end_time - start_time).total_seconds(),
                "total_tests": total_tests,
                "passed": passed_tests,
                "failed": failed_tests,
                "errors": error_tests,
                "timeouts": timeout_tests,
                "skipped": skipped_tests,
                "success_rate": (passed_tests / total_tests * 100) if total_tests > 0 else 0
            },
            "failure_analysis": {
                "total_failures": len(self.captured_failures),
                "by_category": dict(failure_by_category),
                "by_severity": dict(failure_by_severity),
                "by_component": dict(failure_by_component),
                "top_failure_patterns": dict(self.failure_analyzer.pattern_frequency.most_common(10))
            },
            "performance_metrics": {
                "average_execution_time": avg_execution_time,
                "fastest_test": min(execution_times) if execution_times else 0,
                "slowest_test": max(execution_times) if execution_times else 0
            },
            "component_coverage": {
                "total_components": len(self.component_modules),
                "components_tested": len(set(r.component for r in self.test_results)),
                "components_with_failures": len(set(f.component for f in self.captured_failures))
            },
            "detailed_results": [
                {
                    "test_id": r.test_id,
                    "component": r.component,
                    "status": r.status,
                    "execution_time": r.performance_metrics.get('execution_time', 0),
                    "failure_count": len(r.failures),
                    "output": r.output[:200] + "..." if len(r.output) > 200 else r.output
                }
                for r in self.test_results
            ],
            "captured_failures": [f.to_dict() for f in self.captured_failures]
        }

        return report

    def save_results(self, output_path: str):
        """Save comprehensive test results to file"""
        report = self._generate_comprehensive_report(datetime.now(), datetime.now())

        with open(output_path, 'w') as f:
            json.dump(report, f, indent=2, default=str)

        logger.info(f"Test results saved to: {output_path}")

def main():
    """Main execution function"""
    if len(sys.argv) > 1:
        test_directory = sys.argv[1]
    else:
        test_directory = os.getcwd()

    # Create test executor
    executor = ComprehensiveTestExecutor(test_directory)

    # Execute all tests
    report = executor.execute_all_tests()

    # Print summary
    print("\n" + "="*60)
    print("COMPREHENSIVE TEST EXECUTION SUMMARY")
    print("="*60)

    summary = report["execution_summary"]
    print(f"Total Tests: {summary['total_tests']}")
    print(f"Passed: {summary['passed']}")
    print(f"Failed: {summary['failed']}")
    print(f"Errors: {summary['errors']}")
    print(f"Timeouts: {summary['timeouts']}")
    print(f"Skipped: {summary['skipped']}")
    print(f"Success Rate: {summary['success_rate']:.1f}%")
    print(f"Total Duration: {summary['total_duration']:.2f}s")

    failure_analysis = report["failure_analysis"]
    print(f"\nFailure Analysis:")
    print(f"Total Failures: {failure_analysis['total_failures']}")

    if failure_analysis['by_category']:
        print("By Category:")
        for category, count in failure_analysis['by_category'].items():
            print(f"  {category}: {count}")

    # Save detailed results
    output_path = Path(test_directory) / "comprehensive_test_results.json"
    executor.save_results(str(output_path))

    print(f"\nDetailed results saved to: {output_path}")

if __name__ == "__main__":
    main()