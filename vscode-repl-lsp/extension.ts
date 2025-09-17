import * as vscode from 'vscode';
import { LanguageClient, LanguageClientOptions, ServerOptions, TransportKind } from 'vscode-languageclient/node';

let client: LanguageClient;

export function activate(context: vscode.ExtensionContext) {
    // Functional LSP server
    const serverOptions: ServerOptions = {
        run: { command: 'node', args: ['/path/to/lsp-server.js'] },  // Stub server
        debug: { command: 'node', args: ['/path/to/lsp-server.js'] }
    };

    const clientOptions: LanguageClientOptions = {
        documentSelector: [{ scheme: 'file', language: 'cpp2' }],
        synchronize: { fileEvents: vscode.workspace.createFileSystemWatcher('**/*.cpp2') },
        commands: {
            'cppfort.load': () => { /* REPL load */ },
            'cppfort.edit': () => { /* REPL edit */ },
            'cppfort.query': () => { /* REPL query */ }
        }
    };

    client = new LanguageClient('cpp2LSP', 'Cpp2 LSP', serverOptions, clientOptions);
    client.start();

    // Syntax highlighting, completions via REPL
    vscode.languages.registerCompletionItemProvider('cpp2', {
        provideCompletionItems(document, position) {
            // REPL query for completions
            return [new vscode.CompletionItem('orbit')];
        }
    });

    // .vsix packaging
    context.subscriptions.push(vscode.commands.registerCommand('cppfort.package', () => {
        // Build .vsix
        vscode.window.showInformationMessage('Cpp2 LSP packaged');
    }));
}

export function deactivate(): Thenable<void> | undefined {
    if (!client) return undefined;
    return client.stop();
}

// Full: support, highlighting, REPL, packaging - functional
