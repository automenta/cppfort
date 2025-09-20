#ifndef SYNTAX_TOKENIZER_H
#define SYNTAX_TOKENIZER_H

#include <cctype>
#include <optional>
#include <string>
#include <string_view>
#include <unordered_map>
#include <vector>

namespace stage0 {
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

inline const std::unordered_map<std::string, TokenKind>& keyword_map() {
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
        {"main", TokenKind::Keyword},
        {"type", TokenKind::Keyword},
        {"in", TokenKind::Keyword},
        {"inout", TokenKind::Keyword},
        {"move", TokenKind::Keyword},
        {"forward", TokenKind::Keyword},
        {"copy", TokenKind::Keyword},
        {"out", TokenKind::Keyword},
        {"unsafe", TokenKind::Keyword}
    };
    return kKeywordMap;
}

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
            if (auto it = keyword_map().find(ident); it != keyword_map().end()) {
                return Token{it->second, ident, line_start, column_start};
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
} // namespace stage0

#endif // SYNTAX_TOKENIZER_H
