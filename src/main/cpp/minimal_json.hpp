// Minimal JSON implementation (object/array/string/number/bool/null support)
#pragma once
#include <string>
#include <vector>
#include <map>
#include <sstream>
#include <iomanip>

namespace minimal_json {

class JsonValue {
public:
    enum Type { Null, Object, Array, String, Number, Boolean };
    Type type = Null;
    std::map<std::string, JsonValue> object;
    std::vector<JsonValue> array;
    std::string string_val;
    double number_val = 0.0;
    bool bool_val = false;

    JsonValue() : type(Null) {}
    JsonValue(const std::string& s) : type(String), string_val(s) {}
    JsonValue(double n) : type(Number), number_val(n) {}
    JsonValue(bool b) : type(Boolean), bool_val(b) {}
    JsonValue(std::map<std::string, JsonValue> o) : type(Object), object(std::move(o)) {}
    JsonValue(std::vector<JsonValue> a) : type(Array), array(std::move(a)) {}

    JsonValue& operator[](const std::string& key) {
        if (type != Object) {
            object.clear();
            type = Object;
            array.clear();
            string_val.clear();
            number_val = 0;
            bool_val = false;
        }
        object[key];
        return *this;
    }

    JsonValue& operator[](size_t index) {
        if (type != Array) {
            object.clear();
            type = Array;
            array.resize(index + 1);
        }
        if (index >= array.size()) array.resize(index + 1);
        return array[index];
    }

    std::string dump(int indent = 2) const {
        std::ostringstream oss;
        std::string ind_str(2 * indent, ' ');
        switch (type) {
            case Object: {
                oss << "{\n";
                bool first = true;
                for (const auto& p : object) {
                    if (!first) oss << ",\n";
                    oss << ind_str << "  \"" << escape(p.first) << "\": " << p.second.dump(indent);
                    first = false;
                }
                oss << "\n}";
                break;
            }
            case Array: {
                oss << "[\n";
                bool first = true;
                for (const auto& v : array) {
                    if (!first) oss << ",\n";
                    oss << ind_str << "  " << v.dump(indent);
                    first = false;
                }
                oss << "\n]";
                break;
            }
            case String:
                oss << "\"" << escape(string_val) << "\"";
                break;
            case Number:
                oss << number_val;
                break;
            case Boolean:
                oss << bool_val;
                break;
            case Null:
                oss << "null";
                break;
        }
        return oss.str();
    }

private:
    std::string escape(const std::string& s) const {
        std::string escaped;
        for (char c : s) {
            if (c == '"' || c == '\\') escaped += '\\';
            escaped += c;
        }
        return escaped;
    }
};

} // namespace minimal_json

// Usage: JsonValue j; j["test"] = "path"; j["status"] = "fail"; std::ofstream f("file.json"); f << j.dump(2);
