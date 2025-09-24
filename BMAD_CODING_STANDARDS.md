# BMAD Coding Standards for Autonomous Agent Systems

## Core Principles

### 1. Clean Source Tree Discipline
- **NEVER** emit logs, outputs, or artifacts to source directories
- **ALL** generated content → `.target/{bin,lib,share,etc,doc}` hierarchy
- Source tree pollution = immediate rejection
- Exception: `build.ninja` controls everything from project root

### 2. Single Build System Control
- **ONE** `build.ninja` file controls all builds
- No shell scripts, makefiles, or ad-hoc builds
- Ninja rules must be atomic and deterministic
- All dependencies explicitly declared in ninja

### 3. Module Hierarchy Enforcement
- Follow `.target/{bin,lib,share,etc,doc}` structure religiously
- No flat file dumps in `.target/`
- Each module gets dedicated namespace in hierarchy
- State persistence: `.target/share/{module_name}/data/`

### 4. 500 LOC Maximum for LLM Consumables
- **Hard limit**: 500 lines per file for LLM processing
- Break complex modules into focused components
- Each file serves single responsibility
- Composition over monolithic implementations

## Hook-Based Architecture Standards

### Exit Code Discipline
```python
# Standard exit codes (Dan's pattern)
EXIT_SUCCESS = 0      # Proceed
EXIT_BLOCK = 2        # Block operation
EXIT_ERROR = 1        # System error
```

### JSON State Transfer Protocol
```python
# All agent coordination via JSON state transfer
@dataclass
class AgentStateTransfer:
    source_agent: str
    target_agent: str
    task_id: str
    session_id: str
    state_data: Dict[str, Any]
    transfer_timestamp: float
    exit_code: int = 0
```

### Hook Lifecycle Enforcement
1. **AgentTaskSubmit** - Validate before delegation
2. **PreAgentDelegation** - Resource/state checks
3. **PreToolUse** - Tool permission validation
4. **PostToolUse** - Result logging
5. **AgentNotification** - Error/warning handling
6. **AgentTaskStop** - Completion control
7. **AgentCompletion** - Chain coordination
8. **PreTranscriptCompact** - State preservation

## File Organization Standards

### Agent Module Structure
```
autonomous_agents/
├── autonomous_agents/
│   ├── __init__.py                    # Package entry (< 50 LOC)
│   └── specialization/
│       ├── __init__.py                # Module entry (< 50 LOC)
│       ├── pattern_analyzer.py        # AST analysis (< 500 LOC)
│       ├── hooks_flow_control.py      # Hook management (< 500 LOC)
│       ├── agent_lifecycle_hooks.py   # 8 lifecycle hooks (< 500 LOC)
│       ├── json_state_coordinator.py  # State coordination (< 500 LOC)
│       └── transcript_manager.py      # Claude patterns (< 500 LOC)
├── pyproject.toml                     # Build config
└── README.md                          # Usage docs
```

### .target/ Hierarchy Standards
```
.target/
├── bin/                    # Executables
├── lib/                    # Libraries
├── share/
│   └── autonomous_agents/
│       ├── data/           # Persistent state
│       ├── coordination/   # Session coordination
│       ├── isolation/      # Agent contexts
│       └── hooks/          # Hook definitions
├── etc/                    # Configuration
├── doc/                    # Generated docs
├── reports/                # Analysis reports
└── logs/                   # Execution logs
```

## Security and Safety Standards

### Tool Permission Model
- Agents get explicit tool allowlist
- File writes restricted to `.target/` only
- Bash commands validated against safe patterns
- No sudo, rm -rf, or destructive operations

### Context Isolation
- Each agent gets isolated workspace
- State persistence in agent-specific directories
- No cross-agent file access
- Clean context on agent completion

## Performance Standards

### Resource Constraints
- Memory usage monitoring per agent
- Execution time limits with timeouts
- Graceful degradation under resource pressure
- Circuit breaker patterns for failed agents

### Monitoring Requirements
- JSON logging for all agent interactions
- Performance metrics collection
- State transfer audit trail
- Session replay capability

## Production Armoring Requirements

### Error Recovery Patterns
```python
# Dan's graceful error handling pattern
try:
    result = risky_operation()
except Exception:
    # Silent failure - don't break the system
    result = fallback_operation()
```

### Fallback Chain Implementation
- Primary service → Secondary service → Local fallback
- No single point of failure
- Graceful service degradation
- User notification on fallback activation

### State Validation
- JSON schema validation for all state transfers
- Corruption detection and recovery
- Checkpoint/rollback mechanisms
- State integrity verification

## Build System Integration

### Ninja Build Rules
```ninja
# Python wheel with .target/ isolation
rule build_wheel
  command = cd $in && mkdir -p .target/wheels && python -m build --wheel --outdir .target/wheels

# Install to .target/ hierarchy
rule install_wheel_target
  command = mkdir -p .target && pip install --prefix .target --no-deps $in

# Specialization test execution
rule run_specialization_test
  command = PYTHONPATH=.target/lib/python3.*/site-packages python -m autonomous_agents.specialization.test_runner --regression-tests src/stage1/regression-tests --output .target/reports/specialization_report.json
```

### Dependencies and Isolation
- No system-wide dependencies
- All dependencies in .target/ or explicit ninja rules
- Reproducible builds across environments
- Version pinning for production stability

## Testing and Validation Standards

### Agent Testing Framework
- Hook validation tests
- State transfer integrity tests
- Error injection and recovery tests
- Performance regression tests

### Integration Testing
- Full agent chain execution
- Resource constraint testing
- Failure mode validation
- Build system integration tests

## Documentation Requirements

### Code Documentation
- Docstrings for all public APIs
- Type hints mandatory
- Usage examples in docstrings
- Architecture decision records (ADRs)

### Operational Documentation
- Agent configuration guides
- Hook customization examples
- Troubleshooting guides
- Performance tuning guides

## Enforcement and Review

### Pre-commit Hooks
- 500 LOC limit validation
- .target/ isolation checking
- Hook lifecycle validation
- JSON state transfer validation

### Code Review Requirements
- Security review for tool permissions
- Architecture review for agent design
- Performance review for resource usage
- Documentation completeness review

---

**BMAD Armoring Philosophy**: Battle-tested patterns, graceful failures, explicit constraints, and production-ready robustness from day one.