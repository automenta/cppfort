#ifndef TOKEN_TYPES_H
#define TOKEN_TYPES_H

// Token types for Cpp2 lexer
enum class TokenType {
    TOK_EOF,
    TOK_MAIN,
    TOK_IDENTIFIER,
    TOK_STRING_LITERAL,
    TOK_AT_STRUCT,
    TOK_AT_VALUE,
    TOK_AT_ENUM,
    TOK_AT_REGEX,
    // Additional tokens for parser
    TOK_NAMESPACE,
    TOK_TEMPLATE,
    TOK_TYPE,
    TOK_VAR,
    TOK_LET,
    TOK_IF,
    TOK_ELSE,
    TOK_FOR,
    TOK_LBRACE,
    TOK_RBRACE,
    TOK_SEMICOLON,
    TOK_COLON,
    TOK_LPAREN,
    TOK_RPAREN
    // Add more as needed
};

#endif // TOKEN_TYPES_H
