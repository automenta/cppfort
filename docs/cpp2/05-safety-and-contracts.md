# `cpp2` Specification: Safety and Contracts

## 1. Philosophy: Safety by Default

A fundamental design goal of `cpp2` is to make writing safe, correct code the path of least resistance. This is achieved by shifting defaults from C++'s "trust the programmer" model to a "safe by default" model. `cpp2` is designed to eliminate entire classes of common bugs at the language level, rather than relying solely on developer discipline or external tooling.

This document outlines the key features that contribute to this philosophy.

## 2. Guaranteed Initialization

In `cpp2`, it is impossible to have an uninitialized object. Every object declaration **must** include an initialization.

This is enforced by the unified declaration syntax (`name: type = value`) and the semantics of `out` parameters. An `out` parameter can be passed an uninitialized object, but the function contract requires that the function *must* initialize it before it is used. This allows for safe and efficient initialization of objects, even when their value is computed by a function.

```cpp
// OK: x is declared and initialized in one step.
x: i32 = 42;

// OK: y is declared, then safely initialized via an out parameter.
y: i32;
initialize_me(out y); // `initialize_me` is guaranteed to write to y.

// ERROR: z is declared but never initialized.
z: i32; // This would be a compile-time error.
```

## 3. No Silent Discard

Function outputs—both return values and modifications to `inout`/`out` parameters—are considered important and cannot be implicitly ignored. This prevents a common source of bugs where a developer forgets to check an error code or use the result of a function.

To explicitly discard a function output, you must assign it to the "don't care" wildcard, `_`.

```cpp
// A function that returns a value.
get_status: () -> i32 = { return 0; };

// OK: The return value is used.
status := get_status();

// OK: The return value is explicitly discarded.
_ = get_status();

// ERROR: The return value is silently ignored.
get_status();
```

This principle makes data flow explicit and ensures that all function results are accounted for.

## 4. Definite Last Use Optimization (Automatic `move`)

To improve performance and encourage correct resource management, `cpp2` automatically treats the **definite last use** of a local variable as a move candidate (an rvalue). This means that if the compiler can prove a variable will not be used again, it will be automatically moved from instead of copied, without requiring an explicit `std::move`.

```cpp
process_data: (data: string) = { /* ... */ }

main: () = {
    my_data := "some large string";

    // ... other uses of my_data ...

    // This is the last time my_data is used in this scope.
    // It will be automatically moved into process_data, not copied.
    process_data(my_data);
}
```

This feature combines the performance benefits of move semantics with the simplicity of writing code that looks like a copy.

To prevent this behavior for "guard" objects (like `std::lock_guard`) whose destructors are their most important feature, a simple naming convention is used: any local variable whose name begins with `guard` is exempt from this optimization.

## 5. Safe Casts and Type Queries

`cpp2` favors safe, explicit type operations.

*   **`is`**: Provides a safe way to query the type or value of an object.
*   **`as`**: Provides a safe way to cast or convert an object.

These operators work with standard library types like `std::variant` and `std::optional` out of the box.

Unsafe casts that could result in data loss or undefined behavior are not allowed by default. To perform such an operation, the programmer must explicitly acknowledge the risk by using `unchecked_cast<T>(...)` or `unchecked_narrow<T>(...)`. This makes potentially dangerous operations easy to find and audit in a codebase.

## 6. Contracts (Future Work)

`cpp2` includes support for contracts, allowing pre-conditions and post-conditions to be attached to functions. This is a powerful feature for enforcing invariants and making code more robust and self-documenting.

A post-condition, for example, can capture the state of a variable at the beginning of a function and assert a new state at the end.

```cpp
// This function contract asserts that its size has increased by 1.
push_back: (inout coll: vector, value)
    post(coll.ssize() == coll.ssize()$ + 1)
= {
    // ... function body ...
}
```

Contracts make the expected behavior of functions explicit and verifiable, further contributing to the overall safety and reliability of `cpp2` code.