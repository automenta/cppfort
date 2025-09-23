#ifndef STAGE1_ADAPTER_H
#define STAGE1_ADAPTER_H

#include "iterator.h"
#include "lexer.h"  // For legacy Token and tokenize()
#include <string>
#include <optional>

class TokenIteratorAdapter {
public:
    // Construct adapter from source text - wraps legacy tokenize
    explicit TokenIteratorAdapter(const std::string &source);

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
    // Internal state: pre-tokenized legacy tokens adapted to IterToken
    std::vector<IterToken> adapted_tokens_;
    std::size_t current_pos_ = 0;
};

#endif // STAGE1_ADAPTER_H