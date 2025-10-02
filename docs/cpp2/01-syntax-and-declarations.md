# `cpp2` Specification: Syntax and Declarations

## 1. Unified Declaration Syntax

All declarations in `cpp2` follow a single, consistent syntax:

**`name: kind = value`**

This is pronounced: "_name_ **is a** _kind_ **defined as** _value_."

*   **`name`**: A valid identifier for the entity being declared.
*   **`:`**: The "is a" operator, which introduces the kind.
*   **`kind`**: The nature of the entity (e.g., a type like `i32`, a `type` definition, a `namespace`, or a function signature). This can be omitted if it can be deduced from the `value` (e.g., `x := 42`).
*   **`=`**: The "defined as" operator, which introduces the definition.
*   **`value`**: The definition or initial value of the entity.

This unified syntax applies to variables, constants, types, namespaces, and functions, creating a highly consistent and predictable language structure.

### Aliases and Constants

To declare an entity that is a synonym for a value or is a compile-time constant, use `==` instead of `=`.

**`name: kind == value`**

This is pronounced: "_name_ **is a** _kind_ **defined as a synonym for** _value_."

This syntax is used for creating type aliases, namespace aliases, and `constexpr` objects and functions, emphasizing that the name is a compile-time replacement for the value.

### Examples

```cpp
// A variable 'x' is an 'i32' defined as the value 42.
x: i32 = 42;

// A variable 'y' is a deduced type defined as the value "hello".
y := "hello"; // Shorthand for y: _ = "hello"

// 'MyInt' is a type defined as a synonym for 'i32'.
MyInt: type == i32;

// 'PI' is a 'float' defined as a synonym for the value 3.14159.
PI: float == 3.14159;

// 'my_func' is a function...
my_func: (x: i32) -> i32 = x * x;
```

## 2. Comments

`cpp2` supports standard C++ style comments:

*   **`//`**: A single-line comment. Everything from `//` to the end of the line is ignored.
*   **`/* ... */`**: A multi-line or "stream" comment. Everything between `/*` and the closing `*/` is ignored. These do not nest.

## 3. Fundamental Types

`cpp2` supports all of C++'s fundamental types and provides a set of clean, consistent aliases in the `cpp2` namespace for fixed-width integers.

| `cpp2` Alias | C++ Equivalent   |
| :----------- | :--------------- |
| `i8`         | `std::int8_t`    |
| `i16`        | `std::int16_t`   |
| `i32`        | `std::int32_t`   |
| `i64`        | `std::int64_t`   |
| `u8`         | `std::uint8_t`   |
| `u16`        | `std::uint16_t`  |
| `u32`        | `std::uint32_t`  |
| `u64`        | `std::uint64_t`  |

## 4. Postfix Operators

A key design principle in `cpp2` is a fluid, left-to-right syntax. To achieve this, several unary operators that are prefix in C++ are **postfix** in `cpp2`.

| Operator   | Cpp2 Example | C++ Equivalent        | Meaning                         |
| :--------- | :----------- | :-------------------- | :------------------------------ |
| `*`        | `ptr*`       | `*ptr`                | Dereference a pointer.          |
| `&`        | `obj&`       | `&obj`                | Take the address of an object.  |
| `~`        | `val~`       | `~val`                | Bitwise NOT.                    |
| `++`       | `iter++`     | `++iter`              | In-place increment.             |
| `--`       | `iter--`     | `--iter`              | In-place decrement.             |

This convention makes declaration syntax consistent with usage syntax and improves readability by ensuring operations are read in the order they are applied. For example, `tokens*[pos + num]&` reads naturally as: "take `tokens`, dereference it, access the element at `pos + num`, and then take the address."