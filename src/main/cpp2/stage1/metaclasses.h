#ifndef STAGE1_METACLASSES_H
#define STAGE1_METACLASSES_H

#include <string>
#include <vector>
#include <sstream>

namespace stage1::metaclasses {

// Base metaclass processor interface
class MetaclassProcessor {
public:
    virtual ~MetaclassProcessor() = default;
    virtual std::string process(const std::string& type_name,
                                const std::vector<std::string>& members) = 0;
    virtual std::string getName() const = 0;
};

// Interface metaclass - pure virtual interface with virtual destructor
class InterfaceMetaclass : public MetaclassProcessor {
public:
    std::string getName() const override { return "interface"; }

    std::string process(const std::string& type_name,
                       const std::vector<std::string>& members) override {
        std::stringstream out;
        out << "class " << type_name << " {\n";
        out << "public:\n";

        // Add virtual destructor
        out << "    virtual ~" << type_name << "() = default;\n";

        // Process member functions as pure virtual
        for (const auto& member : members) {
            // Parse member to extract function signature
            // For now, make all functions pure virtual
            if (member.find("operator=") != std::string::npos) {
                continue; // Skip operator= in interfaces
            }

            // Simple heuristic: if it has parentheses, it's a function
            if (member.find('(') != std::string::npos) {
                out << "    virtual " << member;
                if (member.back() != ';') {
                    // Make it pure virtual
                    size_t semicolon = member.rfind(';');
                    if (semicolon != std::string::npos) {
                        out.write(member.c_str(), semicolon);
                    } else {
                        out << member;
                    }
                    out << " = 0;\n";
                } else {
                    out << "\n";
                }
            }
        }

        // Add protected copy/move operations
        out << "protected:\n";
        out << "    " << type_name << "() = default;\n";
        out << "    " << type_name << "(const " << type_name << "&) = default;\n";
        out << "    " << type_name << "(" << type_name << "&&) = default;\n";
        out << "    " << type_name << "& operator=(const " << type_name << "&) = default;\n";
        out << "    " << type_name << "& operator=(" << type_name << "&&) = default;\n";

        out << "};\n";
        return out.str();
    }
};

// Struct metaclass - all members public, generates constructor
class StructMetaclass : public MetaclassProcessor {
public:
    std::string getName() const override { return "struct"; }

    std::string process(const std::string& type_name,
                       const std::vector<std::string>& members) override {
        std::stringstream out;
        std::stringstream ctor_params;
        std::stringstream ctor_init_list;
        std::vector<std::pair<std::string, std::string>> data_members;

        // Parse members to extract data members
        for (const auto& member : members) {
            auto colon_pos = member.find(':');
            if (colon_pos != std::string::npos) {
                std::string name = member.substr(0, colon_pos);
                std::string type = member.substr(colon_pos + 1);

                // Trim whitespace
                name.erase(0, name.find_first_not_of(" \t"));
                name.erase(name.find_last_not_of(" \t") + 1);
                type.erase(0, type.find_first_not_of(" \t"));
                type.erase(type.find_last_not_of(" \t;") + 1);

                data_members.push_back({name, type});
            }
        }

        out << "struct " << type_name << " {\n";

        // Generate data members
        for (const auto& [name, type] : data_members) {
            out << "    " << type << " " << name << ";\n";

            // Build constructor parameters
            if (!ctor_params.str().empty()) {
                ctor_params << ", ";
            }
            ctor_params << type << " " << name << "_";

            // Build initializer list
            if (!ctor_init_list.str().empty()) {
                ctor_init_list << ", ";
            }
            ctor_init_list << name << "(std::move(" << name << "_))";
        }

        // Generate constructor if we have members
        if (!data_members.empty()) {
            out << "\n    // Generated constructor\n";
            out << "    " << type_name << "(" << ctor_params.str() << ")\n";
            out << "        : " << ctor_init_list.str() << " {}\n";

            // Default constructor if all members have defaults
            out << "    " << type_name << "() = default;\n";
        }

        out << "};\n";
        return out.str();
    }
};

// Value metaclass - generates comparison operators, copy/move semantics
class ValueMetaclass : public MetaclassProcessor {
public:
    std::string getName() const override { return "value"; }

    std::string process(const std::string& type_name,
                       const std::vector<std::string>& members) override {
        std::stringstream out;
        std::vector<std::pair<std::string, std::string>> data_members;

        // Parse members
        for (const auto& member : members) {
            auto colon_pos = member.find(':');
            if (colon_pos != std::string::npos) {
                std::string name = member.substr(0, colon_pos);
                std::string type = member.substr(colon_pos + 1);

                name.erase(0, name.find_first_not_of(" \t"));
                name.erase(name.find_last_not_of(" \t") + 1);
                type.erase(0, type.find_first_not_of(" \t"));
                type.erase(type.find_last_not_of(" \t;") + 1);

                data_members.push_back({name, type});
            }
        }

        out << "class " << type_name << " {\n";
        out << "public:\n";

        // Generate data members
        for (const auto& [name, type] : data_members) {
            out << "    " << type << " " << name << ";\n";
        }

        // Generate default constructor
        out << "\n    " << type_name << "() = default;\n";

        // Generate comparison operators (C++20 style)
        out << "\n    // Generated comparison operators\n";
        out << "    auto operator<=>(const " << type_name << "&) const = default;\n";
        out << "    bool operator==(const " << type_name << "&) const = default;\n";

        // Rule of zero - compiler generates copy/move
        out << "\n    // Rule of zero - compiler generated copy/move\n";
        out << "    " << type_name << "(const " << type_name << "&) = default;\n";
        out << "    " << type_name << "(" << type_name << "&&) = default;\n";
        out << "    " << type_name << "& operator=(const " << type_name << "&) = default;\n";
        out << "    " << type_name << "& operator=(" << type_name << "&&) = default;\n";
        out << "    ~" << type_name << "() = default;\n";

        out << "};\n";
        return out.str();
    }
};

// Union metaclass - generates tagged union with safe access
class UnionMetaclass : public MetaclassProcessor {
public:
    std::string getName() const override { return "union"; }

    std::string process(const std::string& type_name,
                       const std::vector<std::string>& members) override {
        std::stringstream out;
        std::vector<std::pair<std::string, std::string>> alternatives;

        // Parse alternatives
        for (const auto& member : members) {
            auto colon_pos = member.find(':');
            if (colon_pos != std::string::npos) {
                std::string name = member.substr(0, colon_pos);
                std::string type = member.substr(colon_pos + 1);

                name.erase(0, name.find_first_not_of(" \t"));
                name.erase(name.find_last_not_of(" \t") + 1);
                type.erase(0, type.find_first_not_of(" \t"));
                type.erase(type.find_last_not_of(" \t;") + 1);

                alternatives.push_back({name, type});
            }
        }

        out << "#include <variant>\n";
        out << "#include <string>\n\n";

        out << "class " << type_name << " {\n";
        out << "public:\n";

        // Generate enum for discriminator
        out << "    enum Kind {\n";
        for (size_t i = 0; i < alternatives.size(); ++i) {
            out << "        " << alternatives[i].first << "_kind";
            if (i < alternatives.size() - 1) out << ",";
            out << "\n";
        }
        out << "    };\n\n";

        // Generate variant storage
        out << "private:\n";
        out << "    std::variant<";
        for (size_t i = 0; i < alternatives.size(); ++i) {
            if (i > 0) out << ", ";
            out << alternatives[i].second;
        }
        out << "> storage_;\n\n";

        out << "public:\n";
        // Generate constructors for each alternative
        for (const auto& [name, type] : alternatives) {
            out << "    explicit " << type_name << "(" << type << " value)\n";
            out << "        : storage_(std::move(value)) {}\n\n";
        }

        // Generate is_ methods
        for (size_t i = 0; i < alternatives.size(); ++i) {
            const auto& [name, type] = alternatives[i];
            out << "    bool is_" << name << "() const {\n";
            out << "        return std::holds_alternative<" << type << ">(storage_);\n";
            out << "    }\n\n";
        }

        // Generate as_ methods
        for (const auto& [name, type] : alternatives) {
            out << "    " << type << "& as_" << name << "() {\n";
            out << "        return std::get<" << type << ">(storage_);\n";
            out << "    }\n";
            out << "    const " << type << "& as_" << name << "() const {\n";
            out << "        return std::get<" << type << ">(storage_);\n";
            out << "    }\n\n";
        }

        // Generate visit helper
        out << "    template<typename Visitor>\n";
        out << "    auto visit(Visitor&& v) {\n";
        out << "        return std::visit(std::forward<Visitor>(v), storage_);\n";
        out << "    }\n";

        out << "};\n";
        return out.str();
    }
};

// DataClass metaclass - Kotlin-style data class with copy(), toString(), hashCode()
class DataClassMetaclass : public MetaclassProcessor {
public:
    std::string getName() const override { return "data_class"; }

    std::string process(const std::string& type_name,
                       const std::vector<std::string>& members) override {
        std::stringstream out;
        std::vector<std::pair<std::string, std::string>> data_members;

        // Parse members
        for (const auto& member : members) {
            auto colon_pos = member.find(':');
            if (colon_pos != std::string::npos) {
                std::string name = member.substr(0, colon_pos);
                std::string type = member.substr(colon_pos + 1);

                name.erase(0, name.find_first_not_of(" \t"));
                name.erase(name.find_last_not_of(" \t") + 1);
                type.erase(0, type.find_first_not_of(" \t"));
                type.erase(type.find_last_not_of(" \t;") + 1);

                data_members.push_back({name, type});
            }
        }

        out << "class " << type_name << " {\n";
        out << "public:\n";

        // Generate data members
        for (const auto& [name, type] : data_members) {
            out << "    " << type << " " << name << ";\n";
        }

        // Generate default constructor
        out << "\n    " << type_name << "() = default;\n";

        // Generate comparison operators
        out << "\n    auto operator<=>(const " << type_name << "&) const = default;\n";
        out << "    bool operator==(const " << type_name << "&) const = default;\n";

        // Generate copy() method - Kotlin-style
        out << "\n    // Kotlin-style copy method\n";
        out << "    " << type_name << " copy(";
        bool first = true;
        for (const auto& [name, type] : data_members) {
            if (!first) out << ", ";
            out << "std::optional<" << type << "> new_" << name << " = std::nullopt";
            first = false;
        }
        out << ") const {\n";
        out << "        " << type_name << " result = *this;\n";
        for (const auto& [name, type] : data_members) {
            out << "        if (new_" << name << ".has_value()) result." << name << " = *new_" << name << ";\n";
        }
        out << "        return result;\n";
        out << "    }\n";

        // Generate toString() method
        out << "\n    // Kotlin-style toString method\n";
        out << "    std::string toString() const {\n";
        out << "        std::stringstream ss;\n";
        out << "        ss << ";
        out << '"';
        out << type_name;
        out << '(';
        out << '"';
        out << ';';
        out << '\n';
        if (!data_members.empty()) {
            out << "        bool first_field = true;\n";
            for (const auto& [name, type] : data_members) {
                out << "        if (!first_field) ss << ";
                out << '"';
                out << ", ";
                out << '"';
                out << ';';
                out << '\n';
                out << "        ss << ";
                out << '"';
                out << name;
                out << '=';
                out << '"';
                out << " << ";
                out << name;
                out << ';';
                out << '\n';
                out << "        first_field = false;\n";
            }
        }
        out << "        ss << ";
        out << '"';
        out << ')';
        out << '"';
        out << ';';
        out << '\n';
        out << "        return ss.str();\n";
        out << "    }\n";

        // Generate hashCode() method
        out << "\n    // Kotlin-style hashCode method\n";
        out << "    std::size_t hashCode() const {\n";
        out << "        std::size_t hash = 0;\n";
        for (const auto& [name, type] : data_members) {
            out << "        hash ^= std::hash<" << type << ">{}(" << name << ") + 0x9e3779b9 + (hash << 6) + (hash >> 2);\n";
        }
        out << "        return hash;\n";
        out << "    }\n";

        out << "};\n";
        return out.str();
    }
};

// Sealed metaclass - Kotlin-style sealed class for exhaustive pattern matching
class SealedMetaclass : public MetaclassProcessor {
public:
    std::string getName() const override { return "sealed"; }

    std::string process(const std::string& type_name,
                       const std::vector<std::string>& members) override {
        std::stringstream out;

        out << "class " << type_name << " {\n";
        out << "public:\n";
        out << "    virtual ~" << type_name << "() = default;\n";
        out << "    virtual std::string typeName() const = 0;\n";
        out << "    virtual bool isExhaustive() const { return true; }\n";

        // Process member functions as pure virtual
        for (const auto& member : members) {
            if (member.find('(') != std::string::npos &&
                member.find("operator=") == std::string::npos) {
                out << "    virtual " << member;
                if (member.find('=') == std::string::npos) {
                    out << " = 0";
                }
                out << ";\n";
            }
        }

        out << "protected:\n";
        out << "    " << type_name << "() = default;\n";
        out << "    " << type_name << "(const " << type_name << "&) = default;\n";
        out << "    " << type_name << "& operator=(const " << type_name << "&) = default;\n";
        out << "};\n";
        return out.str();
    }
};

// Factory function to get metaclass processor by name
inline std::unique_ptr<MetaclassProcessor> getMetaclassProcessor(const std::string& name) {
    if (name == "interface") {
        return std::make_unique<InterfaceMetaclass>();
    } else if (name == "struct") {
        return std::make_unique<StructMetaclass>();
    } else if (name == "value") {
        return std::make_unique<ValueMetaclass>();
    } else if (name == "union") {
        return std::make_unique<UnionMetaclass>();
    } else if (name == "data_class") {
        return std::make_unique<DataClassMetaclass>();
    } else if (name == "sealed") {
        return std::make_unique<SealedMetaclass>();
    }
    return nullptr;
}

} // namespace stage1::metaclasses

#endif // STAGE1_METACLASSES_H
