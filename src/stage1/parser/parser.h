#ifndef PARSER_H
#define PARSER_H

#include "../lexer/token_types.h"
#include <string>
#include <vector>
#include <cstddef>

struct ASTNode {
    std::string type;
    std::string name;
    // Add more fields as needed
};

ASTNode parse_declaration(const std::vector<TokenType>& tokens, size_t& pos);

std::vector<ASTNode> parse(const std::vector<TokenType>& tokens);

std::string emit_cpp(const std::vector<ASTNode>& ast);

#endif // PARSER_H
