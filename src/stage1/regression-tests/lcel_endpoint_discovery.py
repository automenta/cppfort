#!/usr/bin/env python3
"""
LCEL Endpoint and Model Discovery System

Dynamically scans codebase for available LCEL endpoints and models:
- Comprehensive codebase scanning for LCEL configurations
- Endpoint discovery with URL and API specification extraction
- Model discovery including capabilities and parameter mapping
- Provider detection across multiple LLM services
- Configuration parameter extraction and validation
- Dynamic capability mapping for agent assignment
- Real-time monitoring for configuration changes
- Integration with existing autonomous agent systems

Enables truly adaptive behavior based on available LCEL infrastructure
and resources discovered in the system.
"""

import sys
import os
import re
import json
import ast
import time
import yaml
import toml
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple, Set, Callable, Union
from pathlib import Path
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict, Counter
import importlib.util
import configparser
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/tmp/lcel_endpoint_discovery.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class EndpointType(Enum):
    """Types of LCEL endpoints"""
    CHAT_COMPLETION = "chat_completion"
    COMPLETION = "completion"
    EMBEDDING = "embedding"
    FINE_TUNING = "fine_tuning"
    ASSISTANT = "assistant"
    FUNCTION_CALLING = "function_calling"
    STREAMING = "streaming"
    BATCH = "batch"
    CUSTOM = "custom"

class ModelProvider(Enum):
    """Supported model providers"""
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"
    HUGGINGFACE = "huggingface"
    AZURE_OPENAI = "azure_openai"
    COHERE = "cohere"
    REPLICATE = "replicate"
    LOCAL = "local"
    CUSTOM = "custom"

class ModelCapability(Enum):
    """Model capabilities"""
    TEXT_GENERATION = "text_generation"
    CODE_GENERATION = "code_generation"
    REASONING = "reasoning"
    ANALYSIS = "analysis"
    SUMMARIZATION = "summarization"
    TRANSLATION = "translation"
    QUESTION_ANSWERING = "question_answering"
    CLASSIFICATION = "classification"
    EXTRACTION = "extraction"
    CREATIVE_WRITING = "creative_writing"
    FUNCTION_CALLING = "function_calling"
    VISION = "vision"
    AUDIO = "audio"
    MULTIMODAL = "multimodal"

@dataclass
class LCELEndpoint:
    """Represents a discovered LCEL endpoint"""
    endpoint_id: str
    endpoint_type: EndpointType
    provider: ModelProvider
    base_url: str
    api_key_name: Optional[str] = None
    model_name: Optional[str] = None
    configuration: Dict[str, Any] = field(default_factory=dict)
    capabilities: List[ModelCapability] = field(default_factory=list)
    rate_limits: Dict[str, Any] = field(default_factory=dict)
    cost_info: Dict[str, Any] = field(default_factory=dict)
    discovered_at: datetime = field(default_factory=datetime.now)
    source_file: Optional[str] = None
    source_line: Optional[int] = None
    active: bool = True

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "endpoint_id": self.endpoint_id,
            "endpoint_type": self.endpoint_type.value,
            "provider": self.provider.value,
            "base_url": self.base_url,
            "api_key_name": self.api_key_name,
            "model_name": self.model_name,
            "configuration": self.configuration,
            "capabilities": [cap.value for cap in self.capabilities],
            "rate_limits": self.rate_limits,
            "cost_info": self.cost_info,
            "discovered_at": self.discovered_at.isoformat(),
            "source_file": self.source_file,
            "source_line": self.source_line,
            "active": self.active
        }

@dataclass
class LCELModel:
    """Represents a discovered LCEL model"""
    model_id: str
    model_name: str
    provider: ModelProvider
    capabilities: List[ModelCapability]
    context_length: Optional[int] = None
    max_tokens: Optional[int] = None
    cost_per_token: Dict[str, float] = field(default_factory=dict)
    supports_streaming: bool = False
    supports_function_calling: bool = False
    temperature_range: Tuple[float, float] = (0.0, 2.0)
    metadata: Dict[str, Any] = field(default_factory=dict)
    endpoints: List[str] = field(default_factory=list)
    discovered_at: datetime = field(default_factory=datetime.now)
    source_file: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "model_id": self.model_id,
            "model_name": self.model_name,
            "provider": self.provider.value,
            "capabilities": [cap.value for cap in self.capabilities],
            "context_length": self.context_length,
            "max_tokens": self.max_tokens,
            "cost_per_token": self.cost_per_token,
            "supports_streaming": self.supports_streaming,
            "supports_function_calling": self.supports_function_calling,
            "temperature_range": self.temperature_range,
            "metadata": self.metadata,
            "endpoints": self.endpoints,
            "discovered_at": self.discovered_at.isoformat(),
            "source_file": self.source_file
        }

class CodebaseScanner:
    """Scans codebase for LCEL endpoint and model configurations"""

    def __init__(self, root_directory: str):
        self.root_directory = Path(root_directory)
        self.scanned_files = set()
        self.scan_patterns = {
            "python": ["*.py"],
            "config": ["*.json", "*.yaml", "*.yml", "*.toml", "*.cfg", "*.ini", "*.env"],
            "notebooks": ["*.ipynb"],
            "docs": ["*.md", "*.txt", "*.rst"]
        }

    def scan_codebase(self) -> Tuple[List[LCELEndpoint], List[LCELModel]]:
        """Scan entire codebase for LCEL endpoints and models"""
        logger.info(f"Starting codebase scan from {self.root_directory}")

        endpoints = []
        models = []

        # Scan Python files
        python_endpoints, python_models = self._scan_python_files()
        endpoints.extend(python_endpoints)
        models.extend(python_models)

        # Scan configuration files
        config_endpoints, config_models = self._scan_configuration_files()
        endpoints.extend(config_endpoints)
        models.extend(config_models)

        # Scan notebooks
        notebook_endpoints, notebook_models = self._scan_notebook_files()
        endpoints.extend(notebook_endpoints)
        models.extend(notebook_models)

        # Scan documentation
        doc_endpoints, doc_models = self._scan_documentation_files()
        endpoints.extend(doc_endpoints)
        models.extend(doc_models)

        logger.info(f"Discovered {len(endpoints)} endpoints and {len(models)} models")
        return endpoints, models

    def _scan_python_files(self) -> Tuple[List[LCELEndpoint], List[LCELModel]]:
        """Scan Python files for LCEL configurations"""
        endpoints = []
        models = []

        python_files = []
        for pattern in self.scan_patterns["python"]:
            python_files.extend(self.root_directory.rglob(pattern))

        for file_path in python_files:
            if file_path in self.scanned_files:
                continue

            try:
                file_endpoints, file_models = self._scan_python_file(file_path)
                endpoints.extend(file_endpoints)
                models.extend(file_models)
                self.scanned_files.add(file_path)

            except Exception as e:
                logger.warning(f"Error scanning Python file {file_path}: {e}")

        return endpoints, models

    def _scan_python_file(self, file_path: Path) -> Tuple[List[LCELEndpoint], List[LCELModel]]:
        """Scan a single Python file"""
        endpoints = []
        models = []

        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()

            # Try AST parsing first
            try:
                tree = ast.parse(content)
                ast_endpoints, ast_models = self._extract_from_ast(tree, file_path)
                endpoints.extend(ast_endpoints)
                models.extend(ast_models)
            except SyntaxError:
                # If AST parsing fails, fall back to regex
                logger.debug(f"AST parsing failed for {file_path}, using regex")

            # Regex-based extraction
            regex_endpoints, regex_models = self._extract_from_python_regex(content, file_path)
            endpoints.extend(regex_endpoints)
            models.extend(regex_models)

        except Exception as e:
            logger.error(f"Error scanning Python file {file_path}: {e}")

        return endpoints, models

    def _extract_from_ast(self, tree: ast.AST, file_path: Path) -> Tuple[List[LCELEndpoint], List[LCELModel]]:
        """Extract LCEL configurations from AST"""
        endpoints = []
        models = []

        class LCELVisitor(ast.NodeVisitor):
            def __init__(self):
                self.endpoints = []
                self.models = []

            def visit_Call(self, node):
                # Look for LCEL chain construction calls
                if isinstance(node.func, ast.Attribute):
                    if node.func.attr in ['ChatOpenAI', 'ChatAnthropic', 'ChatGoogle']:
                        endpoint = self._extract_chat_model_from_call(node, file_path)
                        if endpoint:
                            self.endpoints.append(endpoint)

                    elif node.func.attr in ['OpenAI', 'Anthropic', 'Google']:
                        endpoint = self._extract_llm_from_call(node, file_path)
                        if endpoint:
                            self.endpoints.append(endpoint)

                elif isinstance(node.func, ast.Name):
                    if node.func.id in ['ChatOpenAI', 'ChatAnthropic', 'ChatGoogle', 'OpenAI', 'Anthropic']:
                        endpoint = self._extract_model_from_name_call(node, file_path)
                        if endpoint:
                            self.endpoints.append(endpoint)

                self.generic_visit(node)

            def visit_Assign(self, node):
                # Look for variable assignments with LCEL configurations
                if isinstance(node.value, ast.Dict):
                    config_dict = self._extract_dict_from_ast(node.value)
                    if self._is_lcel_config(config_dict):
                        endpoint = self._create_endpoint_from_config(config_dict, file_path)
                        if endpoint:
                            self.endpoints.append(endpoint)

                self.generic_visit(node)

            def _extract_chat_model_from_call(self, node, file_path):
                # Extract ChatModel configurations
                try:
                    provider = self._infer_provider_from_call_name(node.func.attr)
                    config = {}

                    for keyword in node.keywords:
                        if isinstance(keyword.value, ast.Str):
                            config[keyword.arg] = keyword.value.s
                        elif isinstance(keyword.value, ast.Num):
                            config[keyword.arg] = keyword.value.n
                        elif isinstance(keyword.value, ast.Constant):
                            config[keyword.arg] = keyword.value.value

                    endpoint_id = f"{provider.value}_{config.get('model', 'unknown')}_{id(node)}"

                    return LCELEndpoint(
                        endpoint_id=endpoint_id,
                        endpoint_type=EndpointType.CHAT_COMPLETION,
                        provider=provider,
                        base_url=config.get('base_url', ''),
                        model_name=config.get('model'),
                        configuration=config,
                        source_file=str(file_path),
                        source_line=node.lineno
                    )

                except Exception as e:
                    logger.debug(f"Error extracting chat model: {e}")
                    return None

            def _extract_llm_from_call(self, node, file_path):
                # Similar to chat model extraction
                return self._extract_chat_model_from_call(node, file_path)

            def _extract_model_from_name_call(self, node, file_path):
                # Extract from direct function calls
                return self._extract_chat_model_from_call(node, file_path)

            def _extract_dict_from_ast(self, dict_node):
                # Extract dictionary from AST node
                result = {}
                try:
                    for key, value in zip(dict_node.keys, dict_node.values):
                        if isinstance(key, ast.Str):
                            key_name = key.s
                        elif isinstance(key, ast.Constant):
                            key_name = key.value
                        else:
                            continue

                        if isinstance(value, ast.Str):
                            result[key_name] = value.s
                        elif isinstance(value, ast.Num):
                            result[key_name] = value.n
                        elif isinstance(value, ast.Constant):
                            result[key_name] = value.value

                except Exception:
                    pass

                return result

            def _is_lcel_config(self, config_dict):
                # Check if dictionary looks like LCEL configuration
                lcel_keys = [
                    'model', 'temperature', 'max_tokens', 'api_key',
                    'base_url', 'openai_api_key', 'anthropic_api_key'
                ]
                return any(key in config_dict for key in lcel_keys)

            def _create_endpoint_from_config(self, config_dict, file_path):
                # Create endpoint from configuration dictionary
                try:
                    provider = self._infer_provider_from_config(config_dict)
                    endpoint_id = f"config_{provider.value}_{id(config_dict)}"

                    return LCELEndpoint(
                        endpoint_id=endpoint_id,
                        endpoint_type=EndpointType.CHAT_COMPLETION,
                        provider=provider,
                        base_url=config_dict.get('base_url', ''),
                        model_name=config_dict.get('model'),
                        configuration=config_dict,
                        source_file=str(file_path)
                    )
                except Exception:
                    return None

            def _infer_provider_from_call_name(self, call_name):
                # Infer provider from function call name
                if 'OpenAI' in call_name:
                    return ModelProvider.OPENAI
                elif 'Anthropic' in call_name:
                    return ModelProvider.ANTHROPIC
                elif 'Google' in call_name:
                    return ModelProvider.GOOGLE
                else:
                    return ModelProvider.CUSTOM

            def _infer_provider_from_config(self, config_dict):
                # Infer provider from configuration keys
                if 'openai_api_key' in config_dict or 'OPENAI_API_KEY' in config_dict:
                    return ModelProvider.OPENAI
                elif 'anthropic_api_key' in config_dict or 'ANTHROPIC_API_KEY' in config_dict:
                    return ModelProvider.ANTHROPIC
                elif 'google_api_key' in config_dict or 'GOOGLE_API_KEY' in config_dict:
                    return ModelProvider.GOOGLE
                else:
                    return ModelProvider.CUSTOM

        visitor = LCELVisitor()
        visitor.visit(tree)

        return visitor.endpoints, visitor.models

    def _extract_from_python_regex(self, content: str, file_path: Path) -> Tuple[List[LCELEndpoint], List[LCELModel]]:
        """Extract LCEL configurations using regex patterns"""
        endpoints = []
        models = []

        # Define regex patterns for common LCEL constructions
        patterns = {
            'chat_openai': r'ChatOpenAI\s*\(\s*([^)]*)\)',
            'chat_anthropic': r'ChatAnthropic\s*\(\s*([^)]*)\)',
            'openai_call': r'OpenAI\s*\(\s*([^)]*)\)',
            'model_assignment': r'(\w+)\s*=\s*["\']?(gpt-|claude-|text-|davinci)[^"\']*["\']?',
            'api_key_pattern': r'(openai_api_key|anthropic_api_key|google_api_key)\s*[=:]\s*["\']?([^"\']*)["\']?',
            'base_url_pattern': r'base_url\s*[=:]\s*["\']([^"\']*)["\']',
        }

        for pattern_name, pattern in patterns.items():
            matches = re.finditer(pattern, content, re.IGNORECASE | re.MULTILINE)

            for match in matches:
                try:
                    endpoint = self._create_endpoint_from_regex_match(
                        pattern_name, match, file_path
                    )
                    if endpoint:
                        endpoints.append(endpoint)

                except Exception as e:
                    logger.debug(f"Error processing regex match: {e}")

        return endpoints, models

    def _create_endpoint_from_regex_match(
        self,
        pattern_name: str,
        match: re.Match,
        file_path: Path
    ) -> Optional[LCELEndpoint]:
        """Create endpoint from regex match"""
        try:
            if pattern_name in ['chat_openai', 'openai_call']:
                provider = ModelProvider.OPENAI
                endpoint_type = EndpointType.CHAT_COMPLETION
            elif pattern_name == 'chat_anthropic':
                provider = ModelProvider.ANTHROPIC
                endpoint_type = EndpointType.CHAT_COMPLETION
            else:
                provider = ModelProvider.CUSTOM
                endpoint_type = EndpointType.CUSTOM

            # Extract configuration from match
            config = {}
            if match.groups():
                config_text = match.group(1) if len(match.groups()) > 0 else match.group(0)
                config = self._parse_function_arguments(config_text)

            endpoint_id = f"{pattern_name}_{id(match)}_{int(time.time())}"

            return LCELEndpoint(
                endpoint_id=endpoint_id,
                endpoint_type=endpoint_type,
                provider=provider,
                base_url=config.get('base_url', ''),
                model_name=config.get('model'),
                configuration=config,
                source_file=str(file_path),
                source_line=self._get_line_number_from_match(match, file_path)
            )

        except Exception as e:
            logger.debug(f"Error creating endpoint from regex: {e}")
            return None

    def _parse_function_arguments(self, args_text: str) -> Dict[str, Any]:
        """Parse function arguments from text"""
        config = {}

        try:
            # Simple argument parsing
            arg_patterns = [
                r'model\s*=\s*["\']([^"\']*)["\']',
                r'temperature\s*=\s*([\d.]+)',
                r'max_tokens\s*=\s*(\d+)',
                r'base_url\s*=\s*["\']([^"\']*)["\']',
                r'api_key\s*=\s*["\']([^"\']*)["\']'
            ]

            for pattern in arg_patterns:
                match = re.search(pattern, args_text)
                if match:
                    key = pattern.split('\\s*=')[0]
                    value = match.group(1)

                    # Type conversion
                    if 'temperature' in key:
                        value = float(value)
                    elif 'max_tokens' in key:
                        value = int(value)

                    config[key] = value

        except Exception as e:
            logger.debug(f"Error parsing function arguments: {e}")

        return config

    def _get_line_number_from_match(self, match: re.Match, file_path: Path) -> Optional[int]:
        """Get line number for regex match"""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()

            # Count newlines before match start
            line_number = content[:match.start()].count('\n') + 1
            return line_number

        except Exception:
            return None

    def _scan_configuration_files(self) -> Tuple[List[LCELEndpoint], List[LCELModel]]:
        """Scan configuration files for LCEL settings"""
        endpoints = []
        models = []

        config_files = []
        for pattern in self.scan_patterns["config"]:
            config_files.extend(self.root_directory.rglob(pattern))

        for file_path in config_files:
            if file_path in self.scanned_files:
                continue

            try:
                file_endpoints, file_models = self._scan_config_file(file_path)
                endpoints.extend(file_endpoints)
                models.extend(file_models)
                self.scanned_files.add(file_path)

            except Exception as e:
                logger.warning(f"Error scanning config file {file_path}: {e}")

        return endpoints, models

    def _scan_config_file(self, file_path: Path) -> Tuple[List[LCELEndpoint], List[LCELModel]]:
        """Scan a single configuration file"""
        endpoints = []
        models = []

        try:
            suffix = file_path.suffix.lower()

            if suffix == '.json':
                config_data = self._load_json_config(file_path)
            elif suffix in ['.yaml', '.yml']:
                config_data = self._load_yaml_config(file_path)
            elif suffix == '.toml':
                config_data = self._load_toml_config(file_path)
            elif suffix in ['.cfg', '.ini']:
                config_data = self._load_ini_config(file_path)
            elif suffix == '.env':
                config_data = self._load_env_config(file_path)
            else:
                return endpoints, models

            # Extract endpoints and models from configuration
            if config_data:
                config_endpoints, config_models = self._extract_from_config_data(
                    config_data, file_path
                )
                endpoints.extend(config_endpoints)
                models.extend(config_models)

        except Exception as e:
            logger.debug(f"Error scanning config file {file_path}: {e}")

        return endpoints, models

    def _load_json_config(self, file_path: Path) -> Optional[Dict[str, Any]]:
        """Load JSON configuration file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.debug(f"Error loading JSON config {file_path}: {e}")
            return None

    def _load_yaml_config(self, file_path: Path) -> Optional[Dict[str, Any]]:
        """Load YAML configuration file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        except ImportError:
            logger.debug("PyYAML not available for YAML parsing")
            return None
        except Exception as e:
            logger.debug(f"Error loading YAML config {file_path}: {e}")
            return None

    def _load_toml_config(self, file_path: Path) -> Optional[Dict[str, Any]]:
        """Load TOML configuration file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return toml.load(f)
        except ImportError:
            logger.debug("toml library not available for TOML parsing")
            return None
        except Exception as e:
            logger.debug(f"Error loading TOML config {file_path}: {e}")
            return None

    def _load_ini_config(self, file_path: Path) -> Optional[Dict[str, Any]]:
        """Load INI configuration file"""
        try:
            config = configparser.ConfigParser()
            config.read(file_path)
            return {section: dict(config[section]) for section in config.sections()}
        except Exception as e:
            logger.debug(f"Error loading INI config {file_path}: {e}")
            return None

    def _load_env_config(self, file_path: Path) -> Optional[Dict[str, Any]]:
        """Load environment configuration file"""
        try:
            config = {}
            with open(file_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        config[key.strip()] = value.strip().strip('"\'')
            return config
        except Exception as e:
            logger.debug(f"Error loading ENV config {file_path}: {e}")
            return None

    def _extract_from_config_data(
        self,
        config_data: Dict[str, Any],
        file_path: Path
    ) -> Tuple[List[LCELEndpoint], List[LCELModel]]:
        """Extract endpoints and models from configuration data"""
        endpoints = []
        models = []

        try:
            # Look for LCEL-related configuration keys
            lcel_keys = [
                'openai', 'anthropic', 'google', 'llm', 'chat', 'model',
                'endpoints', 'providers', 'api_keys'
            ]

            for key, value in config_data.items():
                key_lower = key.lower()

                if any(lcel_key in key_lower for lcel_key in lcel_keys):
                    if isinstance(value, dict):
                        # Extract from nested configuration
                        nested_endpoints, nested_models = self._extract_from_nested_config(
                            key, value, file_path
                        )
                        endpoints.extend(nested_endpoints)
                        models.extend(nested_models)

                    elif isinstance(value, str) and any(provider in value.lower()
                                                       for provider in ['gpt-', 'claude-', 'text-']):
                        # Direct model name
                        model = self._create_model_from_name(key, value, file_path)
                        if model:
                            models.append(model)

        except Exception as e:
            logger.debug(f"Error extracting from config data: {e}")

        return endpoints, models

    def _extract_from_nested_config(
        self,
        parent_key: str,
        config: Dict[str, Any],
        file_path: Path
    ) -> Tuple[List[LCELEndpoint], List[LCELModel]]:
        """Extract from nested configuration"""
        endpoints = []
        models = []

        try:
            # Infer provider from parent key
            provider = self._infer_provider_from_key(parent_key)

            # Look for endpoint configuration
            if 'base_url' in config or 'api_key' in config or 'model' in config:
                endpoint_id = f"config_{parent_key}_{id(config)}"

                endpoint = LCELEndpoint(
                    endpoint_id=endpoint_id,
                    endpoint_type=EndpointType.CHAT_COMPLETION,
                    provider=provider,
                    base_url=config.get('base_url', ''),
                    api_key_name=config.get('api_key_name'),
                    model_name=config.get('model'),
                    configuration=config,
                    source_file=str(file_path)
                )

                endpoints.append(endpoint)

            # Look for model configurations
            if 'models' in config and isinstance(config['models'], list):
                for model_config in config['models']:
                    if isinstance(model_config, str):
                        model = self._create_model_from_name(parent_key, model_config, file_path)
                        if model:
                            models.append(model)
                    elif isinstance(model_config, dict):
                        model = self._create_model_from_config(model_config, provider, file_path)
                        if model:
                            models.append(model)

        except Exception as e:
            logger.debug(f"Error extracting from nested config: {e}")

        return endpoints, models

    def _infer_provider_from_key(self, key: str) -> ModelProvider:
        """Infer provider from configuration key"""
        key_lower = key.lower()

        if 'openai' in key_lower:
            return ModelProvider.OPENAI
        elif 'anthropic' in key_lower:
            return ModelProvider.ANTHROPIC
        elif 'google' in key_lower:
            return ModelProvider.GOOGLE
        elif 'azure' in key_lower:
            return ModelProvider.AZURE_OPENAI
        elif 'cohere' in key_lower:
            return ModelProvider.COHERE
        elif 'huggingface' in key_lower or 'hf' in key_lower:
            return ModelProvider.HUGGINGFACE
        else:
            return ModelProvider.CUSTOM

    def _create_model_from_name(
        self,
        context: str,
        model_name: str,
        file_path: Path
    ) -> Optional[LCELModel]:
        """Create model from name string"""
        try:
            provider = self._infer_provider_from_model_name(model_name)
            capabilities = self._infer_capabilities_from_model_name(model_name)

            model_id = f"{provider.value}_{model_name}_{id(model_name)}"

            return LCELModel(
                model_id=model_id,
                model_name=model_name,
                provider=provider,
                capabilities=capabilities,
                source_file=str(file_path)
            )

        except Exception as e:
            logger.debug(f"Error creating model from name: {e}")
            return None

    def _create_model_from_config(
        self,
        config: Dict[str, Any],
        provider: ModelProvider,
        file_path: Path
    ) -> Optional[LCELModel]:
        """Create model from configuration dictionary"""
        try:
            model_name = config.get('name') or config.get('model')
            if not model_name:
                return None

            capabilities = self._infer_capabilities_from_config(config)
            model_id = f"{provider.value}_{model_name}_{id(config)}"

            return LCELModel(
                model_id=model_id,
                model_name=model_name,
                provider=provider,
                capabilities=capabilities,
                context_length=config.get('context_length') or config.get('max_context'),
                max_tokens=config.get('max_tokens'),
                supports_streaming=config.get('supports_streaming', False),
                supports_function_calling=config.get('supports_function_calling', False),
                metadata=config,
                source_file=str(file_path)
            )

        except Exception as e:
            logger.debug(f"Error creating model from config: {e}")
            return None

    def _infer_provider_from_model_name(self, model_name: str) -> ModelProvider:
        """Infer provider from model name"""
        model_lower = model_name.lower()

        if model_lower.startswith('gpt-') or 'openai' in model_lower:
            return ModelProvider.OPENAI
        elif model_lower.startswith('claude-') or 'anthropic' in model_lower:
            return ModelProvider.ANTHROPIC
        elif model_lower.startswith('gemini-') or 'google' in model_lower:
            return ModelProvider.GOOGLE
        elif 'cohere' in model_lower:
            return ModelProvider.COHERE
        else:
            return ModelProvider.CUSTOM

    def _infer_capabilities_from_model_name(self, model_name: str) -> List[ModelCapability]:
        """Infer capabilities from model name"""
        capabilities = [ModelCapability.TEXT_GENERATION]  # Base capability
        model_lower = model_name.lower()

        # Code-focused models
        if any(keyword in model_lower for keyword in ['code', 'codex', 'programmer']):
            capabilities.append(ModelCapability.CODE_GENERATION)

        # Reasoning models
        if any(keyword in model_lower for keyword in ['reasoning', 'think', 'logic']):
            capabilities.append(ModelCapability.REASONING)

        # Analysis models
        if any(keyword in model_lower for keyword in ['analyze', 'analysis', 'review']):
            capabilities.append(ModelCapability.ANALYSIS)

        # Function calling
        if any(keyword in model_lower for keyword in ['function', 'tool', 'api']):
            capabilities.append(ModelCapability.FUNCTION_CALLING)

        # Vision models
        if any(keyword in model_lower for keyword in ['vision', 'visual', 'image']):
            capabilities.append(ModelCapability.VISION)

        return capabilities

    def _infer_capabilities_from_config(self, config: Dict[str, Any]) -> List[ModelCapability]:
        """Infer capabilities from configuration"""
        capabilities = [ModelCapability.TEXT_GENERATION]

        # Check explicit capabilities
        if 'capabilities' in config:
            config_capabilities = config['capabilities']
            if isinstance(config_capabilities, list):
                for cap_name in config_capabilities:
                    try:
                        capability = ModelCapability(cap_name.lower())
                        capabilities.append(capability)
                    except ValueError:
                        pass

        # Infer from configuration keys
        if config.get('supports_function_calling', False):
            capabilities.append(ModelCapability.FUNCTION_CALLING)

        if config.get('supports_vision', False):
            capabilities.append(ModelCapability.VISION)

        if config.get('supports_code', False):
            capabilities.append(ModelCapability.CODE_GENERATION)

        return list(set(capabilities))  # Remove duplicates

    def _scan_notebook_files(self) -> Tuple[List[LCELEndpoint], List[LCELModel]]:
        """Scan Jupyter notebook files"""
        endpoints = []
        models = []

        notebook_files = []
        for pattern in self.scan_patterns["notebooks"]:
            notebook_files.extend(self.root_directory.rglob(pattern))

        for file_path in notebook_files:
            if file_path in self.scanned_files:
                continue

            try:
                file_endpoints, file_models = self._scan_notebook_file(file_path)
                endpoints.extend(file_endpoints)
                models.extend(file_models)
                self.scanned_files.add(file_path)

            except Exception as e:
                logger.warning(f"Error scanning notebook file {file_path}: {e}")

        return endpoints, models

    def _scan_notebook_file(self, file_path: Path) -> Tuple[List[LCELEndpoint], List[LCELModel]]:
        """Scan a single Jupyter notebook file"""
        endpoints = []
        models = []

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                notebook_data = json.load(f)

            # Extract code from cells
            code_content = ""
            for cell in notebook_data.get('cells', []):
                if cell.get('cell_type') == 'code':
                    source = cell.get('source', [])
                    if isinstance(source, list):
                        code_content += '\n'.join(source) + '\n'
                    elif isinstance(source, str):
                        code_content += source + '\n'

            # Scan extracted code
            if code_content:
                regex_endpoints, regex_models = self._extract_from_python_regex(
                    code_content, file_path
                )
                endpoints.extend(regex_endpoints)
                models.extend(regex_models)

        except Exception as e:
            logger.debug(f"Error scanning notebook file {file_path}: {e}")

        return endpoints, models

    def _scan_documentation_files(self) -> Tuple[List[LCELEndpoint], List[LCELModel]]:
        """Scan documentation files for LCEL examples"""
        endpoints = []
        models = []

        doc_files = []
        for pattern in self.scan_patterns["docs"]:
            doc_files.extend(self.root_directory.rglob(pattern))

        for file_path in doc_files:
            if file_path in self.scanned_files:
                continue

            try:
                file_endpoints, file_models = self._scan_doc_file(file_path)
                endpoints.extend(file_endpoints)
                models.extend(file_models)
                self.scanned_files.add(file_path)

            except Exception as e:
                logger.warning(f"Error scanning doc file {file_path}: {e}")

        return endpoints, models

    def _scan_doc_file(self, file_path: Path) -> Tuple[List[LCELEndpoint], List[LCELModel]]:
        """Scan a single documentation file"""
        endpoints = []
        models = []

        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()

            # Look for code blocks with LCEL examples
            code_block_pattern = r'```(?:python)?\s*(.*?)```'
            code_blocks = re.findall(code_block_pattern, content, re.DOTALL)

            for code_block in code_blocks:
                regex_endpoints, regex_models = self._extract_from_python_regex(
                    code_block, file_path
                )
                endpoints.extend(regex_endpoints)
                models.extend(regex_models)

            # Look for model names mentioned in text
            model_mentions = re.findall(
                r'\b(gpt-[a-z0-9-]+|claude-[a-z0-9-]+|text-[a-z0-9-]+|davinci-[a-z0-9-]*)\b',
                content, re.IGNORECASE
            )

            for model_name in set(model_mentions):  # Remove duplicates
                model = self._create_model_from_name("documentation", model_name, file_path)
                if model:
                    models.append(model)

        except Exception as e:
            logger.debug(f"Error scanning doc file {file_path}: {e}")

        return endpoints, models

class LCELResourceManager:
    """Manages discovered LCEL endpoints and models"""

    def __init__(self, workspace_directory: str):
        self.workspace_directory = workspace_directory
        self.endpoints: Dict[str, LCELEndpoint] = {}
        self.models: Dict[str, LCELModel] = {}
        self.provider_capabilities: Dict[ModelProvider, List[ModelCapability]] = defaultdict(list)
        self.capability_models: Dict[ModelCapability, List[str]] = defaultdict(list)

        # Monitoring
        self.last_scan_time = None
        self.monitoring_active = False
        self.monitoring_thread = None

    def update_resources(
        self,
        endpoints: List[LCELEndpoint],
        models: List[LCELModel]
    ):
        """Update managed resources"""
        logger.info(f"Updating resources: {len(endpoints)} endpoints, {len(models)} models")

        # Update endpoints
        for endpoint in endpoints:
            self.endpoints[endpoint.endpoint_id] = endpoint

        # Update models
        for model in models:
            self.models[model.model_id] = model

            # Update capability mappings
            for capability in model.capabilities:
                if capability not in self.provider_capabilities[model.provider]:
                    self.provider_capabilities[model.provider].append(capability)

                if model.model_id not in self.capability_models[capability]:
                    self.capability_models[capability].append(model.model_id)

        self.last_scan_time = datetime.now()
        self._save_resources_to_file()

    def get_models_by_capability(self, capability: ModelCapability) -> List[LCELModel]:
        """Get models that support a specific capability"""
        model_ids = self.capability_models.get(capability, [])
        return [self.models[model_id] for model_id in model_ids if model_id in self.models]

    def get_endpoints_by_provider(self, provider: ModelProvider) -> List[LCELEndpoint]:
        """Get endpoints for a specific provider"""
        return [ep for ep in self.endpoints.values() if ep.provider == provider]

    def get_best_model_for_task(
        self,
        required_capabilities: List[ModelCapability],
        preferred_provider: Optional[ModelProvider] = None,
        max_cost: Optional[float] = None
    ) -> Optional[LCELModel]:
        """Get best model for specific task requirements"""
        candidates = []

        for model in self.models.values():
            # Check capability match
            model_capabilities = set(model.capabilities)
            required_set = set(required_capabilities)

            if not required_set.issubset(model_capabilities):
                continue  # Model doesn't have required capabilities

            # Check provider preference
            if preferred_provider and model.provider != preferred_provider:
                continue

            # Check cost constraints (simplified)
            if max_cost and model.cost_per_token.get('input', 0) > max_cost:
                continue

            # Calculate suitability score
            capability_score = len(model_capabilities.intersection(required_set)) / len(required_set)
            context_score = min(1.0, (model.context_length or 4000) / 8000)  # Normalize to 8k context

            suitability_score = capability_score * 0.7 + context_score * 0.3
            candidates.append((model, suitability_score))

        if candidates:
            # Return best candidate
            candidates.sort(key=lambda x: x[1], reverse=True)
            return candidates[0][0]

        return None

    def start_monitoring(self, scan_interval: int = 3600):
        """Start monitoring for resource changes"""
        if self.monitoring_active:
            return

        self.monitoring_active = True
        self.monitoring_thread = threading.Thread(
            target=self._monitoring_loop,
            args=(scan_interval,),
            daemon=True
        )
        self.monitoring_thread.start()
        logger.info(f"Started resource monitoring with {scan_interval}s interval")

    def _monitoring_loop(self, scan_interval: int):
        """Monitoring loop for resource changes"""
        scanner = CodebaseScanner(self.workspace_directory)

        while self.monitoring_active:
            try:
                # Perform periodic scan
                endpoints, models = scanner.scan_codebase()
                self.update_resources(endpoints, models)

                # Sleep for scan interval
                time.sleep(scan_interval)

            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                time.sleep(60)  # Wait before retrying

    def stop_monitoring(self):
        """Stop resource monitoring"""
        self.monitoring_active = False
        if self.monitoring_thread and self.monitoring_thread.is_alive():
            self.monitoring_thread.join(timeout=5.0)

    def _save_resources_to_file(self):
        """Save discovered resources to file"""
        try:
            resources_data = {
                "last_updated": datetime.now().isoformat(),
                "endpoints": {eid: ep.to_dict() for eid, ep in self.endpoints.items()},
                "models": {mid: model.to_dict() for mid, model in self.models.items()},
                "summary": {
                    "total_endpoints": len(self.endpoints),
                    "total_models": len(self.models),
                    "providers": list(set(ep.provider.value for ep in self.endpoints.values())),
                    "capabilities": list(set(cap.value for caps in self.capability_models.keys() for cap in [caps]))
                }
            }

            output_file = Path(self.workspace_directory) / "discovered_lcel_resources.json"
            with open(output_file, 'w') as f:
                json.dump(resources_data, f, indent=2, default=str)

            logger.info(f"Saved resource data to {output_file}")

        except Exception as e:
            logger.error(f"Error saving resources to file: {e}")

    def get_resource_statistics(self) -> Dict[str, Any]:
        """Get comprehensive resource statistics"""
        stats = {
            "last_scan_time": self.last_scan_time.isoformat() if self.last_scan_time else None,
            "total_endpoints": len(self.endpoints),
            "total_models": len(self.models),
            "endpoints_by_provider": {},
            "models_by_provider": {},
            "capabilities_available": [],
            "models_by_capability": {}
        }

        # Provider distribution
        for endpoint in self.endpoints.values():
            provider = endpoint.provider.value
            stats["endpoints_by_provider"][provider] = stats["endpoints_by_provider"].get(provider, 0) + 1

        for model in self.models.values():
            provider = model.provider.value
            stats["models_by_provider"][provider] = stats["models_by_provider"].get(provider, 0) + 1

        # Capability analysis
        all_capabilities = set()
        for model in self.models.values():
            all_capabilities.update(model.capabilities)

        stats["capabilities_available"] = [cap.value for cap in all_capabilities]

        for capability in all_capabilities:
            model_count = len(self.get_models_by_capability(capability))
            stats["models_by_capability"][capability.value] = model_count

        return stats

def main():
    """Main execution function for testing"""
    workspace = os.getcwd()

    # Create scanner and resource manager
    scanner = CodebaseScanner(workspace)
    resource_manager = LCELResourceManager(workspace)

    try:
        print("\n" + "="*60)
        print("LCEL ENDPOINT AND MODEL DISCOVERY")
        print("="*60)

        print(f"Scanning codebase from: {workspace}")

        # Perform initial scan
        endpoints, models = scanner.scan_codebase()

        print(f"\nDiscovery Results:")
        print(f"  Endpoints found: {len(endpoints)}")
        print(f"  Models found: {len(models)}")

        if endpoints:
            print(f"\nEndpoint Details:")
            for endpoint in endpoints[:5]:  # Show first 5
                print(f"  - {endpoint.endpoint_id}: {endpoint.provider.value} ({endpoint.endpoint_type.value})")
                if endpoint.model_name:
                    print(f"    Model: {endpoint.model_name}")
                if endpoint.source_file:
                    print(f"    Source: {Path(endpoint.source_file).name}")

        if models:
            print(f"\nModel Details:")
            for model in models[:5]:  # Show first 5
                print(f"  - {model.model_name}: {model.provider.value}")
                print(f"    Capabilities: {[cap.value for cap in model.capabilities]}")
                if model.source_file:
                    print(f"    Source: {Path(model.source_file).name}")

        # Update resource manager
        resource_manager.update_resources(endpoints, models)

        # Display statistics
        stats = resource_manager.get_resource_statistics()
        print(f"\n" + "="*60)
        print("RESOURCE STATISTICS")
        print("="*60)

        print(f"Total Endpoints: {stats['total_endpoints']}")
        print(f"Total Models: {stats['total_models']}")

        if stats["endpoints_by_provider"]:
            print(f"\nEndpoints by Provider:")
            for provider, count in stats["endpoints_by_provider"].items():
                print(f"  {provider}: {count}")

        if stats["models_by_provider"]:
            print(f"\nModels by Provider:")
            for provider, count in stats["models_by_provider"].items():
                print(f"  {provider}: {count}")

        if stats["capabilities_available"]:
            print(f"\nAvailable Capabilities:")
            for capability in stats["capabilities_available"]:
                count = stats["models_by_capability"].get(capability, 0)
                print(f"  {capability}: {count} models")

        # Test model selection
        print(f"\n" + "="*60)
        print("MODEL SELECTION EXAMPLES")
        print("="*60)

        # Example 1: Code generation
        code_model = resource_manager.get_best_model_for_task(
            [ModelCapability.CODE_GENERATION, ModelCapability.TEXT_GENERATION]
        )
        if code_model:
            print(f"Best code generation model: {code_model.model_name} ({code_model.provider.value})")
        else:
            print("No suitable code generation model found")

        # Example 2: Analysis task
        analysis_model = resource_manager.get_best_model_for_task(
            [ModelCapability.ANALYSIS, ModelCapability.REASONING]
        )
        if analysis_model:
            print(f"Best analysis model: {analysis_model.model_name} ({analysis_model.provider.value})")
        else:
            print("No suitable analysis model found")

    except KeyboardInterrupt:
        print("\nStopping discovery system...")

    except Exception as e:
        logger.error(f"Error in main execution: {e}")

    finally:
        resource_manager.stop_monitoring()

if __name__ == "__main__":
    main()