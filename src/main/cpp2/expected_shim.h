#ifndef EXPECTED_SHIM_H
#define EXPECTED_SHIM_H

#include <variant>
#include <optional>
#include <utility>
#include <stdexcept>
#include <string>

namespace expected_shim {

template <typename E>
struct unexpected {
    explicit unexpected(const E& e) : value(e) {}
    explicit unexpected(E&& e) : value(std::move(e)) {}
    E value;
};

// Deduction guide for string literals
template <size_t N>
unexpected(const char (&)[N]) -> unexpected<std::string>;

template <typename T, typename E>
class expected {
private:
    std::variant<T, E> storage_;
    bool has_value_ = false;

public:
    expected(T&& t) : storage_(std::in_place_index<0>, std::forward<T>(t)), has_value_(true) {}
    expected(const T& t) : storage_(std::in_place_index<0>, t), has_value_(true) {}
    expected(unexpected<E> u) : storage_(std::in_place_index<1>, std::move(u.value)), has_value_(false) {}
    expected(const unexpected<E>& u) : storage_(std::in_place_index<1>, u.value), has_value_(false) {}

    explicit operator bool() const noexcept { return has_value_; }

    T& value() & {
        if (!has_value_) throw std::bad_variant_access{};
        return std::get<0>(storage_);
    }
    const T& value() const & {
        if (!has_value_) throw std::bad_variant_access{};
        return std::get<0>(storage_);
    }
    T&& value() && { return std::move(value()); }
    const T&& value() const && { return std::move(value()); }

    E& error() & {
        if (has_value_) throw std::bad_variant_access{};
        return std::get<1>(storage_);
    }
    const E& error() const & {
        if (has_value_) throw std::bad_variant_access{};
        return std::get<1>(storage_);
    }
    E&& error() && { return std::move(error()); }
    const E&& error() const && { return std::move(error()); }
};

} // namespace expected_shim

// Use expected_shim throughout instead of std::expected
using expected_shim::expected;
using expected_shim::unexpected;

#endif // EXPECTED_SHIM_H
