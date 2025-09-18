#ifndef EXPECTED_SHIM_H
#define EXPECTED_SHIM_H

#include <variant>
#include <optional>
#include <utility>
#include <stdexcept>

namespace expected_shim {

template <typename E>
struct unexpected {
    explicit unexpected(const E& e) : value(e) {}
    explicit unexpected(E&& e) : value(std::move(e)) {}
    E value;
};

template <typename T, typename E>
class expected {
private:
    std::variant<T, unexpected<E>> storage_;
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
        return std::get<1>(storage_).value;
    }
    const E& error() const & {
        if (has_value_) throw std::bad_variant_access{};
        return std::get<1>(storage_).value;
    }
    E&& error() && { return std::move(error()); }
    const E&& error() const && { return std::move(error()); }
};

} // namespace expected_shim

namespace std {

    template <typename T, typename E>

    using expected = expected_shim::expected<T, E>;

}

#endif // EXPECTED_SHIM_H
