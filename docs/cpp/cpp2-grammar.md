# C++ ↔ Cpp2 Grammar Mappings

## Overview
This doc extracts lexer/tokenizer rules from stage0 syntax/tokenizer.h, stage1 lexer/token_types.h, mapping Cpp2 syntax to C++ equivalents for transpilation. Used for LCEL coaching to fix grammar in regressions (target: 190 tests). Cpp2 extends C++ w/ safety (safe_ptr), interp, @macros; transpiler lowers to C++20 via stage0 (basic lexer) → stage1 (Cpp2-aware) → emission.

## Token Kinds (from tokenizer.h)
Stage0 tokenizer handles basic C++/Cpp2 tokens:

- **TokenKind::End**: EOF
- **TokenKind::Identifier**: alnum/_ (e.g., Cpp2 'x' → C++ var)
- **TokenKind::Number**: digits/. (ints/floats; Cpp2 i32/f64 → C++ int/double)
- **TokenKind::String**: "..." or '...' w/ escapes (Cpp2 str → C++ std::string)
- **TokenKind::Punct**: (){}[];,<> (braces for ns/blocks)
- **TokenKind::Operator**: :,:,→,=→ (Cpp2 := → C++ =, → → C++ ->)
- **TokenKind::Keyword**: From keyword_map() – Cpp2 adds @struct/@value; lowers to C++ keywords
- **TokenKind::Directive**: #... (e.g., #include; Cpp2 RUN/CHECK → comments)

Lexer skips whitespace/comments (// /* */).

## Cpp2-Specific Tokens (from token_types.h)
Stage1 lexer extends for Cpp2:

- **TOK_EOF**: End
- **TOK_MAIN**: main fn
- **TOK_IDENTIFIER**: Vars/fns
- **TOK_STRING_LITERAL**: Strings
- **TOK_AT_STRUCT/@ENUM/@VALUE/@REGEX**: Cpp2 @macros → C++ struct/enum/type/regex
- **TOK_NAMESPACE/TEMPLATE/TYPE**: Cpp2 ns/tmpl/alias → C++ ns/template/using
- **TOK_VAR/TOK_LET**: Cpp2 var (mutable)/let (immutable) → C++ auto/int/const
- **TOK_IF/ELSE/FOR**: Control flow (Cpp2 range-for → C++ for(auto&))
- **TOK_LBRACE/RBRACE/SEMICOLON/COLON/LPAREN/RPAREN**: Punct for blocks/args

## Key Grammar Mappings (Cpp2 → C++ Transpile)
Based on tokenizer/lexer rules + stage1 parts (ast_*/emitter_*). For LCEL: Coach on these to fix regressions (e.g., var → auto, fn → lambda/auto).

### Declarations
- **Cpp2: var x: i32 = 42;** → **C++: auto x = int{42};** [TOK_VAR → auto; i32 → int; lexer ident/num]
- **Cpp2: let y: f64 = 3.14;** → **C++: constexpr auto y = double{3.14};** [TOK_LET → constexpr auto; f64 → double]
- **Cpp2: type alias T = i32;** → **C++: using T = int;** [TOK_TYPE → using]

### Functions
- **Cpp2: fn add(a: i32, b: i32) -> i32 { return a + b; }** → **C++: auto add(int a, int b) -> int { return a + b; }** [TOK_FN → auto; params → int; → → ->; lexer punct/ops]
- Calls: Cpp2 add(1,2) → C++ add(1,2) [TOK_IDENTIFIER/LPAREN/RPAREN]

### Namespaces
- **Cpp2: namespace ns { fn g() {} } ns::g();** → **C++: namespace ns { auto g() {} } ns::g();** [TOK_NAMESPACE → namespace; :: → ::; lexer ident/punct]

### Safety/Lifetime
- **Cpp2: var p: safe_ptr[i32] = nullptr; *p=42;** → **Error: lifetime violation** [TOK_SAFE_PTR → unique_ptr/check; EXPECTED-ERROR on null/deref; transpiler rejects]
- Valid: safe_ptr<int> p = make_safe_ptr(42); [lowers to unique_ptr w/ bounds checks]

### Interpolation
- **Cpp2: print("Hello {name}! x={x}");** → **C++: std::format("Hello {}! x={}", name, x);** [TOK_STRING_LITERAL w/ {} → std::format; lexer str/ident]

### Control Flow
- **Cpp2: for var i in 0..10 { }** → **C++: for(auto i : std::views::iota(0,10)) { }** [TOK_FOR/TOK_IN → range-for; .. → iota view]
- **Cpp2: if (cond) { } else { }** → **C++: if(cond) {} else {}** [TOK_IF/ELSE → if/else]

### @Macros/Directives
- **Cpp2: @struct Point { x: i32; }** → **C++: struct Point { int x; };** [TOK_AT_STRUCT → struct; lexer @/ident]
- Directives (#RUN/%cpp2c) → comments/preprocessor in emission.

## Lexer Rules (from tokenizer.h impl)
- Ident: alpha/_/@ + alnum/_:/.
- Num: digits + optional .
- Str: "..." w/ \escapes
- Punct: (){}[];,<> (multi-char like << >>)
- Op: :,:,→,=→ (2-char like := → =)
- Comments: // /* */ skipped
- Directives: #line...\n → TOK_Directive

For full grammar: See stage1/parts (lexer_*/parser_*/ast_*/emitter_*). LCEL coach: Use these mappings to fix test-n regressions (e.g., add TOK_FN handling in parser_stmt).