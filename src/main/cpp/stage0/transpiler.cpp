#include <algorithm>
#include <cctype>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <optional>
#include <stack>
#include <unordered_map>
#include <regex>
#include <sstream>
#include <string>
#include <string_view>
#include <vector>

namespace stage0 {

// TranslationMode (important): toggles direction between CPP2->C++ and C++->CPP2.
enum class TranslationMode {
    Forward,
    Reverse
};

namespace {

namespace syntax {

enum class TokenKind {
    End,
    Identifier,
    Number,
    String,
    Punct,
    Operator,
    Keyword,
    Directive
};

struct Token {
    TokenKind kind = TokenKind::End;
    std::string text;
    std::size_t line = 0;
    std::size_t column = 0;
};

static const std::unordered_map<std::string, TokenKind> kKeywordMap = {
    {"namespace", TokenKind::Keyword},
    {"struct", TokenKind::Keyword},
    {"enum", TokenKind::Keyword},
    {"class", TokenKind::Keyword},
    {"template", TokenKind::Keyword},
    {"requires", TokenKind::Keyword},
    {"inspect", TokenKind::Keyword},
    {"if", TokenKind::Keyword},
    {"else", TokenKind::Keyword},
    {"for", TokenKind::Keyword},
    {"while", TokenKind::Keyword},
    {"return", TokenKind::Keyword},
    {"in", TokenKind::Keyword},
    {"inout", TokenKind::Keyword},
    {"move", TokenKind::Keyword},
    {"forward", TokenKind::Keyword},
    {"copy", TokenKind::Keyword},
    {"out", TokenKind::Keyword},
    {"unsafe", TokenKind::Keyword}
};

class Tokenizer {
public:
    explicit Tokenizer(std::string_view source)
        : source_(source) {}

    std::vector<Token> lex() {
        std::vector<Token> tokens;
        while (auto tok = next()) {
            if (tok->kind == TokenKind::Directive || tok->kind == TokenKind::End) {
                tokens.push_back(*tok);
                if (tok->kind == TokenKind::End) {
                    break;
                }
                continue;
            }
            tokens.push_back(*tok);
        }
        if (tokens.empty() || tokens.back().kind != TokenKind::End) {
            tokens.push_back({TokenKind::End, "", line_, column_});
        }
        return tokens;
    }

private:
    std::optional<Token> next() {
        consumeWhitespaceAndComments();
        if (pos_ >= source_.size()) {
            return Token{TokenKind::End, "", line_, column_};
        }

        auto line_start = line_;
        auto column_start = column_;
        char ch = peek();

        if (ch == '#') {
            std::string directive;
            while (pos_ < source_.size() && source_[pos_] != '\n') {
                directive += source_[pos_++];
            }
            advance();
            return Token{TokenKind::Directive, directive, line_start, column_start};
        }

        if (std::isalpha(static_cast<unsigned char>(ch)) || ch == '_' || ch == '@') {
            std::string ident;
            ident += ch;
            advance();
            while (pos_ < source_.size()) {
                char c = peek();
                if (std::isalnum(static_cast<unsigned char>(c)) || c == '_' || c == ':' || c == '.') {
                    ident += c;
                    advance();
                } else {
                    break;
                }
            }
            if (auto it = kKeywordMap.find(ident); it != kKeywordMap.end()) {
                return Token{TokenKind::Keyword, ident, line_start, column_start};
            }
            return Token{TokenKind::Identifier, ident, line_start, column_start};
        }

        if (std::isdigit(static_cast<unsigned char>(ch))) {
            std::string number;
            number += ch;
            advance();
            while (pos_ < source_.size()) {
                char c = peek();
                if (std::isdigit(static_cast<unsigned char>(c)) || c == '.') {
                    number += c;
                    advance();
                } else {
                    break;
                }
            }
            return Token{TokenKind::Number, number, line_start, column_start};
        }

        if (ch == '\'' || ch == '"') {
            char quote = ch;
            std::string literal;
            literal += quote;
            advance();
            while (pos_ < source_.size()) {
                char c = peek();
                literal += c;
                advance();
                if (c == '\\' && pos_ < source_.size()) {
                    literal += peek();
                    advance();
                    continue;
                }
                if (c == quote) {
                    break;
                }
            }
            return Token{TokenKind::String, literal, line_start, column_start};
        }

        if (isPunct(ch)) {
            std::string punct;
            punct += ch;
            advance();
            if ((ch == '<' || ch == '>') && peek() == ch) {
                punct += peek();
                advance();
            }
            return Token{TokenKind::Punct, punct, line_start, column_start};
        }

        std::string op;
        op += ch;
        advance();
        char next_ch = peek();
        if ((ch == ':' && next_ch == ':') ||
            (ch == ':' && next_ch == '=') ||
            (ch == '-' && next_ch == '>') ||
            (ch == '=' && next_ch == '>')) {
            op += next_ch;
            advance();
        }
        return Token{TokenKind::Operator, op, line_start, column_start};
    }

    void consumeWhitespaceAndComments() {
        while (pos_ < source_.size()) {
            char ch = peek();
            if (std::isspace(static_cast<unsigned char>(ch))) {
                advance();
                continue;
            }
            if (ch == '/') {
                if (peek(1) == '/') {
                    advance(); advance();
                    while (pos_ < source_.size() && peek() != '\n') {
                        advance();
                    }
                    continue;
                }
                if (peek(1) == '*') {
                    advance(); advance();
                    while (pos_ + 1 < source_.size()) {
                        char c = advance();
                        if (c == '*' && peek() == '/') {
                            advance();
                            break;
                        }
                    }
                    continue;
                }
            }
            break;
        }
    }

    bool isPunct(char ch) const {
        switch (ch) {
        case '(': case ')': case '{': case '}': case '[': case ']':
        case ',': case ';': case '<': case '>':
            return true;
        default:
            return false;
        }
    }

    char peek(int offset = 0) const {
        if (pos_ + offset >= source_.size()) {
            return '\0';
        }
        return source_[pos_ + offset];
    }

    char advance() {
        if (pos_ >= source_.size()) {
            return '\0';
        }
        char ch = source_[pos_++];
        if (ch == '\n') {
            ++line_;
            column_ = 1;
        } else {
            ++column_;
        }
        return ch;
    }

    std::string_view source_;
    std::size_t pos_ = 0;
    std::size_t line_ = 1;
    std::size_t column_ = 1;
};

} // namespace syntax

struct StructDecl {
    std::string indent;
    std::string name;
    std::string suffix;
    std::vector<std::string> body_lines;
    bool trailing_semicolon = false;
};

struct FunctionDecl {
    std::string indent;
    std::string name;
    std::string params_text;
    std::string return_text;
    bool has_explicit_return = false;
    bool is_expression = false;
    bool is_main = false;
    std::vector<std::string> body_lines; // interior lines for block bodies
    std::string expression_text;         // for expression bodies
};

struct Segment {
    enum class Kind { Text, Struct, Function };
    Kind kind = Kind::Text;
    std::string text;
    StructDecl structure;
    FunctionDecl function;
};

constexpr std::string_view whitespace_chars = " \t\f\r\n";

std::string trim(std::string_view text) {
    auto begin = text.find_first_not_of(whitespace_chars);
    if (begin == std::string_view::npos) {
        return {};
    }
    auto end = text.find_last_not_of(whitespace_chars);
    return std::string{text.substr(begin, end - begin + 1)};
}

int brace_delta(const std::string& line) {
    int delta = 0;
    bool in_string = false;
    bool in_char = false;
    bool escape = false;
    for (char ch : line) {
        if (escape) {
            escape = false;
            continue;
        }
        if (ch == '\\') {
            escape = true;
            continue;
        }
        if (!in_char && ch == '"') {
            in_string = !in_string;
            continue;
        }
        if (!in_string && ch == '\'') {
            in_char = !in_char;
            continue;
        }
        if (in_string || in_char) {
            continue;
        }
        if (ch == '{') {
            ++delta;
        } else if (ch == '}') {
            --delta;
        }
    }
    return delta;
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
    std::string qualifier;
    std::string name = name_part;
    if (last_space != std::string::npos) {
        qualifier = trim(name_part.substr(0, last_space));
        name = trim(name_part.substr(last_space + 1));
    }
    if (name.empty()) {
        name = "param";
    }

    std::string type = type_part.empty() ? "auto" : std::string{type_part};
    auto ends_with = [&](std::string const& suffix) {
        return type.size() >= suffix.size() && type.substr(type.size() - suffix.size()) == suffix;
    };
    if (qualifier == "inout" || qualifier == "out") {
        if (!ends_with("&")) {
            type += "&";
        }
    } else if (qualifier == "move" || qualifier == "forward") {
        if (!ends_with("&&")) {
            if (ends_with("&")) {
                type += "&";
            } else {
                type += "&&";
            }
        }
    } else if (qualifier == "in") {
        if (type.find('&') == std::string::npos) {
            type = "const " + type + "&";
        }
    }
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

std::optional<StructDecl> parse_struct(const std::vector<std::string>& lines, size_t& index) {
    static const std::regex struct_header(R"(^([ \t]*)([A-Za-z_]\w*)\s*:\s*struct(.*)$)");
    std::smatch match;
    if (!std::regex_match(lines[index], match, struct_header)) {
        return std::nullopt;
    }

    StructDecl decl;
    decl.indent = match[1];
    decl.name = trim(match[2].str());
    decl.suffix = match[3].str();

    int balance = brace_delta(match[3]);
    size_t i = index + 1;
    std::vector<std::string> body;
    while (i < lines.size()) {
        balance += brace_delta(lines[i]);
        auto trimmed = trim(lines[i]);
        if (balance <= 0) {
            auto closing_pos = lines[i].find('}');
            if (closing_pos != std::string::npos) {
                auto before = lines[i].substr(0, closing_pos);
                if (!trim(before).empty()) {
                    body.push_back(before);
                }
                auto after = lines[i].substr(closing_pos + 1);
                decl.trailing_semicolon = trim(after).find(';') != std::string::npos;
            }
            break;
        }
        body.push_back(lines[i]);
        ++i;
    }
    if (balance > 0) {
        return std::nullopt;
    }
    decl.body_lines = std::move(body);
    index = i;
    return decl;
}

std::optional<FunctionDecl> parse_function(const std::vector<std::string>& lines, size_t& index) {
    static const std::regex function_header(R"(^([ \t]*)([A-Za-z_]\w*)\s*:\s*\((.*)\)\s*(.*)$)");
    std::smatch match;
    if (!std::regex_match(lines[index], match, function_header)) {
        return std::nullopt;
    }

    FunctionDecl decl;
    decl.indent = match[1];
    decl.name = trim(match[2].str());
    decl.params_text = match[3].str();
    decl.is_main = decl.name == "main";

    std::string remainder = match[4].str();
    auto arrow_pos = remainder.find("->");
    std::string after_params = remainder;
    if (arrow_pos != std::string::npos) {
        auto eq_pos = remainder.find('=', arrow_pos + 2);
        if (eq_pos == std::string::npos) {
            return std::nullopt;
        }
        decl.return_text = trim(remainder.substr(arrow_pos + 2, eq_pos - (arrow_pos + 2)));
        decl.has_explicit_return = !decl.return_text.empty();
        after_params = remainder.substr(eq_pos);
    }

    auto eq_pos = after_params.find('=');
    if (eq_pos == std::string::npos) {
        return std::nullopt;
    }
    std::string after_equals = trim(after_params.substr(eq_pos + 1));

    if (!after_equals.empty() && after_equals.front() == '{') {
        decl.is_expression = false;
        int balance = brace_delta(after_equals);
        std::vector<std::string> body;
        std::string first_line = after_equals.substr(1);
        if (!trim(first_line).empty()) {
            body.push_back(first_line);
        }
        size_t i = index + 1;
        while (i < lines.size() && balance > 0) {
            balance += brace_delta(lines[i]);
            if (balance <= 0) {
                auto closing_pos = lines[i].find('}');
                if (closing_pos != std::string::npos) {
                    auto before = lines[i].substr(0, closing_pos);
                    if (!trim(before).empty()) {
                        body.push_back(before);
                    }
                }
                break;
            }
            body.push_back(lines[i]);
            ++i;
        }
        if (balance > 0) {
            return std::nullopt;
        }
        decl.body_lines = std::move(body);
        index = i;
    } else {
        decl.is_expression = true;
        decl.expression_text = trim(after_equals);
        if (decl.expression_text.empty() && index + 1 < lines.size()) {
            decl.expression_text = trim(lines[index + 1]);
            index += 1;
        }
    }
    return decl;
}

std::vector<Segment> parse_segments(const std::vector<std::string>& lines) {
    std::vector<Segment> segments;
    std::ostringstream text_buffer;

    for (size_t i = 0; i < lines.size(); ++i) {
        if (auto struct_decl = parse_struct(lines, i)) {
            if (!text_buffer.str().empty()) {
                Segment text_segment;
                text_segment.kind = Segment::Kind::Text;
                text_segment.text = text_buffer.str();
                segments.push_back(std::move(text_segment));
                text_buffer.str("");
                text_buffer.clear();
            }
            Segment s;
            s.kind = Segment::Kind::Struct;
            s.structure = std::move(*struct_decl);
            segments.push_back(std::move(s));
            ++i;
            continue;
        }

        if (auto function_decl = parse_function(lines, i)) {
            if (!text_buffer.str().empty()) {
                Segment text_segment;
                text_segment.kind = Segment::Kind::Text;
                text_segment.text = text_buffer.str();
                segments.push_back(std::move(text_segment));
                text_buffer.str("");
                text_buffer.clear();
            }
            Segment s;
            s.kind = Segment::Kind::Function;
            s.function = std::move(*function_decl);
            segments.push_back(std::move(s));
            ++i;
            continue;
        }

        text_buffer << lines[i] << '\n';
    }

    if (!text_buffer.str().empty()) {
        Segment text_segment;
        text_segment.kind = Segment::Kind::Text;
        text_segment.text = text_buffer.str();
        segments.push_back(std::move(text_segment));
    }

    return segments;
}

std::string convert_statement_line(const std::string& line) {
    auto trim_start = std::find_if_not(line.begin(), line.end(), [](unsigned char ch) { return std::isspace(ch); });
    std::string prefix(line.begin(), trim_start);
    std::string content(trim(trim_start == line.end() ? std::string_view{} : std::string_view{&*trim_start, static_cast<std::size_t>(line.end() - trim_start)}));

    if (content.empty() || content.rfind("//", 0) == 0 || content.rfind("#", 0) == 0) {
        return line;
    }

    static const std::regex for_loop_regex(R"(^for\s*\(\s*([A-Za-z_]\w*)\s*:\s*(?!:)([^=]+?)\s*=\s*([^;]+);(.*)$)");
    static const std::regex range_loop_regex(R"(^for\s*\(\s*([A-Za-z_]\w*)\s*:\s*(?!:)([^:]+?)\s*:\s*(.+)$)");
    static const std::regex function_proto_regex(R"(^([A-Za-z_]\w*)\s*:\s*(?!:)\((.*)\)\s*(?:->\s*(.+))?$)");
    static const std::regex typed_assign_regex(R"(^([A-Za-z_]\w*)\s*:\s*(?!:)([^=]+?)\s*=\s*(.+)$)");
    static const std::regex typed_decl_regex(R"(^([A-Za-z_]\w*)\s*:\s*(?!:)([^=]+?)$)");
    static const std::regex auto_assign_regex(R"(^([A-Za-z_]\w*)\s*:=\s*(.+)$)");
    static const std::regex var_assign_regex(R"(^var\s+([A-Za-z_]\w*)\s*=\s*(.+)$)");
    static const std::regex enum_class_regex(R"(^([A-Za-z_]\w*)\s*:\s*(?!:)enum\s+class\s*(.+)$)");

    std::smatch match;
    bool had_semicolon = false;
    if (!content.empty() && content.back() == ';') {
        had_semicolon = true;
        content.pop_back();
        content = trim(content);
    }

    std::string converted = content;

   if (std::regex_match(content, match, for_loop_regex)) {
        std::string var = trim(match[1].str());
        std::string type = trim(match[2].str());
        std::string init = trim(match[3].str());
        std::string rest = match[4].str();
        converted = "for (" + type + " " + var + " = " + init + ";" + rest;
    } else if (std::regex_match(content, match, range_loop_regex)) {
        std::string var = trim(match[1].str());
        std::string type = trim(match[2].str());
        std::string range = match[3].str();
        converted = "for (" + type + " " + var + " : " + range;
    } else if (std::regex_match(content, match, enum_class_regex)) {
        std::string name = trim(match[1].str());
        std::string remainder = trim(match[2].str());
        converted = "enum class " + name + " " + remainder;
    } else if (std::regex_match(content, match, function_proto_regex)) {
        std::string name = trim(match[1].str());
        std::string params = match[2].str();
        std::string return_type = match[3].matched ? trim(match[3].str()) : "";
        auto converted_params = convert_parameters(params);
        std::ostringstream sig;
        if (name == "main" && return_type == "int") {
            sig << "int " << name << "(" << converted_params << ")";
        } else {
            sig << "auto " << name << "(" << converted_params << ")";
            if (!return_type.empty() && return_type != "void") {
                sig << " -> " << return_type;
            }
        }
        converted = sig.str();
        had_semicolon = true;
    } else if (std::regex_match(content, match, typed_decl_regex)) {
        std::string name = trim(match[1].str());
        std::string type = trim(match[2].str());
        converted = type + " " + name;
        had_semicolon = true;
    } else if (std::regex_match(content, match, typed_assign_regex)) {
        std::string name = trim(match[1].str());
        std::string type = trim(match[2].str());
        std::string expr = trim(match[3].str());
        if (type == "std::istringstream") {
            converted = type + " " + name + "(" + expr + ")";
        } else {
            converted = type + " " + name + " = " + expr;
        }
    } else if (std::regex_match(content, match, auto_assign_regex)) {
        std::string name = trim(match[1].str());
        std::string expr = trim(match[2].str());
        converted = "auto " + name + " = " + expr;
    } else if (std::regex_match(content, match, var_assign_regex)) {
        std::string name = trim(match[1].str());
        std::string expr = trim(match[2].str());
        converted = "auto " + name + " = " + expr;
    }

    static const std::regex inline_auto_regex(R"(\b([A-Za-z_]\w*)\s*:=)");
    converted = std::regex_replace(converted, inline_auto_regex, "auto $1 =");

    if (had_semicolon && !converted.empty() && converted.back() != ';') {
        converted += ';';
    }

    return prefix + converted;
}

std::string default_return_type(const FunctionDecl& decl) {
    if (decl.has_explicit_return) {
        return decl.return_text;
    }
    if (decl.name == "main") {
        return "int";
    }
    return "void";
}

std::string make_function_signature(const FunctionDecl& decl) {
    auto params = convert_parameters(decl.params_text);
    auto return_type = default_return_type(decl);
    if (decl.name == "main" && return_type == "int") {
        return decl.indent + "int " + decl.name + "(" + params + ")";
    }
    return decl.indent + "auto " + decl.name + "(" + params + ") -> " + return_type;
}

std::string emit_segments(const std::vector<Segment>& segments, bool include_prototypes);

std::string emit_function(const FunctionDecl& decl) {
    std::ostringstream out;
    auto signature = make_function_signature(decl);
    auto return_type = default_return_type(decl);

    if (decl.is_expression) {
        out << signature << " {\n";
        auto statement = convert_statement_line(decl.indent + "    " + decl.expression_text);
        auto trimmed_statement = trim(statement);
        if (return_type != "void" && trimmed_statement.rfind("return", 0) != 0) {
            std::string expr = trimmed_statement;
            if (!expr.empty() && expr.back() == ';') {
                expr.pop_back();
            }
            statement = decl.indent + "    return " + expr + ";";
        } else if (!trimmed_statement.empty() && trimmed_statement.back() != ';') {
            statement += ';';
        }
        out << statement << '\n';
        if (decl.name == "main" && return_type == "int") {
            out << decl.indent << "    return 0;\n";
        }
        out << decl.indent << "}\n";
        return out.str();
    }

    out << signature << " {\n";
    for (const auto& line : decl.body_lines) {
        out << convert_statement_line(line) << '\n';
    }
    out << decl.indent << "}\n";
    return out.str();
}

std::string emit_struct(const StructDecl& decl) {
    std::ostringstream out;
    std::string suffix = decl.suffix;
    auto equals_pos = suffix.find('=');
    if (equals_pos != std::string::npos) {
        auto before = suffix.substr(0, equals_pos);
        auto after = suffix.substr(equals_pos + 1);
        suffix = before + after;
    }
    suffix = trim(suffix);
    if (!suffix.empty() && suffix.front() != ' ') {
        suffix = " " + suffix;
    }
    if (suffix.find('{') == std::string::npos) {
        suffix += " {";
    }
    out << decl.indent << "struct " << decl.name << suffix << '\n';
    if (!decl.body_lines.empty()) {
        auto inner_segments = parse_segments(decl.body_lines);
        out << emit_segments(inner_segments, false);
    }
    out << decl.indent << "}" << (decl.trailing_semicolon ? ";" : "") << '\n';
    return out.str();
}

std::string emit_segments(const std::vector<Segment>& segments, bool include_prototypes) {
    std::ostringstream out;
    std::vector<std::string> prototypes;
    if (include_prototypes) {
        prototypes.reserve(segments.size());
        for (const auto& segment : segments) {
            if (segment.kind == Segment::Kind::Function && !segment.function.is_main) {
                prototypes.push_back(make_function_signature(segment.function) + ";\n");
            }
        }

        out << "#include <bits/stdc++.h>\n\n";
    }

    bool prototypes_emitted = !include_prototypes;
    bool suppress_brace = false;
    for (const auto& segment : segments) {
        if (include_prototypes && !prototypes_emitted && !prototypes.empty() && segment.kind == Segment::Kind::Function) {
            for (const auto& proto : prototypes) {
                out << proto;
            }
            out << '\n';
            prototypes_emitted = true;
        }

        switch (segment.kind) {
        case Segment::Kind::Text: {
            std::istringstream stream(segment.text);
            std::string text_line;
            while (std::getline(stream, text_line)) {
                auto converted_line = convert_statement_line(text_line);
                auto trimmed = trim(converted_line);
                if (suppress_brace && (trimmed == "}" || trimmed == "};" || trimmed == "")) {
                    suppress_brace = false;
                    if (trimmed.empty()) {
                        continue;
                    }
                    continue;
                }
                suppress_brace = false;
                out << converted_line << '\n';
            }
            break;
        }
        case Segment::Kind::Struct:
            out << emit_struct(segment.structure);
            suppress_brace = true;
            break;
        case Segment::Kind::Function:
            out << emit_function(segment.function);
            suppress_brace = true;
            break;
        }
    }

    if (include_prototypes && !prototypes_emitted && !prototypes.empty()) {
        for (const auto& proto : prototypes) {
            out << proto;
        }
        out << '\n';
    }

    return out.str();
}

std::string transpile_forward(const std::string& input) {
    std::istringstream reader(input);
    std::vector<std::string> lines;
    std::string line;
    while (std::getline(reader, line)) {
        if (!line.empty() && line.back() == '\r') {
            line.pop_back();
        }
        lines.push_back(line);
    }

    auto segments = parse_segments(lines);
    return emit_segments(segments, true);
}

std::string transform_line_reverse(const std::string& line) {
    static const std::regex function_block_regex(R"(^([ \t]*)([A-Za-z_]\w*)\s*\(([^)]*)\)\s*(?:->\s*([^=\{]+))?\s*=\s*\{\s*$)");
    static const std::regex function_expr_regex(R"(^([ \t]*)([A-Za-z_]\w*)\s*\(([^)]*)\)\s*(?:->\s*([^=]+))?\s*=\s*(.+)\s*;\s*$)");
    static const std::regex auto_var_regex(R"(^([ \t]*)auto\s+([A-Za-z_]\w*)\s*=\s*(.+)\s*;\s*$)");
    static const std::regex typed_var_regex(R"(^([ \t]*)([^=\{\(\)]+?)\s+([A-Za-z_]\w*)\s*=\s*(.+)\s*;\s*$)");

    std::smatch match;
    if (std::regex_match(line, match, function_block_regex)) {
        const auto indent = match[1].str();
        const auto name = match[2].str();
        const auto params = match[3].str();
        auto return_type = trim(match[4].str());
        std::ostringstream builder;
        builder << indent << name << ": (" << convert_parameters_to_cpp2(params) << ")";
        if (!return_type.empty() && return_type != "void") {
            builder << " -> " << return_type;
        }
        builder << " = {";
        return builder.str();
    }
    if (std::regex_match(line, match, function_expr_regex)) {
        const auto indent = match[1].str();
        const auto name = match[2].str();
        const auto params = match[3].str();
        auto return_type = trim(match[4].str());
        auto expression = match[5].str();
        std::ostringstream builder;
        builder << indent << name << ": (" << convert_parameters_to_cpp2(params) << ")";
        if (!return_type.empty() && return_type != "void") {
            builder << " -> " << return_type;
        }
        builder << " = " << expression << ";";
        return builder.str();
    }
    if (std::regex_match(line, match, auto_var_regex)) {
        const auto indent = match[1].str();
        const auto name = match[2].str();
        auto expression = match[3].str();
        return indent + name + " := " + trim(expression) + ";";
    }
    if (std::regex_match(line, match, typed_var_regex)) {
        const auto indent = match[1].str();
        auto type = trim(match[2].str());
        const auto name = match[3].str();
        auto expression = match[4].str();
        return indent + name + ": " + type + " = " + trim(expression) + ";";
    }
    return line;
}

std::string transpile_reverse(const std::string& input) {
    std::istringstream reader(input);
    std::string line;
    std::ostringstream out;
    while (std::getline(reader, line)) {
        out << transform_line_reverse(line) << '\n';
    }
    return out.str();
}

} // namespace

std::string transpile_text(const std::string& input, TranslationMode mode) {
    if (mode == TranslationMode::Forward) {
        return transpile_forward(input);
    }
    return transpile_reverse(input);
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
