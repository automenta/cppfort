# Iterator API — Stage1 (Cpp2) Token Stream Specification

Status: Draft — Architect authored. Target: finalize and commit to PRD (`docs/prd-stage1-regression-parity.md`) for Story 1.1 acceptance.

Purpose

- Specify an idiomatic, deterministic iterator API for Stage1 token streams.
- Define invariants and examples so Dev can implement a scaffold that produces token-parity with Stage0.
- Provide test guidance and integration notes for the verification harness.

Key references

- Iterator anchor/types: [`src/stage1/lexer/lexer.h`](src/stage1/lexer/lexer.h:1)  
- Token kinds: [`src/stage1/lexer/token_types.h`](src/stage1/lexer/token_types.h:1)  
- PRD context and wiring: [`docs/prd-stage1-regression-parity.md`](docs/prd-stage1-regression-parity.md:1)  
- Verification integration guidance: [`docs/architecture.md`](docs/architecture.md:37)

Design goals

1. Deterministic: For the same input and environment, the iterator yields the same sequence of tokens (including trivia) every run.
2. Observable: Tokens expose position (line/column) and trivia so tests can assert exact sequences.
3. Minimal coupling: Iterator API is small and idiomatic C++ so existing lexer parts can adapt with thin adapters.
4. Efficient: Iteration should avoid repeated string copies where possible; provide TokenView or const string refs when practical.

API Specification (suggested C++ header)

```cpp
// Language: C++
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

struct Token {
    TokenType type;
    std::string value;      // semantic text for identifiers/literals; empty for punctuation tokens if not needed
    TokenPosition pos;
    std::string leading_trivia;  // e.g., comments/whitespace before token
    std::string trailing_trivia; // whitespace/comments after token, before next token
};

class TokenIterator {
public:
    // Construct from source text (or adaptors may supply a stream/rope)
    explicit TokenIterator(const std::string &source);

    // Inspect the next token(s) without consuming. peek(0) == next(), peek(n) looks ahead n tokens.
    std::optional<Token> peek(std::size_t n = 0) const;

    // Consume and return next token; returns nullopt at EOF.
    std::optional<Token> next();

    // Return true when at end-of-file (no more tokens)
    bool eof() const;

    // Save/restore points for backtracking (lightweight snapshot)
    std::size_t mark() const;
    void reset_to(std::size_t mark_id);

    // Position helpers
    TokenPosition position() const; // position of next token
};

#endif // STAGE1_ITERATOR_H
```

Notes:

- This interface intentionally mirrors common iterator/lexer patterns while exposing trivia and position fields required for deterministic parity tests.
- Implementation may wrap the existing `tokenize(const std::string&)` helper in [`src/stage1/lexer/lexer.h`](src/stage1/lexer/lexer.h:1) with an adapter that produces Token objects lazily.

Invariants (must hold for all tokens)

- I1: Ordering. Token sequence order must match a deterministic single-pass left-to-right scan of the input when using the same normalization parameters.
- I2: Position. token.pos (line,col) must point to the token's first character in the source.
- I3: Trivia capture. All leading trivia for a token appears in token.leading_trivia; trailing_trivia captures any immediate whitespace/comments until next token.
- I4: Token identity. For tokens representing syntactic categories, the TokenType must correspond to the canonical enum in [`src/stage1/lexer/token_types.h`](src/stage1/lexer/token_types.h:1).
- I5: EOF uniqueness. A single TOK_EOF (or empty optional) must be observable at stream end; no duplicate EOF tokens.
- I6: Determinism under pinned toolchain. Given pinned ninja/harness environment, same source must yield identical tokens and same `build/regression_results.json` deltas across runs.

Token types

- Use the canonical names from [`src/stage1/lexer/token_types.h`](src/stage1/lexer/token_types.h:1) (e.g., TOK_IDENTIFIER, TOK_LPAREN, TOK_RBRACE). Tests should assert on TokenType values, not raw strings where possible.

Example token sequences (representative)

- Input: `main() { }`  
  Expected token sequence (types):  
  `TOK_MAIN` → `TOK_LPAREN` → `TOK_RPAREN` → `TOK_LBRACE` → `TOK_RBRACE` → `TOK_EOF`

- Input: `@struct X { i32 a; }`  
  Expected token sequence (types):  
  `TOK_AT_STRUCT` → `TOK_IDENTIFIER` → `TOK_LBRACE` → `TOK_TYPE` → `TOK_IDENTIFIER` → `TOK_SEMICOLON` → `TOK_RBRACE` → `TOK_EOF`

(Concrete test vectors will be derived from the Stage0 regression inputs — use the regression harness to record canonical sequences and add them to unit tests.)

Unit test guidance

- Location: Add token-parity unit tests under `src/test/` or a new `tests/lexer/` area. Small, focused tests should assert:
  - Exact TokenType sequence for given input.
  - Position invariants (line/column) for a subset of tokens.
  - Trivia capture for tokens adjacent to comments/whitespace.
- For each Stage0 regression test used as a vector: run Stage0 -> record canonical token sequence (this is part of the "teach via regression" loop), then write a parity test asserting Stage1 iterator produces identical sequence.

Adapter strategy

- Provide a thin adapter layer:
  - Legacy helper: `std::vector<Token> tokenize(const std::string &)` found in [`src/stage1/lexer/lexer.h`](src/stage1/lexer/lexer.h:1) can be kept for batch scenarios.
  - Preferred: implement `TokenIterator` that lazily produces tokens and supports peek/backtrack for parser needs.
- Adapters for older parts: create a small file `src/stage1/lexer/adapter.h` that wraps old tokenizer into the iterator interface for incremental migration.

Integration & CI

- Instrument the verification harness (`parts/verification`) to capture token sequences produced by the iterator for selected Stage0 tests and include them in the `build/test-results/` output so QA can compare sequences deterministically.
- Ensure `verify-stage1` (ninja target) runs a subset of token-parity tests early so regressions are fast to detect.

Performance & memory

- Token.value may be a view/reference to the source buffer to avoid copies; if using std::string_view, ensure lifetime safety.
- Provide a build-time toggle to control heavy debug logging to avoid flakiness in timing-sensitive environments.

Acceptance checklist for Story 1.1

- [ ] API doc saved to `docs/iterator-api.md` (this file)
- [ ] PRD updated to reference this doc (PM/Architect to add link in `docs/prd-stage1-regression-parity.md`)
- [ ] Architect review notes appended and approved
- [ ] Minimal test vectors identified for Story 1.2 implementation

Next steps (owner assignments)

- Architect (owner): Finalize wording, merge `docs/iterator-api.md`, and add PRD link. Then approve Story 1.1.
- Dev (owner): Implement `TokenIterator` scaffold and adapter in `src/stage1/lexer/` and create tests described in Story 1.2.
- QA: Add harness checks to `parts/verification` that capture iterator outputs for gating.

Appendix — Suggested header change (for implementers)

- If adopting the iterator, consider adding a new header:
  - [`src/stage1/lexer/iterator.h`](src/stage1/lexer/lexer.h:1) (new file) implementing the class declared above, and keep `lexer.h` as a batch tokenizer facade.

Document history

- Drafted: Architect — 2025-09-23
