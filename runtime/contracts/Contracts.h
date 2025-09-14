#ifndef CPPFORT_RUNTIME_CONTRACTS_CONTRACTS_H
#define CPPFORT_RUNTIME_CONTRACTS_CONTRACTS_H

#include <stdexcept>
#include <string>
#include <sstream>
#include <iostream>

// Enable or disable contracts at compile-time. Default: enabled.
#ifndef CPPFORT_ENABLE_CONTRACTS
#define CPPFORT_ENABLE_CONTRACTS 1
#endif

namespace cppfort::contracts {

struct ContractViolation : public std::logic_error {
    explicit ContractViolation(const std::string &msg) : std::logic_error(msg) {}
};

inline void report_contract_failure(const char* type, const char* expr, const char* file, int line) {
    std::ostringstream oss;
    oss << "CONTRACT FAILURE (" << type << "): `" << expr << "` at " << file << ":" << line;
    auto s = oss.str();
    // default behavior: throw
    throw ContractViolation(s);
}

} // namespace

// Macros
#if CPPFORT_ENABLE_CONTRACTS
#define PRECONDITION(expr) ((expr) ? (void)0 : cppfort::contracts::report_contract_failure("precondition", #expr, __FILE__, __LINE__))
#define POSTCONDITION(expr) ((expr) ? (void)0 : cppfort::contracts::report_contract_failure("postcondition", #expr, __FILE__, __LINE__))
#define CONTRACT_ASSERT(expr) ((expr) ? (void)0 : cppfort::contracts::report_contract_failure("assert", #expr, __FILE__, __LINE__))
#else
#define PRECONDITION(expr) ((void)0)
#define POSTCONDITION(expr) ((void)0)
#define CONTRACT_ASSERT(expr) ((void)0)
#endif

#endif
