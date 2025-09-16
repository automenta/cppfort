#ifndef JSON_STUB_H
#define JSON_STUB_H

#include <string>
#include <vector>
#include <map>

// Minimal stub for nlohmann::json to satisfy parse/dump calls in generated code
namespace nlohmann {
    class json {
    public:
        json() {}
        json(const std::string& s) { /* stub parse */ }
        bool is_null() const { return false; }
        std::string dump() const { return "{}"; }  // Empty JSON for stub
        // Operators for access (stubbed to avoid crashes)
        json& operator[](const std::string& key) { static json null; return null; }
        json& operator[](int index) { static json null; return null; }
        bool empty() const { return true; }
        // Static parse
        static json parse(const std::string& s) { return json(s); }
    };
}

#endif  // JSON_STUB_H
