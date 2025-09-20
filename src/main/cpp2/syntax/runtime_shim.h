#ifndef RUNTIME_SHIM_H
#define RUNTIME_SHIM_H

#include <cassert>
#include <type_traits>
#include <cstdint>
#include <utility>
#include <string>
#include <string_view>
#include <variant>
#include <optional>
#include <memory>
#include <compare>

// Cpp2 type aliases
using i8 = int8_t;
using i16 = int16_t;
using i32 = int32_t;
using i64 = int64_t;
using u8 = uint8_t;
using u16 = uint16_t;
using u32 = uint32_t;
using u64 = uint64_t;
using f32 = float;
using f64 = double;

// Cpp2 keywords as macros (for fallback if AST doesn't convert them)
#define cpp2_struct struct
#define cpp2_union union
#define cpp2_class class
#define cpp2_enum enum

// Template/concept shims
#define cpp2_template template
#define cpp2_requires requires
#define cpp2_concept concept

// UFCS helper for method chaining
template<typename T, typename F, typename... Args>
auto ufcs_invoke(T&& self, F&& func, Args&&... args) -> decltype(auto) {
    using std::forward;
    if constexpr (std::is_member_function_pointer_v<std::decay_t<F>>) {
        return (forward<T>(self).*func)(forward<Args>(args)...);
    } else {
        return func(forward<T>(self), forward<Args>(args)...);
    }
}

// Safety intrinsics: bounds check as assert
#define CPP2_BOUNDS_CHECK(index, size) assert((index) >= 0 && (index) < (size))
#define CPP2_NULL_CHECK(ptr) assert((ptr) != nullptr)

// Null safety for pointers
template<typename T>
T* safe_ptr(T* ptr) {
    CPP2_NULL_CHECK(ptr);
    return ptr;
}

// Contract assertions
#define cpp2_assert(cond) assert(cond)
#define cpp2_pre(cond) assert(cond)
#define cpp2_post(cond) assert(cond)

// Cpp2 move/copy semantics
namespace cpp2 {
    template<typename T>
    T&& move(T&& t) noexcept { return static_cast<T&&>(t); }

    template<typename T>
    T copy(const T& t) { return t; }

    template<typename T>
    T&& forward(T&& t) noexcept { return static_cast<T&&>(t); }
}

// Cpp2 is/as pattern matching helpers
template<typename To, typename From>
bool cpp2_is(From&& from) {
    if constexpr (std::is_pointer_v<std::decay_t<From>>) {
        return dynamic_cast<To*>(from) != nullptr;
    } else {
        return dynamic_cast<To*>(&from) != nullptr;
    }
}

template<typename To, typename From>
To cpp2_as(From&& from) {
    if constexpr (std::is_pointer_v<std::decay_t<From>>) {
        auto result = dynamic_cast<To*>(from);
        CPP2_NULL_CHECK(result);
        return result;
    } else {
        return dynamic_cast<To&>(from);
    }
}

// Cpp2 implicit/explicit conversions
#define cpp2_implicit implicit
#define cpp2_explicit explicit

// Cpp2 access specifiers
#define cpp2_public public
#define cpp2_private private
#define cpp2_protected protected

// Metaclass support macros
#define CPP2_METACLASS_INTERFACE(name) class name
#define CPP2_METACLASS_VALUE(name) class name
#define CPP2_METACLASS_STRUCT(name) struct name
#define CPP2_METACLASS_UNION(name) class name

// Metaclass member generation helpers
#define CPP2_GENERATE_COMPARISON_OPS(type) \
    auto operator<=>(const type&) const = default; \
    bool operator==(const type&) const = default;

#define CPP2_RULE_OF_ZERO(type) \
    type(const type&) = default; \
    type(type&&) = default; \
    type& operator=(const type&) = default; \
    type& operator=(type&&) = default; \
    ~type() = default;

#define CPP2_VIRTUAL_DESTRUCTOR(type) \
    virtual ~type() = default;

// Forward parameter handling
template<typename T>
using forward_param = T&&;

// UFCS support for generated methods
#define CPP2_UFCS(method, object, ...) \
    ufcs_invoke(object, &decltype(object)::method, ##__VA_ARGS__)

// Type mapping for cpp2 syntax
namespace cpp2 {
    // String support
    using string = std::string;
    using string_view = std::string_view;

    // Optional/variant support for unions
    template<typename... Ts>
    using variant = std::variant<Ts...>;

    template<typename T>
    using optional = std::optional<T>;

    // Default initialization helpers
    template<typename T>
    T default_init() {
        return T{};
    }
}

#endif // RUNTIME_SHIM_H
