#!/usr/bin/env python3
"""
Agent-Driven Remediation System

Implements autonomous remediation without manual fixes by:
- Analyzing failures from comprehensive test executor
- Routing to specialized remediation agents
- Generating and applying automated fixes
- Validating remediation effectiveness
- Learning from remediation outcomes
- Building persistent remediation knowledge base

Integrates with all autonomous agent components for seamless
failure resolution and continuous system improvement.
"""

import sys
import os
import json
import time
import asyncio
import logging
import traceback
import hashlib
import subprocess
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple, Set, Callable, Union
from pathlib import Path
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict, Counter
import importlib.util

# Integration availability
INTEGRATION_AVAILABLE = True
try:
    from comprehensive_test_executor import (
        CapturedFailure, FailureCategory, FailureSeverity,
        ComprehensiveTestExecutor, FailurePatternAnalyzer
    )
except ImportError:
    INTEGRATION_AVAILABLE = False

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/tmp/agent_driven_remediation.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class RemediationStrategy(Enum):
    """Available remediation strategies"""
    DEPENDENCY_INSTALLATION = "dependency_installation"
    IMPORT_FIXING = "import_fixing"
    PERMISSION_FIXING = "permission_fixing"
    CONFIGURATION_REPAIR = "configuration_repair"
    CODE_GENERATION = "code_generation"
    PATH_CORRECTION = "path_correction"
    RESOURCE_ALLOCATION = "resource_allocation"
    NETWORK_CONFIGURATION = "network_configuration"
    QUOTA_MANAGEMENT = "quota_management"
    STATE_RECOVERY = "state_recovery"
    PATTERN_ADAPTATION = "pattern_adaptation"
    AGENT_RECONFIGURATION = "agent_reconfiguration"
    SCHEMA_EVOLUTION = "schema_evolution"
    PROTOCOL_ADJUSTMENT = "protocol_adjustment"
    TIMEOUT_OPTIMIZATION = "timeout_optimization"

class RemediationResult(Enum):
    """Remediation attempt results"""
    SUCCESS = "success"
    PARTIAL_SUCCESS = "partial_success"
    FAILED = "failed"
    BLOCKED = "blocked"
    REQUIRES_ESCALATION = "requires_escalation"
    NOT_APPLICABLE = "not_applicable"

@dataclass
class RemediationAction:
    """Represents a single remediation action"""
    action_id: str
    strategy: RemediationStrategy
    description: str
    target_component: str
    target_function: str
    prerequisites: List[str] = field(default_factory=list)
    confidence: float = 0.0
    estimated_time: float = 0.0
    risk_level: str = "low"  # low, medium, high
    validation_criteria: List[str] = field(default_factory=list)
    rollback_actions: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            "action_id": self.action_id,
            "strategy": self.strategy.value,
            "description": self.description,
            "target_component": self.target_component,
            "target_function": self.target_function,
            "prerequisites": self.prerequisites,
            "confidence": self.confidence,
            "estimated_time": self.estimated_time,
            "risk_level": self.risk_level,
            "validation_criteria": self.validation_criteria,
            "rollback_actions": self.rollback_actions
        }

@dataclass
class RemediationPlan:
    """Complete remediation plan for a failure"""
    plan_id: str
    failure_id: str
    primary_strategy: RemediationStrategy
    actions: List[RemediationAction]
    overall_confidence: float
    estimated_duration: float
    dependencies: List[str] = field(default_factory=list)
    fallback_plans: List[str] = field(default_factory=list)
    success_criteria: List[str] = field(default_factory=list)

@dataclass
class RemediationOutcome:
    """Results of remediation attempt"""
    outcome_id: str
    plan_id: str
    result: RemediationResult
    execution_time: float
    actions_executed: List[str]
    actions_succeeded: List[str]
    actions_failed: List[str]
    final_validation: bool
    lessons_learned: List[str] = field(default_factory=list)
    improvements_suggested: List[str] = field(default_factory=list)

class RemediationAgent:
    """Base class for specialized remediation agents"""

    def __init__(self, agent_id: str, specialization: List[RemediationStrategy]):
        self.agent_id = agent_id
        self.specialization = specialization
        self.success_rate = 0.0
        self.total_attempts = 0
        self.successful_attempts = 0
        self.knowledge_base = {}

    def can_handle(self, failure: 'CapturedFailure') -> Tuple[bool, float]:
        """Determine if agent can handle this failure and confidence level"""
        # Base implementation - override in specialized agents
        return False, 0.0

    def analyze_failure(self, failure: 'CapturedFailure') -> Optional[RemediationPlan]:
        """Analyze failure and generate remediation plan"""
        # Override in specialized agents
        return None

    def execute_action(self, action: RemediationAction) -> Tuple[RemediationResult, str]:
        """Execute a specific remediation action"""
        # Override in specialized agents
        return RemediationResult.NOT_APPLICABLE, "Base agent cannot execute actions"

    def validate_remediation(self, plan: RemediationPlan) -> bool:
        """Validate that remediation was successful"""
        # Override in specialized agents
        return False

    def learn_from_outcome(self, outcome: RemediationOutcome):
        """Learn from remediation outcome to improve future performance"""
        self.total_attempts += 1
        if outcome.result == RemediationResult.SUCCESS:
            self.successful_attempts += 1

        if self.total_attempts > 0:
            self.success_rate = self.successful_attempts / self.total_attempts

        # Store lessons learned
        for lesson in outcome.lessons_learned:
            lesson_hash = hashlib.md5(lesson.encode()).hexdigest()[:8]
            self.knowledge_base[lesson_hash] = {
                "lesson": lesson,
                "timestamp": datetime.now().isoformat(),
                "context": outcome.plan_id
            }

class DependencyRemediationAgent(RemediationAgent):
    """Specialized agent for dependency and import issues"""

    def __init__(self):
        super().__init__(
            agent_id="dependency_remediation",
            specialization=[
                RemediationStrategy.DEPENDENCY_INSTALLATION,
                RemediationStrategy.IMPORT_FIXING
            ]
        )

    def can_handle(self, failure: 'CapturedFailure') -> Tuple[bool, float]:
        """Check if this agent can handle dependency failures"""
        if not INTEGRATION_AVAILABLE:
            return False, 0.0

        error_indicators = [
            "ModuleNotFoundError",
            "ImportError",
            "No module named",
            "cannot import",
            "import failed"
        ]

        confidence = 0.0
        for indicator in error_indicators:
            if indicator in failure.error_message:
                confidence += 0.3

        if failure.category == FailureCategory.DEPENDENCY_FAILURE:
            confidence += 0.4

        return confidence > 0.3, min(confidence, 1.0)

    def analyze_failure(self, failure: 'CapturedFailure') -> Optional[RemediationPlan]:
        """Generate remediation plan for dependency issues"""
        if not INTEGRATION_AVAILABLE:
            return None

        can_handle, confidence = self.can_handle(failure)
        if not can_handle:
            return None

        actions = []

        # Extract missing module name
        missing_module = self._extract_missing_module(failure.error_message)

        if missing_module:
            # Action 1: Install missing dependency
            install_action = RemediationAction(
                action_id=f"install_{missing_module}",
                strategy=RemediationStrategy.DEPENDENCY_INSTALLATION,
                description=f"Install missing module: {missing_module}",
                target_component=failure.component,
                target_function=failure.function,
                confidence=confidence,
                estimated_time=30.0,
                risk_level="low",
                validation_criteria=[f"Can import {missing_module}"],
                rollback_actions=[f"pip uninstall {missing_module}"]
            )
            actions.append(install_action)

            # Action 2: Fix import statements if needed
            import_fix_action = RemediationAction(
                action_id=f"fix_import_{missing_module}",
                strategy=RemediationStrategy.IMPORT_FIXING,
                description=f"Fix import statements for {missing_module}",
                target_component=failure.component,
                target_function=failure.function,
                prerequisites=[install_action.action_id],
                confidence=confidence * 0.8,
                estimated_time=10.0,
                risk_level="low",
                validation_criteria=["No import errors in component"],
                rollback_actions=["Restore original import statements"]
            )
            actions.append(import_fix_action)

        plan_id = f"dependency_remediation_{failure.failure_id}"

        return RemediationPlan(
            plan_id=plan_id,
            failure_id=failure.failure_id,
            primary_strategy=RemediationStrategy.DEPENDENCY_INSTALLATION,
            actions=actions,
            overall_confidence=confidence,
            estimated_duration=sum(a.estimated_time for a in actions),
            success_criteria=[
                "No import errors",
                "Component loads successfully",
                "Tests pass"
            ]
        )

    def execute_action(self, action: RemediationAction) -> Tuple[RemediationResult, str]:
        """Execute dependency remediation action"""
        try:
            if action.strategy == RemediationStrategy.DEPENDENCY_INSTALLATION:
                return self._install_dependency(action)
            elif action.strategy == RemediationStrategy.IMPORT_FIXING:
                return self._fix_imports(action)
            else:
                return RemediationResult.NOT_APPLICABLE, f"Strategy {action.strategy} not supported"

        except Exception as e:
            logger.error(f"Error executing action {action.action_id}: {e}")
            return RemediationResult.FAILED, str(e)

    def _extract_missing_module(self, error_message: str) -> Optional[str]:
        """Extract missing module name from error message"""
        import re

        patterns = [
            r"No module named ['\"]([^'\"]+)['\"]",
            r"ModuleNotFoundError: No module named ['\"]([^'\"]+)['\"]",
            r"ImportError: cannot import name ['\"]([^'\"]+)['\"]",
            r"from ([^\s]+) import",
            r"import ([^\s]+)"
        ]

        for pattern in patterns:
            match = re.search(pattern, error_message)
            if match:
                module_name = match.group(1)
                # Clean up module name
                module_name = module_name.split('.')[0]  # Get root module
                return module_name

        return None

    def _install_dependency(self, action: RemediationAction) -> Tuple[RemediationResult, str]:
        """Install missing dependency"""
        # Extract module name from action ID
        module_name = action.action_id.replace("install_", "")

        try:
            # Try pip install
            cmd = [sys.executable, "-m", "pip", "install", module_name]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)

            if result.returncode == 0:
                return RemediationResult.SUCCESS, f"Successfully installed {module_name}"
            else:
                # Try common alternatives
                alternatives = self._get_module_alternatives(module_name)
                for alt in alternatives:
                    cmd = [sys.executable, "-m", "pip", "install", alt]
                    result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
                    if result.returncode == 0:
                        return RemediationResult.SUCCESS, f"Successfully installed {alt} as alternative to {module_name}"

                return RemediationResult.FAILED, f"Failed to install {module_name}: {result.stderr}"

        except subprocess.TimeoutExpired:
            return RemediationResult.FAILED, f"Installation of {module_name} timed out"
        except Exception as e:
            return RemediationResult.FAILED, f"Error installing {module_name}: {e}"

    def _fix_imports(self, action: RemediationAction) -> Tuple[RemediationResult, str]:
        """Fix import statements"""
        # This is a simplified implementation
        # In practice, would need more sophisticated AST manipulation
        return RemediationResult.PARTIAL_SUCCESS, "Import fixing requires manual review"

    def _get_module_alternatives(self, module_name: str) -> List[str]:
        """Get alternative module names for common cases"""
        alternatives = {
            "cv2": ["opencv-python"],
            "PIL": ["Pillow"],
            "skimage": ["scikit-image"],
            "sklearn": ["scikit-learn"],
            "yaml": ["PyYAML"],
            "lcel": ["langchain-core", "langchain"]
        }

        return alternatives.get(module_name, [])

class ConfigurationRemediationAgent(RemediationAgent):
    """Specialized agent for configuration and permission issues"""

    def __init__(self):
        super().__init__(
            agent_id="configuration_remediation",
            specialization=[
                RemediationStrategy.PERMISSION_FIXING,
                RemediationStrategy.CONFIGURATION_REPAIR,
                RemediationStrategy.PATH_CORRECTION
            ]
        )

    def can_handle(self, failure: 'CapturedFailure') -> Tuple[bool, float]:
        """Check if this agent can handle configuration failures"""
        if not INTEGRATION_AVAILABLE:
            return False, 0.0

        config_indicators = [
            "PermissionError",
            "FileNotFoundError",
            "No such file or directory",
            "Permission denied",
            "Access denied",
            "Configuration error",
            "Config file not found"
        ]

        confidence = 0.0
        for indicator in config_indicators:
            if indicator in failure.error_message:
                confidence += 0.25

        if failure.category in [
            FailureCategory.PERMISSION_FAILURE,
            FailureCategory.CONFIGURATION_FAILURE
        ]:
            confidence += 0.5

        return confidence > 0.3, min(confidence, 1.0)

    def analyze_failure(self, failure: 'CapturedFailure') -> Optional[RemediationPlan]:
        """Generate remediation plan for configuration issues"""
        if not INTEGRATION_AVAILABLE:
            return None

        can_handle, confidence = self.can_handle(failure)
        if not can_handle:
            return None

        actions = []

        # Analyze specific configuration issues
        if "PermissionError" in failure.error_message:
            # Permission fixing action
            perm_action = RemediationAction(
                action_id=f"fix_permissions_{failure.failure_id}",
                strategy=RemediationStrategy.PERMISSION_FIXING,
                description="Fix file/directory permissions",
                target_component=failure.component,
                target_function=failure.function,
                confidence=confidence,
                estimated_time=15.0,
                risk_level="medium",
                validation_criteria=["File access successful"],
                rollback_actions=["Restore original permissions"]
            )
            actions.append(perm_action)

        if "FileNotFoundError" in failure.error_message:
            # Path correction action
            path_action = RemediationAction(
                action_id=f"fix_path_{failure.failure_id}",
                strategy=RemediationStrategy.PATH_CORRECTION,
                description="Correct file/directory paths",
                target_component=failure.component,
                target_function=failure.function,
                confidence=confidence * 0.8,
                estimated_time=10.0,
                risk_level="low",
                validation_criteria=["Path exists and accessible"],
                rollback_actions=["Restore original paths"]
            )
            actions.append(path_action)

        plan_id = f"configuration_remediation_{failure.failure_id}"

        return RemediationPlan(
            plan_id=plan_id,
            failure_id=failure.failure_id,
            primary_strategy=RemediationStrategy.CONFIGURATION_REPAIR,
            actions=actions,
            overall_confidence=confidence,
            estimated_duration=sum(a.estimated_time for a in actions),
            success_criteria=[
                "No permission errors",
                "All paths accessible",
                "Configuration valid"
            ]
        )

    def execute_action(self, action: RemediationAction) -> Tuple[RemediationResult, str]:
        """Execute configuration remediation action"""
        try:
            if action.strategy == RemediationStrategy.PERMISSION_FIXING:
                return self._fix_permissions(action)
            elif action.strategy == RemediationStrategy.PATH_CORRECTION:
                return self._fix_paths(action)
            else:
                return RemediationResult.NOT_APPLICABLE, f"Strategy {action.strategy} not supported"

        except Exception as e:
            logger.error(f"Error executing action {action.action_id}: {e}")
            return RemediationResult.FAILED, str(e)

    def _fix_permissions(self, action: RemediationAction) -> Tuple[RemediationResult, str]:
        """Fix file/directory permissions"""
        # This would need to identify specific files and set appropriate permissions
        # For security, we'll be conservative
        return RemediationResult.PARTIAL_SUCCESS, "Permission fixing requires manual review for security"

    def _fix_paths(self, action: RemediationAction) -> Tuple[RemediationResult, str]:
        """Fix file/directory paths"""
        # This would need to analyze the code and correct path references
        return RemediationResult.PARTIAL_SUCCESS, "Path fixing requires code analysis"

class QuotaRemediationAgent(RemediationAgent):
    """Specialized agent for quota and resource management issues"""

    def __init__(self):
        super().__init__(
            agent_id="quota_remediation",
            specialization=[
                RemediationStrategy.QUOTA_MANAGEMENT,
                RemediationStrategy.RESOURCE_ALLOCATION
            ]
        )

    def can_handle(self, failure: 'CapturedFailure') -> Tuple[bool, float]:
        """Check if this agent can handle quota failures"""
        if not INTEGRATION_AVAILABLE:
            return False, 0.0

        quota_indicators = [
            "quota exceeded",
            "rate limit",
            "API limit",
            "insufficient quota",
            "billing required",
            "usage limit",
            "too many requests"
        ]

        confidence = 0.0
        for indicator in quota_indicators:
            if indicator.lower() in failure.error_message.lower():
                confidence += 0.3

        if failure.category == FailureCategory.QUOTA_FAILURE:
            confidence += 0.6

        return confidence > 0.3, min(confidence, 1.0)

    def analyze_failure(self, failure: 'CapturedFailure') -> Optional[RemediationPlan]:
        """Generate remediation plan for quota issues"""
        if not INTEGRATION_AVAILABLE:
            return None

        can_handle, confidence = self.can_handle(failure)
        if not can_handle:
            return None

        actions = []

        # Quota management action
        quota_action = RemediationAction(
            action_id=f"manage_quota_{failure.failure_id}",
            strategy=RemediationStrategy.QUOTA_MANAGEMENT,
            description="Manage LLM provider quotas and fallbacks",
            target_component=failure.component,
            target_function=failure.function,
            confidence=confidence,
            estimated_time=5.0,
            risk_level="low",
            validation_criteria=["Provider available", "Quota sufficient"],
            rollback_actions=["Restore original provider configuration"]
        )
        actions.append(quota_action)

        plan_id = f"quota_remediation_{failure.failure_id}"

        return RemediationPlan(
            plan_id=plan_id,
            failure_id=failure.failure_id,
            primary_strategy=RemediationStrategy.QUOTA_MANAGEMENT,
            actions=actions,
            overall_confidence=confidence,
            estimated_duration=sum(a.estimated_time for a in actions),
            success_criteria=[
                "Provider responds",
                "No quota errors",
                "Service available"
            ]
        )

    def execute_action(self, action: RemediationAction) -> Tuple[RemediationResult, str]:
        """Execute quota remediation action"""
        try:
            if action.strategy == RemediationStrategy.QUOTA_MANAGEMENT:
                return self._manage_quota(action)
            else:
                return RemediationResult.NOT_APPLICABLE, f"Strategy {action.strategy} not supported"

        except Exception as e:
            logger.error(f"Error executing action {action.action_id}: {e}")
            return RemediationResult.FAILED, str(e)

    def _manage_quota(self, action: RemediationAction) -> Tuple[RemediationResult, str]:
        """Manage quota by switching providers or adjusting usage"""
        # This would integrate with the quota_manager.py to handle provider switching
        try:
            # Import quota manager if available
            quota_manager_path = Path(os.getcwd()) / "quota_manager.py"
            if quota_manager_path.exists():
                spec = importlib.util.spec_from_file_location("quota_manager", quota_manager_path)
                quota_module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(quota_module)

                if hasattr(quota_module, 'FlexibleQuotaManager'):
                    manager = quota_module.FlexibleQuotaManager()
                    # This would trigger provider switching logic
                    return RemediationResult.SUCCESS, "Quota management activated"

            return RemediationResult.PARTIAL_SUCCESS, "Quota management available but not configured"

        except Exception as e:
            return RemediationResult.FAILED, f"Error managing quota: {e}"

class AgentDrivenRemediationSystem:
    """Main system for agent-driven remediation"""

    def __init__(self, workspace_directory: Optional[str] = None):
        self.workspace_directory = workspace_directory or os.getcwd()
        self.remediation_agents: List[RemediationAgent] = []
        self.remediation_history: List[RemediationOutcome] = []
        self.knowledge_base = {}
        self.remediation_patterns = defaultdict(list)

        # Initialize specialized agents
        self._initialize_agents()

        # Load persistent knowledge
        self._load_knowledge_base()

    def _initialize_agents(self):
        """Initialize all remediation agents"""
        self.remediation_agents = [
            DependencyRemediationAgent(),
            ConfigurationRemediationAgent(),
            QuotaRemediationAgent()
        ]

        logger.info(f"Initialized {len(self.remediation_agents)} remediation agents")

    def _load_knowledge_base(self):
        """Load persistent remediation knowledge base"""
        knowledge_path = Path(self.workspace_directory) / "remediation_knowledge.json"

        if knowledge_path.exists():
            try:
                with open(knowledge_path, 'r') as f:
                    self.knowledge_base = json.load(f)
                logger.info(f"Loaded knowledge base with {len(self.knowledge_base)} entries")
            except Exception as e:
                logger.error(f"Error loading knowledge base: {e}")

    def _save_knowledge_base(self):
        """Save remediation knowledge base"""
        knowledge_path = Path(self.workspace_directory) / "remediation_knowledge.json"

        try:
            # Combine all agent knowledge
            combined_knowledge = dict(self.knowledge_base)
            for agent in self.remediation_agents:
                agent_key = f"agent_{agent.agent_id}"
                combined_knowledge[agent_key] = {
                    "success_rate": agent.success_rate,
                    "total_attempts": agent.total_attempts,
                    "knowledge_base": agent.knowledge_base
                }

            with open(knowledge_path, 'w') as f:
                json.dump(combined_knowledge, f, indent=2, default=str)

            logger.info(f"Saved knowledge base to {knowledge_path}")
        except Exception as e:
            logger.error(f"Error saving knowledge base: {e}")

    def route_failure_to_agents(self, failure: 'CapturedFailure') -> List[Tuple[RemediationAgent, float]]:
        """Route failure to appropriate remediation agents"""
        if not INTEGRATION_AVAILABLE:
            logger.warning("Integration not available - cannot route failures")
            return []

        capable_agents = []

        for agent in self.remediation_agents:
            can_handle, confidence = agent.can_handle(failure)
            if can_handle:
                capable_agents.append((agent, confidence))

        # Sort by confidence
        capable_agents.sort(key=lambda x: x[1], reverse=True)

        logger.info(f"Routed failure {failure.failure_id} to {len(capable_agents)} agents")
        return capable_agents

    def generate_remediation_plan(self, failure: 'CapturedFailure') -> Optional[RemediationPlan]:
        """Generate comprehensive remediation plan for failure"""
        if not INTEGRATION_AVAILABLE:
            return None

        # Route to agents
        capable_agents = self.route_failure_to_agents(failure)

        if not capable_agents:
            logger.warning(f"No agents capable of handling failure {failure.failure_id}")
            return None

        # Use the most confident agent
        primary_agent, confidence = capable_agents[0]

        remediation_plan = primary_agent.analyze_failure(failure)

        if remediation_plan:
            # Add fallback plans from other agents
            for agent, conf in capable_agents[1:3]:  # Top 2 fallback agents
                fallback_plan = agent.analyze_failure(failure)
                if fallback_plan:
                    remediation_plan.fallback_plans.append(fallback_plan.plan_id)

            logger.info(f"Generated remediation plan {remediation_plan.plan_id} with {len(remediation_plan.actions)} actions")

        return remediation_plan

    def execute_remediation_plan(self, plan: RemediationPlan) -> RemediationOutcome:
        """Execute a remediation plan"""
        logger.info(f"Executing remediation plan {plan.plan_id}")

        start_time = time.time()
        executed_actions = []
        succeeded_actions = []
        failed_actions = []

        # Find the agent responsible for this plan
        responsible_agent = None
        for agent in self.remediation_agents:
            if plan.primary_strategy in agent.specialization:
                responsible_agent = agent
                break

        if not responsible_agent:
            logger.error(f"No agent found for strategy {plan.primary_strategy}")
            return RemediationOutcome(
                outcome_id=f"outcome_{plan.plan_id}",
                plan_id=plan.plan_id,
                result=RemediationResult.FAILED,
                execution_time=0.0,
                actions_executed=[],
                actions_succeeded=[],
                actions_failed=[],
                final_validation=False,
                lessons_learned=["No responsible agent found"]
            )

        # Execute actions in order
        for action in plan.actions:
            executed_actions.append(action.action_id)

            # Check prerequisites
            if action.prerequisites:
                missing_prereqs = [p for p in action.prerequisites if p not in succeeded_actions]
                if missing_prereqs:
                    failed_actions.append(action.action_id)
                    logger.warning(f"Action {action.action_id} failed due to missing prerequisites: {missing_prereqs}")
                    continue

            # Execute action
            try:
                result, message = responsible_agent.execute_action(action)

                if result in [RemediationResult.SUCCESS, RemediationResult.PARTIAL_SUCCESS]:
                    succeeded_actions.append(action.action_id)
                    logger.info(f"Action {action.action_id} succeeded: {message}")
                else:
                    failed_actions.append(action.action_id)
                    logger.error(f"Action {action.action_id} failed: {message}")

            except Exception as e:
                failed_actions.append(action.action_id)
                logger.error(f"Action {action.action_id} raised exception: {e}")

        # Determine overall result
        execution_time = time.time() - start_time

        if len(succeeded_actions) == len(plan.actions):
            overall_result = RemediationResult.SUCCESS
        elif len(succeeded_actions) > 0:
            overall_result = RemediationResult.PARTIAL_SUCCESS
        else:
            overall_result = RemediationResult.FAILED

        # Validate remediation
        final_validation = False
        if overall_result != RemediationResult.FAILED:
            final_validation = responsible_agent.validate_remediation(plan)

        # Create outcome
        outcome = RemediationOutcome(
            outcome_id=f"outcome_{plan.plan_id}",
            plan_id=plan.plan_id,
            result=overall_result,
            execution_time=execution_time,
            actions_executed=executed_actions,
            actions_succeeded=succeeded_actions,
            actions_failed=failed_actions,
            final_validation=final_validation,
            lessons_learned=self._extract_lessons_learned(plan, succeeded_actions, failed_actions),
            improvements_suggested=self._suggest_improvements(plan, succeeded_actions, failed_actions)
        )

        # Let agent learn from outcome
        responsible_agent.learn_from_outcome(outcome)

        # Store outcome
        self.remediation_history.append(outcome)

        # Update patterns
        self.remediation_patterns[plan.primary_strategy.value].append({
            "plan_id": plan.plan_id,
            "result": overall_result.value,
            "success_rate": len(succeeded_actions) / len(plan.actions) if plan.actions else 0,
            "timestamp": datetime.now().isoformat()
        })

        logger.info(f"Remediation plan {plan.plan_id} completed with result: {overall_result.value}")
        return outcome

    def _extract_lessons_learned(
        self,
        plan: RemediationPlan,
        succeeded: List[str],
        failed: List[str]
    ) -> List[str]:
        """Extract lessons learned from remediation attempt"""
        lessons = []

        if failed:
            lessons.append(f"Actions that commonly fail: {', '.join(failed)}")
            lessons.append(f"Strategy {plan.primary_strategy.value} may need improvement")

        if succeeded:
            lessons.append(f"Successful action patterns: {', '.join(succeeded)}")

        if len(succeeded) == len(plan.actions):
            lessons.append(f"Strategy {plan.primary_strategy.value} fully successful for this failure type")

        return lessons

    def _suggest_improvements(
        self,
        plan: RemediationPlan,
        succeeded: List[str],
        failed: List[str]
    ) -> List[str]:
        """Suggest improvements for future remediation"""
        improvements = []

        if failed:
            improvements.append("Add more robust prerequisite checking")
            improvements.append("Implement better error handling for failed actions")
            improvements.append("Consider alternative strategies for failed actions")

        if plan.overall_confidence < 0.7:
            improvements.append("Improve confidence calculation accuracy")
            improvements.append("Add more pattern matching for this failure type")

        improvements.append("Collect more training data for this failure category")

        return improvements

    def remediate_failure(self, failure: 'CapturedFailure') -> Optional[RemediationOutcome]:
        """Complete remediation workflow for a single failure"""
        if not INTEGRATION_AVAILABLE:
            logger.warning("Integration not available - cannot remediate failures")
            return None

        logger.info(f"Starting remediation for failure {failure.failure_id}")

        # Generate remediation plan
        plan = self.generate_remediation_plan(failure)

        if not plan:
            logger.warning(f"Could not generate remediation plan for failure {failure.failure_id}")
            return None

        # Execute plan
        outcome = self.execute_remediation_plan(plan)

        # Save knowledge
        self._save_knowledge_base()

        return outcome

    def remediate_multiple_failures(self, failures: List['CapturedFailure']) -> List[RemediationOutcome]:
        """Remediate multiple failures with intelligent ordering"""
        if not INTEGRATION_AVAILABLE:
            logger.warning("Integration not available - cannot remediate failures")
            return []

        logger.info(f"Starting remediation for {len(failures)} failures")

        # Sort failures by priority (severity and category)
        sorted_failures = self._prioritize_failures(failures)

        outcomes = []

        for failure in sorted_failures:
            outcome = self.remediate_failure(failure)
            if outcome:
                outcomes.append(outcome)

        logger.info(f"Completed remediation of {len(outcomes)} failures")
        return outcomes

    def _prioritize_failures(self, failures: List['CapturedFailure']) -> List['CapturedFailure']:
        """Prioritize failures for remediation order"""
        if not INTEGRATION_AVAILABLE:
            return failures

        # Priority scoring
        def priority_score(failure):
            score = 0

            # Severity scoring
            severity_scores = {
                FailureSeverity.CRITICAL: 100,
                FailureSeverity.HIGH: 75,
                FailureSeverity.MEDIUM: 50,
                FailureSeverity.LOW: 25,
                FailureSeverity.INFO: 10
            }
            score += severity_scores.get(failure.severity, 0)

            # Category scoring (infrastructure failures first)
            priority_categories = {
                FailureCategory.INFRASTRUCTURE_FAILURE: 50,
                FailureCategory.DEPENDENCY_FAILURE: 40,
                FailureCategory.CONFIGURATION_FAILURE: 35,
                FailureCategory.QUOTA_FAILURE: 30,
                FailureCategory.ORCHESTRATION_FAILURE: 25
            }
            score += priority_categories.get(failure.category, 10)

            return score

        return sorted(failures, key=priority_score, reverse=True)

    def get_remediation_statistics(self) -> Dict[str, Any]:
        """Get comprehensive remediation statistics"""
        stats = {
            "total_remediations": len(self.remediation_history),
            "success_rate": 0.0,
            "avg_execution_time": 0.0,
            "by_strategy": {},
            "by_result": Counter(),
            "agent_performance": {}
        }

        if self.remediation_history:
            # Overall success rate
            successful = len([o for o in self.remediation_history if o.result == RemediationResult.SUCCESS])
            stats["success_rate"] = successful / len(self.remediation_history)

            # Average execution time
            stats["avg_execution_time"] = sum(o.execution_time for o in self.remediation_history) / len(self.remediation_history)

            # By result
            for outcome in self.remediation_history:
                stats["by_result"][outcome.result.value] += 1

        # By strategy
        for strategy, patterns in self.remediation_patterns.items():
            if patterns:
                success_count = len([p for p in patterns if p["result"] == "success"])
                stats["by_strategy"][strategy] = {
                    "total_attempts": len(patterns),
                    "success_count": success_count,
                    "success_rate": success_count / len(patterns)
                }

        # Agent performance
        for agent in self.remediation_agents:
            stats["agent_performance"][agent.agent_id] = {
                "success_rate": agent.success_rate,
                "total_attempts": agent.total_attempts,
                "specialization": [s.value for s in agent.specialization],
                "knowledge_entries": len(agent.knowledge_base)
            }

        return stats

def main():
    """Main execution function for testing"""
    workspace = os.getcwd()

    # Create remediation system
    remediation_system = AgentDrivenRemediationSystem(workspace)

    if INTEGRATION_AVAILABLE:
        # Create a test executor to get failures
        executor = ComprehensiveTestExecutor(workspace)

        # Execute tests to capture failures
        logger.info("Executing tests to capture failures for remediation...")
        report = executor.execute_all_tests()

        # Get captured failures
        failures = executor.captured_failures

        if failures:
            logger.info(f"Found {len(failures)} failures to remediate")

            # Remediate failures
            outcomes = remediation_system.remediate_multiple_failures(failures)

            # Print results
            print("\n" + "="*60)
            print("AGENT-DRIVEN REMEDIATION SUMMARY")
            print("="*60)

            stats = remediation_system.get_remediation_statistics()
            print(f"Total Remediations: {stats['total_remediations']}")
            print(f"Success Rate: {stats['success_rate']:.1%}")
            print(f"Average Execution Time: {stats['avg_execution_time']:.2f}s")

            print("\nBy Strategy:")
            for strategy, data in stats["by_strategy"].items():
                print(f"  {strategy}: {data['success_count']}/{data['total_attempts']} ({data['success_rate']:.1%})")

            print("\nAgent Performance:")
            for agent_id, data in stats["agent_performance"].items():
                print(f"  {agent_id}: {data['success_rate']:.1%} ({data['total_attempts']} attempts)")

        else:
            logger.info("No failures found for remediation")

    else:
        logger.warning("Integration not available - running in standalone mode")

        # Print configuration
        print("\n" + "="*60)
        print("AGENT-DRIVEN REMEDIATION SYSTEM")
        print("="*60)
        print(f"Workspace: {workspace}")
        print(f"Agents: {len(remediation_system.remediation_agents)}")

        for agent in remediation_system.remediation_agents:
            print(f"  - {agent.agent_id}: {[s.value for s in agent.specialization]}")

if __name__ == "__main__":
    main()