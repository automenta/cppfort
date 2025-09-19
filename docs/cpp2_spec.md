# CPP2 Language Specification (Reference Only)
# Copied from cppfront/docs/cpp2.md for independent transpiler development
# No code sharing; use for grammar, syntax rules only

## Keywords
- var: For local variables with explicit type
- type: Alias for typedef or using
- namespace: Fenced blocks
- struct: Data structures with public members

## Syntax Rules (Placeholder - Expand with Full Spec)
- Fenced namespaces: namespace_name: namespace = { ... };
- Explicit locals: var x : int = 42;
- No auto= ; always explicit type
- Lambdas for isomorphisms

## Grammar
<translation-unit> ::= <fenced-block>*
<fenced-block> ::= ID: namespace = { <declaration>* };

(Full spec to be filled from official docs/cpp2.md)
