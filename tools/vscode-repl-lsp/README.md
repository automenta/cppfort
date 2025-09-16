# VSCode OO REPL LSP Extension

## Features
- LSP server spawning `oo_repl --lsp-server` for JSON-RPC
- Commands: repl.load (AST parse + RETE facts), repl.edit (structural OO edits + RETE), repl.query (inference), repl.transform (rewrite + RETE), repl.view (AST/Mermaid/diff/orbits)
- Completions: RETE suggestions (add virtual dtor, RAII unique_ptr, template spec)
- Hovers: Orbit context (OID123: poly vtable suggest)
- Definitions: Jump to orbit anchors via ISAM
- Diagnostics: RETE rule violations (override mismatch, raw ptr leaks)

## Setup
1. Build oo_repl: cd cppfort; ninja oo_repl
2. Install deps: cd tools/vscode-repl-lsp; npm install
3. Compile: npm run compile
4. Package: npx @vscode/vsce package → vscode-repl-lsp-0.0.1.vsix
5. Install: VSCode → Extensions → ... → Install from VSIX
6. Config: Set "repl.serverPath" to /path/to/oo_repl
7. Test: Open .cpp/.cpp2, run Cmd+Shift+P "REPL: Edit add virtual baz" → diff/orbits

## LSP Protocol Integration
- JSON-RPC over stdio to oo_repl
- Supports textDocument/didOpen for auto-load AST
- Hover/Completion/Definition via RETE/orbit queries
- Diagnostics from L3 RETE fires (e.g., "Add virtual dtor")

## Trustless: SLSA
- Extension .vsix signed with cosign
- oo_repl binary attested via SLSA4

## Next: Full IDE (rename symbols via orbits, MLIR diagnostics)
