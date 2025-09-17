#pragma once

#include <cstdint>
#include <string>
#include <vector>
#include <span>
#include <iostream>
#include <tuple>

using std::string;
using std::vector;
using std::span;
using std::tuple;
using std::size_t;
using std::cout;
using std::endl;

namespace cpp2 {
    // Stub for baseline Cpp2 utilities
    template<typename T>
    T* new_() { return new T(); }
    
    template<typename T>
    void delete_(T* p) { delete p; }
    
    // Basic for Cpp2 features
    template<typename T>
    span<const T> as_const_span(const T* data, size_t size) {
        return span<const T>(data, size);
    }
    
    // Add more as needed for baseline
}
