#ifndef LEXER_H
#define LEXER_H

#include "token_types.h"
#include <vector>
#include <string>
#include <cstddef>

struct Token {
    TokenType type;
    std::string value;
    std::size_t line = 0;
    std::size_t column = 0;
};

std::vector<Token> tokenize(const std::string& input);

#endif // LEXER_H
