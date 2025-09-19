#ifndef LEXER_H
#define LEXER_H

#include "token_types.h"
#include <vector>
#include <string>

std::vector<TokenType> tokenize(const std::string& input);

#endif // LEXER_H
