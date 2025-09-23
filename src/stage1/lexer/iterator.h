#ifndef STAGE1_ITERATOR_H
#define STAGE1_ITERATOR_H

#include "token_types.h"
#include <string>
#include <vector>
#include <cstddef>
#include <optional>

struct TokenPosition {
    std::size_t line = 0;
    std::size_t column = 0;
};

// Iterator-local token representation (keeps iterator concerns separate from legacy lexer Token)
struct IterToken {
    TokenType type;
    std::string value;              // semantic text for identifiers/literals; empty for punctuation tokens if not needed
    TokenPosition pos;              // position of token start
    std::string leading_trivia;     // e.g., comments/whitespace before token
    std::string trailing_trivia;    // whitespace/comments after token, before next token
};

class TokenIterator {
public:
    // Construct from source text (or adaptors may supply a stream/rope)
    explicit TokenIterator(const std::string &source);

    // Inspect the next token(s) without consuming. peek(0) == next(), peek(n) looks ahead n tokens.
    std::optional<IterToken> peek(std::size_t n = 0) const;

    // Consume and return next token; returns nullopt at EOF.
    std::optional<IterToken> next();

    // Return true when at end-of-file (no more tokens)
    bool eof() const;

    // Save/restore points for backtracking (lightweight snapshot)
    std::size_t mark() const;
    void reset_to(std::size_t mark_id);

    // Position helpers
    TokenPosition position() const; // position of next token

private:
    // Internal state
    std::string source_;
    std::vector<IterToken> tokens_;
    std::size_t current_ = 0;
};

#endif // STAGE1_ITERATOR_H