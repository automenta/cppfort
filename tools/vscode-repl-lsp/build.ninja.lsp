# LSP Extension Build Rules (ninja lsp_test)
rule compile_ts
  command = cd $dir && npm run compile
  description = Compile TypeScript

rule package_vsix
  command = cd $dir && npx @vscode/vsce package
  description = Package VSIX

build tools/vscode-repl-lsp/out/extension.js: compile_ts tools/vscode-repl-lsp/tsconfig.json | tools/vscode-repl-lsp/node_modules
  dir = tools/vscode-repl-lsp
  pool = console

build tools/vscode-repl-lsp/vscode-repl-lsp-0.0.1.vsix: package_vsix tools/vscode-repl-lsp/out/extension.js
  dir = tools/vscode-repl-lsp

build lsp_test: phony tools/vscode-repl-lsp/vscode-repl-lsp-0.0.1.vsix
  description = Build LSP extension VSIX

default lsp_test
