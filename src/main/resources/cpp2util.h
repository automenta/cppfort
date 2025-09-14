// Minimal cpp2util.h for hermetic build
// Pure C++23 - no external dependencies

#ifndef CPP2UTIL_H
#define CPP2UTIL_H

#include <cstdint>
#include <cstddef>
#include <cstring>
#include <utility>

// Minimal utilities needed by cppfront
namespace cpp2 {
    // Basic types
    using i8 = int8_t;
    using i16 = int16_t;
    using i32 = int32_t;
    using i64 = int64_t;
    using u8 = uint8_t;
    using u16 = uint16_t;
    using u32 = uint32_t;
    using u64 = uint64_t;

    // String utilities
    inline bool starts_with(const char* str, const char* prefix) {
        while (*prefix) {
            if (*str != *prefix) return false;
            ++str; ++prefix;
        }
        return true;
    }

    inline bool ends_with(const char* str, const char* suffix) {
        auto len_str = std::strlen(str);
        auto len_suffix = std::strlen(suffix);
        if (len_suffix > len_str) return false;
        return std::strcmp(str + len_str - len_suffix, suffix) == 0;
    }

    // Minimal impl namespace expected by generated code
    namespace impl {
        template<typename T>
        using in = T const&;
        template<typename T>
        using out = T&;
    }

    // Minimal move helper used by generated code
    template<typename T>
    constexpr auto move(T&& v) noexcept -> T&& { return static_cast<T&&>(v); }

}

// UFCS macro used in generated code: CPP2_UFCS(method)(obj, args...)
#ifndef CPP2_UFCS
#define CPP2_UFCS(name) ([&](auto&& _o, auto&&... _a) -> decltype(auto) { return (_o).name(std::forward<decltype(_a)>(_a)...); })
#endif
#endif // CPP2UTIL_H