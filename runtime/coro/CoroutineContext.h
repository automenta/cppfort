#ifndef CPPFORT_RUNTIME_CORO_COROUTINECONTEXT_H
#define CPPFORT_RUNTIME_CORO_COROUTINECONTEXT_H

#include <typeindex>
#include <unordered_map>
#include <any>
#include <memory>
#include <memory>

namespace cppfort::coro {

class CoroutineContext {
public:
    template<typename T>
    void set(std::shared_ptr<T> value) {
        std::type_index k(typeid(T));
        ctx_[k] = value;
    }

    template<typename T>
    std::shared_ptr<T> get() const {
        auto it = ctx_.find(std::type_index(typeid(T)));
        if (it == ctx_.end()) return nullptr;
        return std::any_cast<std::shared_ptr<T>>(it->second);
    }

    // Convenience: attach an element by move and return stored pointer
    template<typename T>
    std::shared_ptr<T> emplace_and_get(T&& value) {
        auto p = std::make_shared<T>(std::forward<T>(value));
        set<T>(p);
        return p;
    }

private:
    std::unordered_map<std::type_index, std::any> ctx_;

};

} // namespace

#endif
