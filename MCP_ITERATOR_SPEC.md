# MCP Iterator Specification - Authoritative Definition

## Core Concept

The MCP Iterator is a **brute-force LCEL reactive system** that evolves a cpp2 transpiler through repeated failure and adaptation.

## The Three-Stage Bootstrap Chain

```
Stage0 (C++ stub) → builds → Stage1 (cpp2 transpiler) → attempts → C++ output
                                         ↑                              ↓
                                         └──── LCEL evolves ←──── fails to compile
```

## Components

### 1. Stage0: C++ Bootstrap Stub
- Minimal C++ transpiler that can build basic cpp2 code
- Just enough functionality to bootstrap Stage1

### 2. Stage1: cpp2 Transpiler
- Written in cpp2 (based on docs/cpp{front,2}/*.md specs)
- Built by Stage0
- Attempts to transpile cpp2 → C++
- **Will fail initially** - this is expected

### 3. LCEL Brute-Force Reactor (Using SOTA Models)
- Uses state-of-the-art language models (Claude, GPT-4, etc.)
- Monitors Stage1 transpilation attempts
- Captures failures via MCP protocol
- Applies **intelligent** brute-force variations using SOTA model understanding:
  - Grammar rules (model understands parsing theory)
  - Lexer patterns (model knows tokenization rules)
  - AST transformations (model grasps tree structures)
  - C++ emission templates (model has deep C++ knowledge)
- Evolves both:
  - The cpp2→C++ transpiler capabilities
  - Its own LCEL analysis efficiency

## The Iterator Loop

```python
while not stage1_self_hosts():
    # Stage1 attempts to transpile cpp2
    result = stage1.transpile(cpp2_source)

    if result.failed():
        # MCP captures failure context
        failure = mcp.capture(result.error, result.partial_ast, result.tokens)

        # LCEL uses SOTA models (Claude/GPT-4) to understand and fix
        # Not random mutations - intelligent, informed variations
        variations = lcel.sota_model.analyze_and_generate(
            failure_context=failure,
            transpiler_state=current_grammar,
            knowledge="Deep C++/cpp2 semantics"
        )

        # Test variations in parallel
        for variant in variations:
            if test_variant_compiles(variant):
                stage1.apply_fix(variant)
                lcel.learn_pattern(failure, variant)  # Self-optimization
                break

    # LCEL evolves its own efficiency
    lcel.optimize_self(success_patterns, failure_patterns)
```

## MCP Protocol Messages

```json
// Capture transpilation failure
{"cmd": "capture", "stage": "transpile", "file": "test.cpp2", "error": "AST incomplete"}

// LCEL generates variation
{"cmd": "mutate", "target": "grammar", "rule": "template_decl", "variation": 42}

// Test compilation result
{"cmd": "test", "variant_id": 42, "result": "success", "c++_compiles": true}

// Apply successful mutation
{"cmd": "apply", "variant_id": 42, "component": "parser/template_parser.cpp2"}
```

## Evolution Targets

1. **Grammar Evolution**: Lexer/Parser rules that handle more cpp2 constructs
2. **AST Evolution**: Node types and transformations
3. **Emitter Evolution**: C++ code generation patterns
4. **LCEL Evolution**: The analysis system optimizes itself

## Success Criteria

- Stage1 can transpile itself (self-hosting achieved)
- Stage1 output compiles with standard C++ compiler
- LCEL reaction time decreases with each iteration
- Pattern recognition improves (87% unknown → <10% unknown)

## Key Principle

**Brute-force reactivity**: Instead of carefully designing each transpiler component, we:
1. Let it fail
2. Capture the failure precisely
3. Generate many variations quickly
4. Keep what works
5. Learn from what worked

The system discovers the correct transpiler implementation through evolutionary pressure rather than deliberate design.