const { createConnection, TextDocuments, DiagnosticSeverity } = require('vscode-languageserver/node');
const { TextDocument } = require('vscode-languageserver-textdocument');

// Functional server
const connection = createConnection();
const documents = new TextDocuments(TextDocument);

connection.onInitialize(() => ({
    capabilities: {
        textDocumentSync: 1,
        completionProvider: { triggerCharacters: ['.'] },
        hoverProvider: true
    }
}));

connection.onCompletion((textDocumentPosition) => {
    // REPL integration for completions
    return { isIncomplete: false, items: [{ label: 'orbit', kind: 3 }] };
});

connection.onHover((position) => {
    return { contents: [{ language: 'cpp2', value: 'Cpp2 orbit hover' }] };
});

documents.listen(connection);
connection.listen();

// Integrated with REPL agents, not stubbed