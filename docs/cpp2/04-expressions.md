# `cpp2` Specification: Expressions

## 1. Unified Function Call Syntax (UFCS)

`cpp2` simplifies function calls with a Unified Function Call Syntax (UFCS). This allows free functions to be called as if they were member functions, which improves readability and is essential for generic programming.

*   **`f(x)`**: A traditional function call. This syntax will only resolve to non-member functions.
*   **`x.f()`**: The UFCS call. The compiler first looks for a member function `f` on the type of `x`. If one is not found, it then looks for a free function `f` that can take `x` as its first argument (i.e., `f(x)`).
*   **`x..f()`**: A members-only call. This syntax will only resolve to a member function of `x` and will not fall back to a free function.

This design enables a fluid, chainable style of programming and allows IDEs to provide better autocompletion, as both member and applicable free functions can be suggested for an object.

```cpp
// UFCS allows calling a free function like a member function.
// std::ssize is a free function.
my_vector.ssize(); // Compiles to std::ssize(my_vector)

// This is particularly useful for generic code.
log: (x) = { std::cout << x; }

f: (v: vector<widget>) = {
    // UFCS call to the free function log()
    v.size().log();
}
```

## 2. Pattern Matching with `inspect`

`cpp2` provides powerful and safe pattern matching through the `inspect` expression. It evaluates an expression and matches it against a series of alternatives.

```cpp
inspect expression -> return_type {
    is pattern1 = result1;
    is pattern2 = result2;
    is _         = fallback_result; // A fallback case is required.
}
```

The `is` keyword performs a safe type or value query. It can be used with:
*   **Types**: `is int`, `is string`
*   **Values**: `is 0`, `is "hello"`
*   **Concepts**: `is std::integral`
*   **Standard Library Types**: `is std::vector`, `is std::optional`

The `as` keyword provides a safe cast within a pattern.

```cpp
test_value: (x: std::any) = {
    message := inspect x -> string {
        is 0           = "It was zero.";
        is string      = "It was the string: " + (x as string);
        is int         = "It was a non-zero integer.";
        is _           = "It was some other type.";
    };
    message.log();
}
```

This provides a safe, extensible, and readable alternative to long `if-else if` chains or C++'s traditional `switch` statement.

## 3. `$` Capture and String Interpolation

The `$` suffix is the "paste the value of" operator. It captures the value of an expression at the point where it is written. This is used for two primary purposes: captures in anonymous functions (lambdas) and string interpolation.

### Function Captures

In a function expression, `$` captures a local variable by value, making it available within the function body when it is called later.

```cpp
main: () = {
    suffix := "-end";
    printer := :(text: string) = {
        std::cout << text << suffix$; // Captures the value of suffix
    };

    printer("start"); // Prints "start-end"
}
```

### String Interpolation

`$` enables safe and simple string interpolation. A string literal containing a `(expression)$` capture is automatically treated as a `std::string`. The expression is evaluated and its value is formatted into the string.

```cpp
name := "World";
x := 42;
message := "Hello, (name)$! The value is (x)$.";
// message is "Hello, World! The value is 42."
```

Formatting specifications (from C++'s `<format>` library) can be included.

```cpp
pi := 3.14159;
formatted_pi := "Pi to two decimal places: (pi:.2f)$";
// formatted_pi is "Pi to two decimal places: 3.14"
```

## 4. Range Operators: `..<` and `..=`

`cpp2` introduces two intuitive range operators that work on any type that supports `++`.

*   **`begin ..< end`**: A half-open range that includes `begin` but does not include `end`.
*   **`first ..= last`**: A closed range that includes both `first` and `last`.

These operators make range-based `for` loops more expressive and are particularly useful for numeric ranges.

```cpp
// A half-open range, prints 0, 1, 2, 3, 4
for 0 ..< 5 do (i) {
    i.log();
}

// A closed range, prints 1, 2, 3
for 1 ..= 3 do (i) {
    i.log();
}
```

These range expressions also return objects that have useful member functions like `.sum()` and `.contains()`.