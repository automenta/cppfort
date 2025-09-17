# Cppfort REPL LSP Bridge

VS Code extension for LSP integration with OO REPL agents.

## Features

- Commands: load, edit, query Cpp2 files via REPL
- Completions, hovers, diagnostics from REPL
- Language support for .cpp2 files

## Requirements

- Cppfort project with ninja build for oo_repl

## Installation

1. Clone or open in VS Code
2. Run `npm install`
3. Run `npm run compile`
4. Press F5 to test in extension development host

## Usage

- Open .cpp2 file
- Use Ctrl+Shift+P > Cppfort: Load to load file in REPL
- Use Cppfort: Edit and Query for REPL operations

## Release Notes

### 0.0.1

Initial release of LSP REPL Bridge.
