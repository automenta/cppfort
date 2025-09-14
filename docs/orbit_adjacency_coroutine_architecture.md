# Orbit Adjacencies to Key-Based Injection Coroutines: Architecture Overview

## Core Concept: Orbit-Driven Coroutine Fanout

The cppfort architecture implements a sophisticated pattern where **orbit adjacencies** (parser state proximity relationships) drive **key-based injection** into **coroutine contexts** with controlled **fanout** mechanisms.

## 1. Orbit Adjacency System

### Parser Orbits (orbit_parser.cpp2)
- **Type Evidence Collection**: Bayesian confidence tracking for type inference
- **Orbit Candidates**: Quality-scored patterns with projection targets
- **Variance Normalization**: Statistical bias correction for unbiased projections
- **Adjacency Graph**: MLIR tensor representation of node relationships

Key structures:
```cpp2
orbit_candidate {
    pattern: std::string
    quality_score: double
    evidence: type_evidence
    projection_targets: std::vector<std::string>
}
```

### Adjacency Detection
- Parse tokens carry `branch_id` and `fanout_weight` for alternative paths
- Spatial indexing via `OrbitGrid` with bucket-based confix token organization
- Heuristic tiles (8x8 bitmaps) for local pattern matching

## 2. Key-Based Injection Mechanism

### Bridge System (bridge_orbit.cpp2)
The bridge implements **deferred coroutine metadata** carried in `RowVec` structures:

```cpp2
CoroutineMeta {
    coroutine_id: std::string      // Unique key
    stage_from/stage_to: Stage     // Transition endpoints
    suspension_point: int          // Resume location
    resume_continuation: function  // Injection point
    metadata: CellMeta            // Key-value store
}
```

### Injection Patterns

1. **CCEK Pattern** (Context-Capability-Effect-Key):
   - Zero-cost context injection via template specialization
   - `inject()` method binds context+capability to functions

2. **Factory Injection**:
   - Element state factories inject via orbit detection
   - Dynamic mask application for runtime specialization

3. **Scalar Defaults**:
   - `BridgeScalar` provides fallback strategies
   - Automatic injection when values missing

## 3. Coroutine Context Management

### Coroutine Reactor (coroutine_reactor.cpp2)
- **AsyncTask/AsyncPromise**: C++20 coroutine infrastructure
- **Channel Registration**: I/O channels with waiting coroutine queues
- **Worker Thread Pool**: Task scheduling with priority management

### Suspension & Resume
```cpp2
// Suspend until I/O ready
co_await std::suspend_always{}
// Resume with injected data
int bytes = channel->read(buffer, length)
co_return
```

## 4. Fanout Architecture

### Fanout Mechanisms

1. **Parse Event Fanout**:
   - `fanout_orbit()` propagates orbit matches to context
   - Updates predictions, executes hooks, adds elements

2. **Branch-Based Fanout**:
   - Alternative parse paths with weighted confidence
   - `branch_id` identifies divergent interpretations

3. **Coroutine Fanout**:
   - Multiple coroutines registered per channel
   - `resumeWaitingCoroutines()` activates all waiting tasks

### Fanout Control
- **Priority Queues**: Higher priority coroutines resume first
- **Timeout Management**: 5-second default with configurable limits
- **Error Handlers**: Per-coroutine error isolation

## 5. Integration Flow

### Complete Lifecycle

1. **Parse Phase**:
   - Tokens generate orbit candidates with adjacency relationships
   - Heuristic tiles match patterns, building confidence scores

2. **Detection Phase**:
   - Orbit matches trigger `fanout_orbit()`
   - Adjacency graph updated with new relationships

3. **Injection Phase**:
   - Key-based lookup in `active_coroutines` map
   - Context+capability injected via CCEK pattern
   - Scalar defaults applied from `BridgeScalar`

4. **Execution Phase**:
   - Coroutines suspended at I/O boundaries
   - Worker threads process task queue
   - Results propagate through resume continuations

5. **Fanout Phase**:
   - Multiple targets receive orbit match notifications
   - Weighted branches explore alternative interpretations
   - Coroutine groups resume in priority order

## 6. Key Innovations

### Deferred Metadata
- RowVec carries coroutine state between stages
- Lazy evaluation with `defer()` operation storage
- Resume continuations capture injection context

### Statistical Confidence
- Bayesian evidence accumulation
- Variance normalization prevents bias
- Quality-weighted projections

### Zero-Cost Abstractions
- Template-based CCEK avoids runtime overhead
- Compile-time injection binding
- Move semantics throughout

## 7. Usage Example

```cpp2
// Create orbit-driven bridge
bridge: StageBridge = {
    .from_stage = Stage::STAGE1,
    .to_stage = Stage::STAGE2
}

// Transition with coroutine suspension
future_result: std::future<std::any> = bridge.transition(parse_data)

// Orbit detection triggers fanout
orbit_match: OrbitMatch = detect_orbit(tokens)
fanout_orbit(orbit_match)  // Injects into waiting coroutines

// Resume with injected context
result: std::any = future_result.get()
```

## Summary

The architecture elegantly combines:
- **Orbit adjacencies** as pattern detection mechanism
- **Key-based injection** for targeted context delivery
- **Coroutines** for suspension/resume with state preservation
- **Fanout** for parallel exploration and notification

This enables sophisticated parse-driven execution with statistical confidence tracking, deferred evaluation, and zero-cost context management.