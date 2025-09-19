#include <filesystem>
#include <fstream>
#include <iostream>
#include <regex>
#include <sstream>
#include <string>
#include <string_view>
#include <vector>

namespace stage0 {

// TranslationMode (important): toggles regex direction between forward CPP2->C++
// and reverse C++->CPP2 conversions.
enum class TranslationMode {
    Forward,
    Reverse
};

namespace {

constexpr std::string_view whitespace_chars = " \t\f\r\n";

std::string trim(std::string_view text) {
    auto begin = text.find_first_not_of(whitespace_chars);
    if (begin == std::string_view::npos) {
        return {};
    }
    auto end = text.find_last_not_of(whitespace_chars);
    return std::string{text.substr(begin, end - begin + 1)};
}

bool ends_with_semicolon(std::string_view text) {
    auto trimmed = trim(text);
    return !trimmed.empty() && trimmed.back() == ';';
}

std::vector<std::string> split_parameters(std::string_view params) {
    std::vector<std::string> result;
    std::string current;
    int paren_depth = 0;
    int angle_depth = 0;
    int brace_depth = 0;
    for (char ch : params) {
        switch (ch) {
        case '<': ++angle_depth; break;
        case '>': if (angle_depth > 0) --angle_depth; break;
        case '(': ++paren_depth; break;
        case ')': if (paren_depth > 0) --paren_depth; break;
        case '[': ++brace_depth; break;
        case ']': if (brace_depth > 0) --brace_depth; break;
        case ',':
            if (paren_depth == 0 && angle_depth == 0 && brace_depth == 0) {
                result.push_back(trim(current));
                current.clear();
                continue;
            }
            break;
        default:
            break;
        }
        current.push_back(ch);
    }
    if (!current.empty()) {
        result.push_back(trim(current));
    }
    return result;
}

std::string convert_parameter(std::string_view param_text) {
    auto param = trim(param_text);
    if (param.empty()) {
        return {};
    }

    std::string default_value;
    auto equals_pos = param.find('=');
    if (equals_pos != std::string::npos) {
        default_value = trim(param.substr(equals_pos + 1));
        param = trim(param.substr(0, equals_pos));
    }

    auto colon_pos = param.find(':');
    if (colon_pos == std::string::npos) {
        std::string converted = "auto " + std::string{param};
        if (!default_value.empty()) {
            converted += " = " + default_value;
        }
        return converted;
    }

    auto name_part = trim(param.substr(0, colon_pos));
    auto type_part = trim(param.substr(colon_pos + 1));

    auto last_space = name_part.find_last_of(" \t");
    std::string name = last_space == std::string::npos ? std::string{name_part}
                                                       : std::string{trim(name_part.substr(last_space + 1))};
    if (name.empty()) {
        name = "param";
    }

    std::string type = type_part.empty() ? "auto" : std::string{type_part};
    std::string converted = type + " " + name;
    if (!default_value.empty()) {
        converted += " = " + default_value;
    }
    return converted;
}

std::string convert_parameters(std::string_view params) {
    auto pieces = split_parameters(params);
    std::vector<std::string> converted;
    converted.reserve(pieces.size());
    for (const auto& piece : pieces) {
        auto converted_piece = convert_parameter(piece);
        if (!converted_piece.empty()) {
            converted.push_back(std::move(converted_piece));
        }
    }

    std::ostringstream joined;
    for (std::size_t i = 0; i < converted.size(); ++i) {
        if (i > 0) {
            joined << ", ";
        }
        joined << converted[i];
    }
    return joined.str();
}

std::string convert_parameter_to_cpp2(std::string_view param_text) {
    auto param = trim(param_text);
    if (param.empty()) {
        return {};
    }

    std::string default_value;
    auto equals_pos = param.find('=');
    if (equals_pos != std::string::npos) {
        default_value = trim(param.substr(equals_pos + 1));
        param = trim(param.substr(0, equals_pos));
    }

    auto last_space = param.find_last_of(" \t");
    std::string type;
    std::string name;
    if (last_space == std::string::npos) {
        name = std::string{param};
    } else {
        type = std::string{trim(param.substr(0, last_space))};
        name = std::string{trim(param.substr(last_space + 1))};
    }
    if (name.empty()) {
        name = "param";
    }

    std::ostringstream builder;
    builder << name;
    if (!type.empty()) {
        builder << ": " << type;
    }
    if (!default_value.empty()) {
        builder << " = " << default_value;
    }
    return builder.str();
}

std::string convert_parameters_to_cpp2(std::string_view params) {
    auto pieces = split_parameters(params);
    std::vector<std::string> converted;
    converted.reserve(pieces.size());
    for (const auto& piece : pieces) {
        auto converted_piece = convert_parameter_to_cpp2(piece);
        if (!converted_piece.empty()) {
            converted.push_back(std::move(converted_piece));
        }
    }

    std::ostringstream joined;
    for (std::size_t i = 0; i < converted.size(); ++i) {
        if (i > 0) {
            joined << ", ";
        }
        joined << converted[i];
    }
    return joined.str();
}

std::string default_return_type(const std::string& name, const std::string& explicit_return) {
    auto trimmed = trim(explicit_return);
    if (!trimmed.empty()) {
        return trimmed;
    }
    if (name == "main") {
        return "int";
    }
    return "void";
}

std::string make_function_signature(const std::string& indent,
                                    const std::string& name,
                                    std::string_view params,
                                    const std::string& return_type) {
    auto converted_params = convert_parameters(params);
    if (name == "main" && return_type == "int") {
        return indent + "int " + name + "(" + converted_params + ")";
    }
    return indent + "auto " + name + "(" + converted_params + ") -> " + return_type;
}

std::string handle_function_expression(const std::smatch& match) {
    const auto indent = match.str(1);
    const auto name = match.str(2);
    const auto params = match.str(3);
    const auto explicit_return = match.str(4);
    auto expression = trim(match.str(5));

    const auto return_type = default_return_type(name, explicit_return);
    const auto signature = make_function_signature(indent, name, params, return_type);

    std::ostringstream builder;
    builder << signature << " {\n";
    if (return_type == "void" || (name == "main" && return_type == "int")) {
        builder << indent << "    " << expression;
        if (!ends_with_semicolon(expression)) {
            builder << ';';
        }
        builder << "\n";
        if (name == "main" && return_type == "int") {
            builder << indent << "    return 0;\n";
        }
    } else {
        builder << indent << "    return " << expression;
        if (!ends_with_semicolon(expression)) {
            builder << ';';
        }
        builder << "\n";
    }
    builder << indent << "}";
    return builder.str();
}

std::string handle_function_block(const std::smatch& match) {
    const auto indent = match.str(1);
    const auto name = match.str(2);
    const auto params = match.str(3);
    const auto explicit_return = match.str(4);

    const auto return_type = default_return_type(name, explicit_return);
    const auto signature = make_function_signature(indent, name, params, return_type);
    return signature + " {";
}

std::string handle_variable_with_type(const std::smatch& match) {
    const auto indent = match.str(1);
    const auto name = match.str(2);
    auto type = trim(match.str(3));
    auto expression = trim(match.str(4));
    if (type.empty()) {
        type = "auto";
    }
    std::ostringstream builder;
    builder << indent << type << ' ' << name << " = " << expression;
    if (!ends_with_semicolon(expression)) {
        builder << ';';
    }
    return builder.str();
}

std::string handle_variable_auto(const std::smatch& match) {
    const auto indent = match.str(1);
    const auto name = match.str(2);
    auto expression = trim(match.str(3));
    std::ostringstream builder;
    builder << indent << "auto " << name << " = " << expression;
    if (!ends_with_semicolon(expression)) {
        builder << ';';
    }
    return builder.str();
}

std::string transform_line_forward(const std::string& line) {
    static const std::regex function_block_regex(R"(^([ \t]*)([A-Za-z_]\w*)\s*:\s*\(([^)]*)\)\s*(?:->\s*([^=\{]+))?\s*=\s*\{\s*$)");
    static const std::regex function_expr_regex(R"(^([ \t]*)([A-Za-z_]\w*)\s*:\s*\(([^)]*)\)\s*(?:->\s*([^=]+))?\s*=\s*(.+)\s*;\s*$)");
    static const std::regex var_with_type_regex(R"(^([ \t]*)([A-Za-z_]\w*)\s*:\s*([^=]+?)\s*=\s*(.+)\s*;\s*$)");
    static const std::regex var_auto_regex(R"(^([ \t]*)([A-Za-z_]\w*)\s*:=\s*(.+)\s*;\s*$)");
    static const std::regex var_keyword_regex(R"(^([ \t]*)var\s+([A-Za-z_]\w*)\s*=\s*(.+)\s*;\s*$)");

    std::smatch match;
    if (std::regex_match(line, match, function_block_regex)) {
        return handle_function_block(match);
    }
    if (std::regex_match(line, match, function_expr_regex)) {
        return handle_function_expression(match);
    }
    if (std::regex_match(line, match, var_with_type_regex)) {
        return handle_variable_with_type(match);
    }
    if (std::regex_match(line, match, var_auto_regex)) {
        return handle_variable_auto(match);
    }
    if (std::regex_match(line, match, var_keyword_regex)) {
        return handle_variable_auto(match);
    }
    return line;
}

std::string transform_line_reverse(const std::string& line) {
    static const std::regex auto_var_regex(R"(^([ \t]*)auto\s+([A-Za-z_]\w*)\s*=\s*(.+)\s*;\s*$)");
    static const std::regex typed_var_regex(R"(^([ \t]*)([^=\{]+?)\s+([A-Za-z_]\w*)\s*=\s*(.+)\s*;\s*$)");
    static const std::regex auto_function_regex(R"(^([ \t]*)auto\s+([A-Za-z_]\w*)\s*\(([^)]*)\)\s*(?:->\s*([^\{]+))?\s*\{\s*$)");
    static const std::regex main_function_regex(R"(^([ \t]*)int\s+main\s*\(([^)]*)\)\s*\{\s*$)");

    std::smatch match;
    if (std::regex_match(line, match, auto_var_regex)) {
        const auto indent = match.str(1);
        const auto name = match.str(2);
        auto expression = trim(match.str(3));
        std::ostringstream builder;
        builder << indent << name << " := " << expression;
        if (!ends_with_semicolon(expression)) {
            builder << ';';
        }
        return builder.str();
    }
    if (std::regex_match(line, match, typed_var_regex)) {
        auto type = trim(match.str(2));
        if (type.empty()) {
            return line;
        }
        if (type == "auto") {
            return line;
        }
        const auto indent = match.str(1);
        const auto name = match.str(3);
        auto expression = trim(match.str(4));
        std::ostringstream builder;
        builder << indent << name << ": " << type << " = " << expression;
        if (!ends_with_semicolon(expression)) {
            builder << ';';
        }
        return builder.str();
    }
    if (std::regex_match(line, match, auto_function_regex)) {
        const auto indent = match.str(1);
        const auto name = match.str(2);
        const auto params = match.str(3);
        auto return_type = trim(match.str(4));
        auto cpp2_params = convert_parameters_to_cpp2(params);
        std::ostringstream builder;
        builder << indent << name << ": (" << cpp2_params << ")";
        if (!return_type.empty() && return_type != "void") {
            builder << " -> " << return_type;
        }
        builder << " = {";
        return builder.str();
    }
    if (std::regex_match(line, match, main_function_regex)) {
        const auto indent = match.str(1);
        const auto params = match.str(2);
        auto cpp2_params = convert_parameters_to_cpp2(params);
        std::ostringstream builder;
        builder << indent << "main: (" << cpp2_params << ") -> int = {";
        return builder.str();
    }
    return line;
}

} // namespace

std::string transpile_text(const std::string& input, TranslationMode mode) {
    std::istringstream reader(input);
    std::string line;
    std::vector<std::string> lines;
    lines.reserve(128);
    while (std::getline(reader, line)) {
        if (!line.empty() && line.back() == '\r') {
            line.pop_back();
        }
        if (mode == TranslationMode::Forward) {
            lines.push_back(transform_line_forward(line));
        } else {
            lines.push_back(transform_line_reverse(line));
        }
    }

    std::ostringstream output;
    for (std::size_t i = 0; i < lines.size(); ++i) {
        if (i > 0) {
            output << '\n';
        }
        output << lines[i];
    }
    if (!input.empty() && input.back() == '\n') {
        output << '\n';
    }
    return output.str();
}

bool transpile_file(const std::filesystem::path& input,
                    const std::filesystem::path& output,
                    TranslationMode mode,
                    std::string& error_message) {
    std::ifstream source(input, std::ios::binary);
    if (!source) {
        error_message = "Failed to open input file: " + input.string();
        return false;
    }

    std::ostringstream buffer;
    buffer << source.rdbuf();
    if (!source.good() && !source.eof()) {
        error_message = "Failed to read input file: " + input.string();
        return false;
    }

    auto transpiled = transpile_text(buffer.str(), mode);

    if (auto parent = output.parent_path(); !parent.empty()) {
        std::error_code ec;
        std::filesystem::create_directories(parent, ec);
        if (ec) {
            error_message = "Failed to create output directories: " + parent.string();
            return false;
        }
    }

    std::ofstream out_file(output, std::ios::binary);
    if (!out_file) {
        error_message = "Failed to open output file: " + output.string();
        return false;
    }
    out_file << transpiled;
    if (!out_file) {
        error_message = "Failed to write output file: " + output.string();
        return false;
    }
    return true;
}

} // namespace stage0

int main(int argc, char** argv) {
    stage0::TranslationMode mode = stage0::TranslationMode::Forward;
    int arg_index = 1;
    if (arg_index < argc) {
        const std::string_view option = argv[arg_index];
        if (option == "--reverse") {
            mode = stage0::TranslationMode::Reverse;
            ++arg_index;
        } else if (option == "--forward") {
            mode = stage0::TranslationMode::Forward;
            ++arg_index;
        }
    }

    if (argc - arg_index != 2) {
        std::cerr << "Usage: stage0_transpiler [--forward|--reverse] <input> <output>\n";
        return 1;
    }

    const std::filesystem::path input_path = argv[arg_index];
    const std::filesystem::path output_path = argv[arg_index + 1];

    std::string error_message;
    if (!stage0::transpile_file(input_path, output_path, mode, error_message)) {
        std::cerr << error_message << '\n';
        return 1;
    }
    return 0;
}
