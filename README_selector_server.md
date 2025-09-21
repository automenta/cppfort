# Enhanced C++ Selector Server with Advanced Continuations

A high-performance, single-threaded C++ selector server that demonstrates advanced continuation patterns including reusable, isomorphic, and repeatable continuations.

## Features

### 🏗️ Core Architecture

- **Single-threaded event loop** using kqueue (macOS) for efficient I/O multiplexing
- **Continuation-passing style** for clean async programming
- **Non-blocking I/O** for all socket operations
- **Thread-safe context management** with mutex protection

### 🔄 Advanced Continuation Patterns

#### 1. Reusable Continuations

```cpp
// Factory pattern for creating reusable continuation instances
auto echo_handler_factory = ReusableContinuation::create_factory(
    [](ContinuationContext& ctx) {
        // Handler logic that can be reused across multiple connections
    }
);
```

#### 2. Isomorphic Continuations

```cpp
// Uniform interface across all event types (READ, WRITE, TIMER)
ContinuationContext ctx = server.get_context(fd, EventType::READ);
// Same context interface regardless of event type
ctx.set_data("key", value);
ctx.get_data("key", default_value);
```

#### 3. Repeatable Continuations

```cpp
// Controlled repetition with atomic counters
auto countdown_handler = RepeatableContinuation::create(
    [](ContinuationContext& ctx) {
        // Handler that repeats a specified number of times
        ctx.set_data("should_repeat", true); // Continue repeating
    },
    5  // Repeat 5 times
);
```

#### 4. Continuation Composition

```cpp
// Chain multiple continuations together
auto composed_handler = ContinuationComposer::compose({
    continuation1,
    continuation2,
    continuation3
});
```

## Architecture Overview

### ContinuationContext Class

Provides uniform state management across all event types:

- Generic data storage with `std::any`
- Thread-safe access with mutex protection
- Event type and file descriptor tracking
- Repeat control flags

### ReusableContinuation Class

Factory pattern for creating reusable continuation instances:

- Thread-safe instance management
- Memory-efficient reuse
- Factory method for easy instantiation

### RepeatableContinuation Class

Wrapper for controlled repetition:

- Atomic counter for thread safety
- Configurable repeat conditions
- Automatic cleanup when done

### ContinuationComposer Class

Enables continuation chaining:

- Sequential execution of multiple handlers
- State sharing between continuations
- Clean composition patterns

## Usage Example

```cpp
#include "selector_server.hpp"

int main() {
    SelectorServer server;
    TCPServer tcp_server(server, 8080);

    // Create reusable echo handler
    auto echo_factory = ReusableContinuation::create_factory(
        [](ContinuationContext& ctx) {
            int fd = ctx.get_fd();
            char buffer[1024];
            ssize_t bytes = read(fd, buffer, sizeof(buffer));

            if (bytes > 0) {
                write(fd, buffer, bytes);
                ctx.set_data("should_repeat", true);
            } else {
                ctx.set_data("should_repeat", false);
            }
        }
    );

    // Set up connection handler
    tcp_server.set_accept_handler(
        [&server, &echo_factory](int client_fd, ContinuationContext& ctx) {
            server.register_read(client_fd, echo_factory());
        }
    );

    server.run();
    return 0;
}
```

## Building and Running

### Prerequisites

- macOS (for kqueue support)
- C++17 compatible compiler (g++ or clang++)
- BSD socket libraries

### Build

```bash
make
```

### Run

```bash
make run
# or
./selector_server_example
```

### Test

```bash
# Test echo functionality
echo "Hello World" | nc localhost 8080

# Test HTTP-like requests
curl http://localhost:8080/echo -d "Hello Server"

# Test countdown feature
curl http://localhost:8080/countdown
```

## API Reference

### SelectorServer Class

#### Core Methods

- `register_read(int fd, Continuation handler)` - Register read event handler
- `register_write(int fd, Continuation handler)` - Register write event handler
- `register_timer(int milliseconds, Continuation handler)` - Register timer event
- `unregister(int fd)` - Remove all handlers for file descriptor
- `run()` - Start event loop
- `stop()` - Stop event loop

#### Context Management

- `ContinuationContext get_context(int fd, EventType type)` - Get context for event
- `size_t get_active_context_count()` - Get number of active contexts

### ContinuationContext Class

#### Data Management

- `void set_data(const std::string& key, T value)` - Store generic data
- `T get_data(const std::string& key, T default_value = T{})` - Retrieve data
- `bool has_data(const std::string& key)` - Check if key exists

#### Event Information

- `int get_fd()` - Get file descriptor
- `EventType get_event_type()` - Get event type
- `Continuation& get_continuation()` - Get associated continuation

### ReusableContinuation Factory

#### Factory Methods

- `static std::function<Continuation()> create_factory(Continuation base_handler)`
- `static Continuation create_instance(Continuation base_handler)`

### RepeatableContinuation Wrapper

#### Creation Methods

- `static Continuation create(Continuation handler, int max_repeats)`
- `static Continuation create(Continuation handler, std::function<bool(ContinuationContext&)> condition)`

### ContinuationComposer Utility

#### Composition Methods

- `static Continuation compose(std::vector<Continuation> handlers)`
- `static Continuation chain(Continuation first, Continuation second)`

## Design Patterns Demonstrated

### 1. Continuation-Passing Style (CPS)

Clean separation of event handling logic from event loop mechanics.

### 2. Factory Pattern

ReusableContinuation provides factory methods for creating handler instances.

### 3. Decorator Pattern

RepeatableContinuation wraps base handlers with repetition logic.

### 4. Observer Pattern

Event loop notifies registered continuations when events occur.

### 5. Strategy Pattern

Different continuation types can be swapped at runtime.

## Performance Characteristics

- **Single-threaded**: No thread synchronization overhead
- **Event-driven**: Efficient I/O multiplexing with kqueue
- **Memory efficient**: Reusable continuations reduce memory allocation
- **Low latency**: Direct event notification without polling
- **Scalable**: Handles thousands of concurrent connections

## Error Handling

- Socket creation and binding errors throw `std::runtime_error`
- Read/write errors are handled gracefully in continuations
- Invalid file descriptors are automatically cleaned up
- Timer errors are logged but don't stop the server

## Thread Safety

- Context access is protected with mutex
- Continuation factories are thread-safe
- Event loop is single-threaded (no concurrency issues)
- Atomic operations used for repeatable counters

## Future Enhancements

- Support for additional event types (signals, user events)
- Connection pooling and management
- SSL/TLS support
- Load balancing across multiple threads
- Metrics and monitoring integration

## License

This implementation is part of the Cppfort project and follows the same licensing terms.
