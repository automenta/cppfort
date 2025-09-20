#pragma once
// Runtime shim placeholder for stage1 transpiler
// This file provides minimal runtime support for transpiled cpp2 code

#include <string>
#include <vector>
#include <memory>

namespace cpp2 {
    // Placeholder for cpp2 runtime support
    template<typename T>
    using in = const T&;

    template<typename T>
    using out = T&;

    template<typename T>
    using move = T&&;
}