# Dev Story: Implement TokenIterator Scaffold and Adapter

Status: Ready for Work

Story
As a developer,
I will implement the TokenIterator scaffold and adapter to enable downstream parser work and parity tests.

Acceptance Criteria

- `src/stage1/lexer/iterator.h` and `.cpp` implement API from `docs/iterator-api.md`.
- `src/stage1/lexer/adapter.h` and `.cpp` wrap existing `tokenize` implementation.
- Unit tests added under `src/test/lexer/` and passing locally.
- Provide a minimal example program or test that prints token sequence for a given input.

Tasks

- [ ] Implement `iterator.h` declaration.
- [ ] Implement `iterator.cpp` with lazy next/peek mechanics (initially can buffer from tokenize()).
- [ ] Implement `adapter.h/.cpp` converting vector<Token> into TokenIterator interface.
- [ ] Add unit tests and CI wiring for early verification.
- [ ] Document any deviations from `docs/iterator-api.md` with rationale.
