// taxonomical_aliases.h - Global taxonomical aliases for AGENTS codebase
// Ontological mapping: i32=int, u8=uint8_t, etc. per spec (EBNF/RFCs).
// Immutable classes: Use const-correct structs.
// Concurrent: jthreads for non-blocking ops.

#ifndef TAXONOMICAL_ALIASES_H
#define TAXONOMICAL_ALIASES_H

#include <cstdint>
#include <string>
#include <vector>
#include <map>
#include <thread>
#include <chrono>
#include <mutex>
#include <memory>
#include <deque>

// Taxonomical aliases
using i32 = int32_t;
using u8 = uint8_t;
using u64 = uint64_t;
using str = std::string;
using vec = std::vector;
using map = std::map;
using cstr = const char*;
using bstr = std::string_view;  // Borrowed string
using chrono = std::chrono;
using jthread = std::jthread;
using mutex = std::mutex;
using unique_ptr = std::unique_ptr;

// Immutable base for const-correct classes
template<typename T>
struct Immutable : public T {
    Immutable(const T& other) : T(other) {}
    Immutable(T&& other) : T(std::move(other)) {}
    Immutable(const Immutable&) = default;
    Immutable& operator=(const Immutable&) = delete;  // No mutation
    ~Immutable() = default;
};

// Example usage: Immutable<str> imm_str = "immutable"s;

// For EBNF parsing (ontological mapping)
namespace ebnf {
    using production = str;
    using rule = map<str, production>;
}

// For RFC protocols (e.g., RFC9110 HTTP)
namespace rfc {
    using http_status = i32;
    constexpr http_status OK = 200;
    constexpr http_status NOT_FOUND = 404;
}

// Concurrent utilities
namespace concurrent {
    using stop_token = std::stop_token;
    template<typename F>
    auto async(F&& f) -> jthread { return jthread(std::forward<F>(f)); }
}

#endif // TAXONOMICAL_ALIASES_H
