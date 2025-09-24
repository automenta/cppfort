# Evolution Iterator API Specification

## Overview

The Evolution Iterator API provides a comprehensive framework for orchestrating the co-evolution of three interconnected system components:

1. **LCEL Agents** - AI-driven analysis and mutation generation
2. **Stage0 C++ Compiler** - Bootstrap transpiler with tokenization
3. **Cpp2 Transpiler** - Advanced syntax transpilation to C++

The API enables iterative failure analysis, targeted mutation generation, and continuous system improvement through intelligent feedback loops.

## Core Classes

### EvolutionIteratorTrap

The main orchestration class that manages the evolutionary process across all system components.

#### Constructor

```python
EvolutionIteratorTrap()
```

Initializes the evolution iterator with:

- Evolution history tracking
- Strategy definitions for different scenarios
- Mutation generators for each system component
- LCEL orchestration integration

#### Key Methods

##### `run_evolution_iteration(failure_context, strategy)`

Runs a single evolution iteration with the specified strategy.

**Parameters:**

- `failure_context` (Dict[str, Any]): Context from failed transpilation attempt
- `strategy` (EvolutionStrategy): Evolution strategy to apply

**Returns:** `EvolutionIteration` object with results

**Process:**

1. Generates mutations for target systems
2. Applies and tests top mutations
3. Extracts learning insights
4. Determines next iteration strategy

##### `run_evolutionary_trap(executable_path, output_file, max_evolution_cycles=3)`

Main entry point for running the complete evolutionary trap.

**Parameters:**

- `executable_path` (str): Path to transpiler executable to evolve
- `output_file` (str): Path for evolution output
- `max_evolution_cycles` (int): Maximum evolution cycles (default: 3)

**Returns:** Dict with evolution summary and results

### EvolutionStrategy

Defines strategies for system evolution with different focus areas.

#### Attributes

- `name` (str): Strategy identifier
- `target_systems` (List[EvolutionTarget]): Systems to evolve
- `mutation_types` (List[str]): Types of mutations to generate
- `success_criteria` (Dict[str, float]): Metrics for success evaluation
- `max_iterations` (int): Maximum iterations for this strategy
- `convergence_threshold` (float): Threshold for convergence detection

#### Predefined Strategies

##### `aggressive_evolution`

- **Target Systems:** All systems (LCEL, Stage0, Cpp2)
- **Mutation Types:** agent_prompt_evolution, consensus_refinement, code_generation_improvement
- **Success Criteria:** pass_rate: 0.8, confidence: 0.7
- **Max Iterations:** 10
- **Convergence:** 0.95

##### `focused_lcel`

- **Target Systems:** LCEL Agents only
- **Mutation Types:** prompt_optimization, consensus_tuning, expert_routing_improvement
- **Success Criteria:** agent_accuracy: 0.85, consensus_agreement: 0.75
- **Max Iterations:** 5
- **Convergence:** 0.90

##### `transpiler_focus`

- **Target Systems:** Stage0 Compiler, Cpp2 Transpiler
- **Mutation Types:** parser_improvement, emission_optimization, safety_enhancement
- **Success Criteria:** transpile_success: 0.9, safety_score: 0.8
- **Max Iterations:** 7
- **Convergence:** 0.92

### EvolutionTarget Enum

Defines the system components that can be evolved.

```python
class EvolutionTarget(str, Enum):
    LCEL_AGENTS = "lcel_agents"
    STAGE0_COMPILER = "stage0_compiler"
    CPP2_TRANSPILER = "cpp2_transpiler"
    ALL_SYSTEMS = "all_systems"
```

### EvolutionIteration

Data class representing a single evolution iteration.

#### Properties

- `iteration_id` (int): Unique iteration identifier
- `target` (EvolutionTarget): Primary system targeted
- `failure_context` (Dict[str, Any]): Original failure context
- `mutations_applied` (List[Dict[str, str]]): Successful mutations applied
- `success_metrics` (Dict[str, float]): Performance metrics after iteration
- `learning_extracted` (List[str]): Insights learned from iteration
- `next_iteration_strategy` (str): Recommended strategy for next iteration

## Mutation Generation System

### Mutation Types by System Component

#### LCEL Agents Mutations

- **prompt_evolution**: Enhance agent prompts based on failure patterns
- **consensus_refinement**: Improve consensus building for agent disagreements
- **expert_routing_improvement**: Enhance domain expert routing accuracy

#### Stage0 Compiler Mutations

- **parser_improvement**: Enhance Stage0 compatibility with Cpp2 features
- **emission_optimization**: Optimize generated code quality and performance

#### Cpp2 Transpiler Mutations

- **safety_enhancement**: Strengthen safety analysis and error detection
- **parser_improvement**: Improve Cpp2 syntax parsing capabilities
- **syntax_support**: Add support for advanced Cpp2 language features

### Mutation Structure

Each mutation is represented as a dictionary:

```python
{
    "type": "mutation_category",           # e.g., "prompt_evolution"
    "target": "system_component",          # e.g., "parser_agent"
    "operation": "specific_operation",     # e.g., "enhance_error_detection"
    "context": "failure_analysis_context", # e.g., "Improve detection of X patterns"
    "mutation": "implementation_description" # e.g., "Add specific handling for X"
}
```

## Integration Points

### LCEL Meta-Story Integration

The Evolution Iterator integrates with LCEL orchestration through:

1. **Failure Context Feed**: Receives detailed failure analysis from LCEL consensus building
2. **Mutation Generation**: Uses LCEL agents to generate intelligent mutations
3. **Success Validation**: Leverages LCEL for mutation effectiveness assessment
4. **Learning Extraction**: Applies LCEL analysis to extract evolution insights

### Three-Way Co-Evolution Feedback Loops

```text
LCEL Agents ↔ Stage0 C++ ↔ Cpp2 Transpiler
     ↑              ↑              ↑
     └────── Evolution Iterator ───┘
```

The iterator orchestrates feedback loops where improvements in one system inform and enhance the others.

## Success Metrics and Convergence

### Success Criteria by Strategy

Each strategy defines specific success metrics:

- **Pass Rate**: Percentage of tests passing after mutations
- **Confidence**: System confidence in mutation effectiveness
- **Agent Accuracy**: LCEL agent performance metrics
- **Consensus Agreement**: Inter-agent agreement levels
- **Transpile Success**: Successful transpilation rate
- **Safety Score**: Code safety and correctness metrics

### Convergence Detection

Evolution converges when:

- Success metrics exceed strategy convergence threshold
- No further beneficial mutations can be identified
- System stability is achieved across all components

## Usage Examples

### Basic Evolution Run

```python
from evolution_iterator_trap import EvolutionIteratorTrap

async def run_basic_evolution():
    trap = EvolutionIteratorTrap()

    # Run evolution on failed transpiler
    result = await trap.run_evolutionary_trap(
        executable_path="./build/stage0_transpiler",
        output_file="evolution_output.txt",
        max_evolution_cycles=3
    )

    print(f"Evolution completed: {result['cycles_run']} cycles")
    print(f"Total mutations: {result['total_mutations_applied']}")
```

### Custom Strategy Evolution

```python
from evolution_iterator_trap import EvolutionIteratorTrap, EvolutionStrategy, EvolutionTarget

trap = EvolutionIteratorTrap()

# Define custom strategy
custom_strategy = EvolutionStrategy(
    name="custom_focus",
    target_systems=[EvolutionTarget.CPP2_TRANSPILER],
    mutation_types=["safety_enhancement", "parser_improvement"],
    success_criteria={"safety_score": 0.9, "parse_accuracy": 0.85},
    max_iterations=5,
    convergence_threshold=0.95
)

# Run iteration with custom strategy
iteration = await trap.run_evolution_iteration(failure_context, custom_strategy)
```

## Error Handling and Resilience

The API includes comprehensive error handling:

- **Mutation Failure Recovery**: Failed mutations don't halt evolution
- **System Component Isolation**: Failures in one component don't affect others
- **Graceful Degradation**: Falls back to basic strategies if advanced features unavailable
- **State Persistence**: Evolution state is maintained across interruptions

## Performance Characteristics

- **Concurrent Processing**: Multiple mutations tested simultaneously
- **Resource Management**: Controlled resource usage with quotas
- **Scalable Architecture**: Handles varying system complexity levels
- **Efficient Learning**: Incremental improvement with minimal overhead

## Token Invariants and Examples

### Token System Overview

The Token Iterator API provides deterministic token stream access with specific invariants that ensure consistent behavior across Stage0 and Stage1 implementations. This section enumerates the core invariants and provides concrete examples from the regression test suite.

### Core Token Invariants

#### 1. Token Identity Invariant

**Definition:** Each token has a unique combination of `TokenType` and `value` that uniquely identifies its semantic meaning.

**Formal Specification:**

```text
∀ token ∈ TokenStream: token.type ∈ TokenType ∧ token.value ∈ String
∧ (token₁.type = token₂.type ∧ token₁.value = token₂.value) ⇒ token₁ ≡ token₂
```

**Implementation:** TokenType enum defines semantic categories, while value contains the literal text.

#### 2. Position Tracking Invariant

**Definition:** Every token maintains accurate line and column position information relative to the source file.

**Formal Specification:**

```text
**Formal Specification:**

```text
∀ token ∈ TokenStream: token.position ∈ TokenPosition
∧ token.position.line ∈ ℕ₁ ∧ token.position.column ∈ ℕ₁
∧ token.position accurately reflects source location
```

**Implementation:** TokenPosition struct with line/column coordinates updated during tokenization.

#### 3. Trivia Preservation Invariant

**Definition:** Leading and trailing trivia (comments and whitespace) are preserved separately from semantic token content.

**Formal Specification:**

```text
**Formal Specification:**

```text
∀ token ∈ TokenStream: token.leading_trivia ∈ String ∧ token.trailing_trivia ∈ String
∧ token.leading_trivia contains only whitespace and comments before token
∧ token.trailing_trivia contains only whitespace and comments after token
```

**Implementation:** IterToken struct maintains separate trivia fields for precise source reconstruction.

#### 4. Deterministic Ordering Invariant

**Definition:** Identical input sources produce identical token sequences in identical order.

**Formal Specification:**

```text
∀ source₁, source₂ ∈ SourceCode:
(source₁ = source₂) ⇒ tokenize(source₁) = tokenize(source₂)
∧ ∀ i ∈ [0, len(tokens)): tokens[i] is consistent across identical inputs
```

**Implementation:** Lexer processes input sequentially without non-deterministic behavior.

#### 5. Iterator State Invariant

**Definition:** Iterator operations maintain consistent state and provide predictable access patterns.

**Formal Specification:**

```text
**Formal Specification:**

```text
∀ iterator ∈ TokenIterator:
iterator.peek() ⇒ returns current token without advancing position
iterator.next() ⇒ returns current token and advances position
iterator.mark() ⇒ saves current position for later reset
iterator.reset_to(mark) ⇒ restores position to saved mark
```

**Implementation:** TokenIterator class implements standard iterator pattern with backtracking support.

### Concrete Examples from Regression Tests

#### Example 1: Simple Function Declaration (`pure2-hello.cpp2`)

**Input Source:**

```cpp2
main: () -> int = {
    std::cout << "Hello " << name() << "\n";
}
```

**Expected Token Stream:**

```text
1. TOK_MAIN           "main"           pos:(1,1)   leading:""     trailing:""
2. TOK_COLON          ":"              pos:(1,5)   leading:""     trailing:" "
3. TOK_LPAREN         "("              pos:(1,7)   leading:""     trailing:""
4. TOK_RPAREN         ")"              pos:(1,8)   leading:""     trailing:" "
5. TOK_IDENTIFIER     "->"             pos:(1,10)  leading:""     trailing:" "
6. TOK_IDENTIFIER     "int"            pos:(1,13)  leading:""     trailing:" "
7. TOK_IDENTIFIER     "="              pos:(1,17)  leading:""     trailing:" "
8. TOK_LBRACE         "{"              pos:(1,19)  leading:""     trailing:"\n    "
9. TOK_IDENTIFIER     "std"            pos:(2,5)   leading:""     trailing:"::"
10. TOK_IDENTIFIER    "cout"           pos:(2,9)   leading:""     trailing:" "
11. TOK_IDENTIFIER    "<<"             pos:(2,14)  leading:""     trailing:" "
12. TOK_STRING_LITERAL "\"Hello \""     pos:(2,17)  leading:""     trailing:" "
13. TOK_IDENTIFIER    "<<"             pos:(2,26)  leading:""     trailing:" "
14. TOK_IDENTIFIER    "name"           pos:(2,29)  leading:""     trailing:""
15. TOK_LPAREN        "("              pos:(2,33)  leading:""     trailing:""
16. TOK_RPAREN        ")"              pos:(2,34)  leading:""     trailing:""
17. TOK_IDENTIFIER    "<<"             pos:(2,35)  leading:""     trailing:" "
18. TOK_STRING_LITERAL "\"\\n\""        pos:(2,38)  leading:""     trailing:""
19. TOK_SEMICOLON     ";"              pos:(2,42)  leading:""     trailing:""
20. TOK_RBRACE        "}"              pos:(2,43)  leading:""     trailing:""
21. TOK_EOF           ""               pos:(3,1)   leading:""     trailing:""
```

**Invariants Demonstrated:**

- **Identity:** Each token has unique type/value combination (TOK_MAIN vs TOK_IDENTIFIER)
- **Position:** Accurate line/column tracking (main at 1,1; cout at 2,9)
- **Trivia:** Leading/trailing whitespace preserved (spaces around operators)
- **Ordering:** Sequential processing produces consistent token sequence

#### Example 2: Enum Declaration (`pure2-enum.cpp2`)

**Input Source:**

```cpp2
skat_game: @enum type = {
    diamonds := 9;
    hearts;
}
```

**Expected Token Stream:**

```text
1. TOK_IDENTIFIER     "skat_game"      pos:(1,1)   leading:""     trailing:""
2. TOK_COLON          ":"              pos:(1,10)  leading:""     trailing:" "
3. TOK_AT_ENUM        "@enum"          pos:(1,12)  leading:""     trailing:" "
4. TOK_TYPE           "type"           pos:(1,18)  leading:""     trailing:" "
5. TOK_IDENTIFIER     "="              pos:(1,23)  leading:""     trailing:" "
6. TOK_LBRACE         "{"              pos:(1,25)  leading:""     trailing:"\n    "
7. TOK_IDENTIFIER     "diamonds"       pos:(2,5)   leading:""     trailing:" "
8. TOK_IDENTIFIER     ":="             pos:(2,14)  leading:""     trailing:" "
9. TOK_IDENTIFIER     "9"              pos:(2,17)  leading:""     trailing:""
10. TOK_SEMICOLON     ";"              pos:(2,18)  leading:""     trailing:""
11. TOK_IDENTIFIER    "hearts"         pos:(3,5)   leading:""     trailing:""
12. TOK_SEMICOLON     ";"              pos:(3,11)  leading:""     trailing:""
13. TOK_RBRACE        "}"              pos:(4,1)   leading:""     trailing:""
14. TOK_EOF           ""               pos:(5,1)   leading:""     trailing:""
```

**Invariants Demonstrated:**

- **Identity:** Special tokens like TOK_AT_ENUM distinguished from TOK_IDENTIFIER
- **Position:** Multi-line structure correctly tracked (line 2 for diamonds, line 3 for hearts)
- **Trivia:** Newline and indentation preserved in trailing trivia
- **Ordering:** Enum members processed in declaration order

#### Example 3: Iterator Usage Pattern

**Iterator Code Example:**

```cpp
TokenIterator iterator = tokenize_source("main: () -> int = { return 0; }");

// Peek without advancing
IterToken current = iterator.peek();
assert(current.type == TOK_MAIN);
assert(current.value == "main");

// Advance to next token
IterToken next = iterator.next();
assert(next.type == TOK_MAIN);  // Same as peek result
assert(next.value == "main");

// Mark position
auto mark = iterator.mark();

// Advance further
iterator.next();  // consume ':'
iterator.next();  // consume '('

// Reset to mark
iterator.reset_to(mark);
IterToken reset_current = iterator.peek();
assert(reset_current.type == TOK_MAIN);  // Back to original position
```

**Invariants Demonstrated:**

- **Iterator State:** peek() doesn't advance, next() does advance
- **Mark/Reset:** Position can be saved and restored
- **Deterministic Access:** Multiple calls to peek() return same token until next()

### Testing Token Invariants

#### Regression Test Integration

Token invariants are validated through the regression test suite:

1. **Input Tokenization:** Each `.cpp2` file is tokenized using Stage0 reference implementation
2. **Stream Verification:** Token sequence matches expected pattern for each test
3. **Position Accuracy:** Line/column positions verified against source locations
4. **Trivia Integrity:** Leading/trailing trivia preserved for source reconstruction

#### Invariant Violation Detection

The test harness detects invariant violations:

- **Identity Violations:** Duplicate type/value combinations where unique expected
- **Position Violations:** Incorrect line/column coordinates
- **Trivia Violations:** Missing or incorrect whitespace/comment preservation
- **Ordering Violations:** Non-deterministic token sequences for identical input

### Implementation Notes

#### TokenType Enum Completeness

The current TokenType enum covers essential Cpp2 constructs:

```cpp
enum class TokenType {
    TOK_EOF,           // End of file marker
    TOK_MAIN,          // 'main' keyword
    TOK_IDENTIFIER,    // General identifiers and operators
    TOK_STRING_LITERAL,// String literals
    TOK_AT_STRUCT,     // '@struct' annotation
    TOK_AT_VALUE,      // '@value' annotation
    TOK_AT_ENUM,       // '@enum' annotation
    TOK_AT_REGEX,      // '@regex' annotation
    TOK_NAMESPACE,     // 'namespace' keyword
    TOK_TEMPLATE,      // 'template' keyword
    TOK_TYPE,          // 'type' keyword
    TOK_VAR,           // Variable declarations
    TOK_LET,           // 'let' keyword
    TOK_IF,            // 'if' keyword
    TOK_ELSE,          // 'else' keyword
    TOK_FOR,           // 'for' keyword
    TOK_LBRACE,        // '{'
    TOK_RBRACE,        // '}'
    TOK_SEMICOLON,     // ';'
    TOK_COLON,         // ':'
    TOK_LPAREN,        // '('
    TOK_RPAREN,        // ')'
};
```

#### IterToken Structure

```cpp
struct IterToken {
    TokenType type;                    // Token classification
    std::string value;                 // Literal token text
    TokenPosition position;            // Line/column location
    std::string leading_trivia;        // Pre-token whitespace/comments
    std::string trailing_trivia;       // Post-token whitespace/comments
};
```

#### TokenIterator Interface

```cpp
class TokenIterator {
public:
    IterToken peek() const;                    // Look ahead without advancing
    IterToken next();                          // Get current and advance
    size_t mark() const;                       // Save current position
    void reset_to(size_t mark);                // Restore to saved position
    bool has_next() const;                     // Check if more tokens available
};
```

This completes the enumeration of token invariants and concrete examples demonstrating the deterministic behavior required for Stage1 token streams matching Stage0 test expectations.
