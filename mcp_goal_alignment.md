# MCP Build Iterator - Goal Alignment & Implementation

## Current Status: Simulation vs Reality Gap

The MCP marathon demo processed **68 actual log files** but revealed a critical issue:
- **59/68 logs** classified as "unknown" error type (87%)
- **Only 9/68 logs** properly classified with actionable patterns (13%)
- **Template parsing** identified in 9 cases, **syntax errors** in 1, **memory safety** in 1

## Immediate Goals - Week 1

### Goal 1: Fix Pattern Recognition Accuracy
**Target**: 80% classification accuracy for real Stage1 failures

**Implementation**:
```python
# Enhanced pattern detection in mcp_log_processor.py
error_patterns = {
    'cpp2_syntax': {
        'regex': r'cpp2.*syntax|:.*expected|unexpected.*token|parse.*failed',
        'examples': ['test_3_stage1_parsing_test.log'],
        'category': 'syntax_error'
    },
    'mixed_cpp_integration': {
        'regex': r'mixed-.*|cpp1.*cpp2|#include.*error',
        'examples': ['test_7_mixed-allcpp1-hello.log'],
        'category': 'integration_error'
    },
    'bounds_safety': {
        'regex': r'bounds.*safety|assert.*bounds|span.*error',
        'examples': ['test_9_mixed-bounds-check.log'],
        'category': 'safety_error'
    }
}
```

### Goal 2: Build Actual Stage1 Transpiler Integration
**Target**: MCP processes real Stage1 build failures, not just logs

**Implementation**:
```bash
# Create working build integration
echo '{"cmd":"init"}' | ninja_mcp_wrapper.sh
echo '{"cmd":"build","target":"stage1_transpiler"}' | ninja_mcp_wrapper.sh
echo '{"cmd":"test","suite":"regression"}' | ninja_mcp_wrapper.sh
```

### Goal 3: Concrete Fix Generation
**Target**: Generate actual code fixes, not just recommendations

**Real Examples from Logs**:
- `test_32_mixed-inspect-templates.log` → Add template stub parsing
- `test_11_mixed-bounds-safety-with-assert.log` → Implement bounds checking AST nodes
- `test_16_mixed-captures-in-expressions-and-postconditions.log` → Fix capture parsing

## Specific Technical Goals

### Stage1 Transpiler Completion Targets

1. **Template Support** (9 failures identified)
   - Add basic template declaration parsing
   - Implement concept syntax recognition
   - Create template stub AST nodes

2. **Mixed Cpp1/Cpp2 Integration** (15+ failures)
   - Improve #include directive handling
   - Fix comment parsing edge cases
   - Handle mixed syntax properly

3. **Bounds Safety Implementation** (8 failures)
   - Add assert statement parsing
   - Implement bounds checking expressions
   - Create safety contract AST nodes

4. **Expression Parsing Enhancement** (12 failures)
   - Fix capture expression parsing
   - Improve postfix expression handling
   - Handle complex initializer syntax

## Actionable MCP Integration Plan

### Phase 1: Real Build Integration (3 days)
```bash
# Build wrapper that feeds real failures to MCP
create_ninja_mcp_bridge.sh
  ├── Intercept ninja build failures
  ├── Format as structured logs
  ├── Feed to MCP for analysis
  └── Generate specific code patches

# Target: Process actual Stage1 build failures in real-time
```

### Phase 2: Pattern Learning from Real Data (2 days)
```python
# Train on actual failure patterns from logs
real_patterns = extract_patterns_from_logs([
    'test_32_mixed-inspect-templates.log',      # Template parsing missing
    'test_11_mixed-bounds-safety-with-assert.log',  # Bounds safety unimplemented
    'test_16_mixed-captures-in-expressions-and-postconditions.log'  # Capture parsing broken
])

# Generate actual AST node implementations
generate_ast_fixes(real_patterns)
```

### Phase 3: Automated Fix Application (2 days)
```cpp2
// Auto-generate missing AST nodes
class TemplateStubNode : ASTNode {
    // Generated from MCP analysis of template failures
    parse_template_declaration: (tokens: TokenStream&) -> bool;
    emit_cpp_stub: () -> std::string;
}

class BoundsSafetyNode : ASTNode {
    // Generated from MCP analysis of bounds failures
    parse_assert_bounds: (tokens: TokenStream&) -> bool;
    validate_bounds_expression: () -> bool;
}
```

## Measurable Success Criteria

### Week 1 Targets:
- [ ] **80%+ pattern recognition** accuracy on real Stage1 logs
- [ ] **5+ actual AST node implementations** generated from MCP analysis
- [ ] **Real-time build failure** processing (not just log analysis)
- [ ] **3+ specific Stage1 features** implemented from failure patterns

### Week 2 Targets:
- [ ] **50%+ reduction** in Stage1 transpiler test failures
- [ ] **Automated patch generation** for common failure patterns
- [ ] **CI integration** that applies MCP-generated fixes
- [ ] **Pattern learning** demonstrates measurable improvement

## Resource Allocation

**Immediate Actions (Today)**:
1. Fix pattern recognition to handle real Stage1 error types
2. Create ninja build wrapper for real-time MCP integration
3. Generate actual code fixes for top 3 failure categories

**Dependencies to Address**:
- Stage1 transpiler build system integration
- Real error log format standardization
- AST node generation templates

## Success Metrics Dashboard

```yaml
pattern_recognition_accuracy: 13% → 80% (target)
actual_fixes_generated: 0 → 5+ (this week)
build_failures_resolved: 0% → 30% (this month)
automated_pattern_learning: false → true (this week)
ci_integration: none → full (next week)
```

The key insight: **Stop simulating, start fixing actual Stage1 transpiler problems using MCP intelligence.**