#ifndef PARSER_H
#define PARSER_H

#include "../lexer/lexer.h"
#include <string>
#include <vector>
#include <memory>
#include <cstddef>

namespace stage1 {

using lexer::Token;
using lexer::TokenType;

struct ASTNode {
    std::string type;
    std::string name;
    std::string return_type;
    std::string init;
    std::string expr;
    std::string value; // for type or literal
    std::vector<std::unique_ptr<ASTNode>> children;
    std::vector<ASTNode> fields;
    std::vector<ASTNode> params;
    std::vector<ASTNode> body;
    std::vector<std::unique_ptr<ASTNode>> declarations;
    ASTNode(const std::string& t, const std::string& n = "") : type(t), name(n) {}
};

using TranslationUnit = std::vector<std::unique_ptr<ASTNode>>;

// Parser interface - implementations should provide full parsing and emission logic
// TODO: Implement parse() and emit_cpp() in the Stage1 parser implementation.
TranslationUnit parse(const std::vector<Token>& tokens);
std::string emit_cpp(const TranslationUnit& tu);

} // namespace stage1

#endif // PARSER_H
