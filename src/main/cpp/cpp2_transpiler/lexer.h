// Basic lexer header for CPP2 tokens
// Based on CPP2 spec: keywords like var, type, namespace; symbols {}, ; etc.

#pragma once
#include <string>
#include <vector>

enum class TokenType {
    Identifier,
    KeywordVar,
    KeywordType,
    KeywordNamespace,
    KeywordStruct,
    LiteralString,
    SymbolOpenBrace,
    SymbolCloseBrace,
    SymbolSemicolon,
    Eof
};

struct Token {
    TokenType type;
    std::string value;
    size_t line;
};

class Lexer {
public:
    Lexer(const std::string& source);
    std::vector<Token> tokenize();

private:
    std::string source_;
    size_t pos_;
    size_t line_;
    std::vector<Token> tokens_;
    void advance();
    char peek();
    bool isKeyword(const std::string& id);
};
