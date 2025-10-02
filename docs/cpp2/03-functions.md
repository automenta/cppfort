# `cpp2` Specification: Functions

## 1. Function Syntax

Functions in `cpp2` are declared using the unified `name: (parameters) -> returns = { body }` syntax. The language is designed with powerful defaults, allowing for a very concise and expressive function syntax.

```cpp
// A verbose function declaration
add_verbose: <T: type, U: type> (in a: T, in b: U) -> _ = { return a + b; }

// An identical function using defaults
add_concise: (a, b) = a + b;
```

The syntax is general enough that it also applies to unnamed function expressions (lambdas) and even simple blocks of code, unifying these concepts.

## 2. Parameter Kinds

`cpp2` uses explicit parameter kinds to make the flow of data into and out of a function unambiguous. This eliminates common C++ bugs related to pointer vs. reference vs. value and `const`-correctness.

| Kind      | Pronounced As...                    | C++ Equivalent     | Purpose                                                                |
| :-------- | :---------------------------------- | :----------------- | :--------------------------------------------------------------------- |
| `in`      | "I can read from this"              | `T const&` or `T`  | **(Default)** Read-only access. Passed by reference or value automatically. |
| `inout`   | "I can read from and write to this" | `T&`               | Modifiable access to an existing object.                               |
| `out`     | "I will write to this"              | `cpp2::impl::out<T>` | Write-only access. Can be used to construct uninitialized objects.     |
| `copy`    | "I get a copy of this"              | `T`                | Guarantees a mutable, local copy of the argument.                      |
| `move`    | "I will move from this"             | `T&&`              | Takes ownership of the argument's resources.                           |
| `forward` | "I will forward this"               | `auto&&`           | Perfectly forwards the argument, preserving its value category.        |

By default, all parameters are `in`, providing read-only, safe access.

```cpp
// 'y' can be modified inside the function.
append_to_string: (inout y: string, x: i32) = {
    y = y + to_string(x);
}
```

## 3. Return Values

Functions can return a single, anonymous value or a list of named return values.

### Single Return Value

A single return is specified with `-> type`. The return type can be deduced by using `-> _`. For single-expression function bodies, the return type is deduced by default.

```cpp
// Explicitly returns an i32
add_one: (a: i32) -> i32 = a + 1;

// Deduced return type (forwarding)
add_generic: (a, b) = a + b;
```

### Named Return Values

A function can declare named return parameters, which are initialized in the function body. This provides a clear and structured way to return multiple values, similar to returning a struct but with less boilerplate. An implicit `return;` is added at the end of the function.

```cpp
// Returns a struct-like object with .quotient and .remainder members
divide: (dividend: int, divisor: int) -> (quotient: int, remainder: int) = {
    if divisor == 0 {
        quotient = 0;
        remainder = 0;
    } else {
        quotient = dividend / divisor;
        remainder = dividend % divisor;
    }
}

main: () = {
    div_result := divide(11, 5);
    // div_result.quotient is 2, div_result.remainder is 1
}
```

## 4. Control Flow

Control flow statements in `cpp2` are designed for clarity and safety.

*   **`if`/`else`**: Parentheses around the condition are not required, but braces around the body are.
*   **`while`/`do-while`**: Same rules as `if`/`else`.
*   **`for`**: A powerful range-based `for` is the primary loop construct. It is written as `for range do (e) { ... }`.

A key feature is the `next` clause, which can be added to any loop to specify an action that occurs at the end of each iteration, simplifying common patterns like incrementing a counter.

```cpp
words: vector<string> = ("A", "B", "C");
i := 0;

// Loop over 'words' and print each element with its index
for words
next i++
do (word) {
    std::cout << "Index (i)$: (word)$\n";
}
```

This elegant syntax combines the power of C-style `for` loops with the safety and simplicity of range-based `for` loops.