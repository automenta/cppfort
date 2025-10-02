# `cpp2` Specification: Types and Objects

## 1. Defining Types

A user-defined type in `cpp2` is declared using the unified `name: type = { ... }` syntax. The body of the type, enclosed in `{}`, contains declarations for its members (data and functions).

*   **Data members** are **private** by default.
*   **Functions and nested types** are **public** by default.

Access modifiers (`public`, `protected`, `private`) can be explicitly added to the beginning of any member declaration to override the default.

```cpp
my_type: type = {
    // Data member, private by default
    x: i32;

    // Function, public by default
    get_x: (this) -> i32 = x;

    // Protected function
    protected set_x: (inout this, val: i32) = { x = val; }
}
```

## 2. The `this` Parameter and Member Functions

In `cpp2`, `this` is a regular parameter name representing the current object. It is **not a pointer**. The kind of `this` parameter determines the kind of member function being declared.

*   **`in this`** (or just `this`): Creates a `const` member function that can read from the object.
*   **`inout this`**: Creates a non-`const` member function that can read from and write to the object.
*   **`out this`**: Used for constructors and assignment operators.
*   **`move this`**: Creates a `&&`-qualified member function (for rvalues) or the destructor.
*   **`virtual this`**: Declares a new virtual function.
*   **`override this`**: Declares an override of a base class virtual function.
*   **`final this`**: Declares a final override.

## 3. Inheritance

Inheritance is expressed by declaring a base type as a member named `this`. This unifies base classes and data members within the same declaration syntax.

```cpp
Shape: type = {
    draw: (virtual this);
};

Circle: type = {
    // 'Circle' inherits from 'Shape'
    this: Shape;
    radius: float;

    // Override the virtual function from the base
    draw: (override this) = { /* ... */ }
};
```

This design allows data members to be declared before base classes, ensuring their destructors run after the base class destructor, which can solve certain complex dependency issues.

## 4. `operator=`: The Unified Object Lifecycle

`cpp2` radically simplifies C++'s complex rules for construction, assignment, copying, moving, and destruction by unifying them under a single operator: `operator=`.

The behavior of `operator=` is determined by the kinds of its `this` and `that` parameters.

*   **`this`**: The object being operated on (constructed, assigned to, or destroyed).
*   **`that`**: The source object being copied or moved from. Its type is implicitly the same as the current type.

### Key `operator=` Forms

| Function Signature              | C++ Equivalent(s)                                   | Description                                                                                                                              |
| :------------------------------ | :-------------------------------------------------- | :--------------------------------------------------------------------------------------------------------------------------------------- |
| `operator=: (out this, ...)`    | Constructor / Assignment Operator                 | A general-purpose function that can both construct an uninitialized object and assign to an existing one.                                  |
| `operator=: (inout this, ...)`  | Assignment Operator                               | A more specific function that can only assign to an already-initialized object.                                                        |
| `operator=: (out this, that)`   | Copy/Move Constructor + Copy/Move Assignment        | The most general form. If this is the only version provided, it can be used for all four special member functions.                      |
| `operator=: (out this, move that)` | Move Constructor                                    | A specific move constructor.                                                                                                             |
| `operator=: (move this)`        | Destructor                                          | "Moves `this` to nowhere," signaling destruction. It can take no other parameters.                                                       |

### Generalization Rules

`cpp2` uses a powerful generalization system to reduce boilerplate. If you don't provide a specific version of `operator=`, the compiler will use a more general one if it exists.

![A diagram showing how more specific lifecycle operations are generated from more general ones. An arrow from A to B means "A is usable as (generates) B". There are arrows from `out this` (construction) to `inout this` (assignment), and from `in that` (copy) to `move that` (move).](https://raw.githubusercontent.com/jules-labs/smol-dev-js/main/assets/generalized-copy-move-construction-assignment.png)

*   **(A)ssignment from Construction:** An `out this` constructor can be used to generate an `inout this` assignment operator.
*   **(M)ove from Copy:** An `in that` copy operation can be used to generate a `move that` move operation.
*   **Transitivity:** The rules are transitive. A single `operator=: (out this, that)` (copy constructor) can generate the move constructor, copy assignment, and move assignment operators.

This means you often only need to write one or two versions of `operator=` to get full, correct object lifecycle behavior.

### Memberwise by Default

All copy, move, and conversion `operator=` functions are **memberwise by default**. If you write an `operator=` body and do not explicitly initialize a member, the compiler will insert the default memberwise operation for you.

```cpp
my_type: type = {
    name: string;
    id: i32 = -1;

    // A converting constructor
    operator=: (out this, n: string) = {
        name = n;
        // 'id' is not mentioned, so it is default-initialized to -1.
    }

    // A copy/move operator
    operator=: (out this, that) = {
        // No members are mentioned, so the compiler generates:
        // name = that.name;
        // id = that.id;
    }
}
```

## 5. `operator<=>`: Unified Comparisons

`cpp2` simplifies comparisons by defaulting to memberwise `operator<=>` (the "spaceship operator"). This single operator can generate all relational comparisons (`<`, `<=`, `>`, `>=`) and, if omitted, will also generate `operator==`.

Comparisons can also be safely chained with their mathematical meaning:

```cpp
if lo <= requested < hi {
    // This is a safe and efficient range check.
    // It is NOT equivalent to (lo <= requested) < hi.
}
```