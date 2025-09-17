"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.activate = activate;
exports.deactivate = deactivate;
const vscode = require("vscode");
const node_1 = require("vscode-languageclient/node");
const path = require("path");
const child_process = require("child_process");
let client;
function activate(context) {
    // Path to the REPL executable (assume built via ninja in parent build dir)
    const serverExecutable = context.asAbsolutePath(path.join('..', 'build', 'oo_repl'));
    const debugOptions = { execArgv: ['--nolazy', '--inspect=6009'] };
    let serverOptions = () => {
        const args = [];
        const options = { stdio: 'pipe' };
        const server = child_process.spawn(serverExecutable, args, options);
        return Promise.resolve(server);
    };
    const clientOptions = {
        documentSelector: [{ scheme: 'file', language: 'cpp2' }],
        synchronize: {
            fileEvents: vscode.workspace.createFileSystemWatcher('**/*.cpp2')
        },
        outputChannelName: 'Cppfort REPL LSP',
        progressOnInitialization: true,
        initializationOptions: {},
        errorHandler: {
            error: (_error, _message, _count) => {
                if (_count && _count > 5) {
                    return { action: node_1.ErrorAction.Shutdown };
                }
                return { action: node_1.ErrorAction.Continue };
            },
            closed: () => {
                return { action: node_1.CloseAction.DoNotRestart };
            }
        }
    };
    client = new node_1.LanguageClient('cppfortReplLsp', 'Cppfort REPL LSP', serverOptions, clientOptions);
    client.start();
    // Register commands
    const loadCommand = vscode.commands.registerCommand('cppfort.load', async () => {
        const uri = await vscode.window.showOpenDialog({
            canSelectFiles: true,
            filters: { 'Cpp2 Files': ['cpp2'] }
        });
        if (uri && uri.length > 0) {
            const document = await vscode.workspace.openTextDocument(uri[0]);
            await vscode.window.showTextDocument(document);
            // Notify LSP client to load into REPL (custom notification)
            if (client) {
                client.sendNotification('workspace/executeCommand', {
                    command: 'repl/load',
                    arguments: [uri[0].fsPath]
                });
            }
        }
    });
    const editCommand = vscode.commands.registerCommand('cppfort.edit', async () => {
        const editor = vscode.window.activeTextEditor;
        if (editor && editor.document.languageId === 'cpp2') {
            // Send edit request to REPL via LSP (placeholder for actual edit)
            if (client) {
                client.sendRequest('workspace/applyEdit', {
                    editId: 'repl-edit',
                    // REPL would return WorkspaceEdit
                }).then((edit) => {
                    vscode.workspace.applyEdit(edit);
                });
            }
            vscode.window.showInformationMessage('Edit command sent to REPL');
        }
    });
    const queryCommand = vscode.commands.registerCommand('cppfort.query', () => {
        const editor = vscode.window.activeTextEditor;
        if (editor && client) {
            // Send query (e.g., completion or hover) to REPL
            client.sendRequest('textDocument/hover', {
                textDocument: { uri: editor.document.uri.toString() },
                position: editor.selection.active
            }).then((hover) => {
                vscode.window.showInformationMessage(hover?.contents?.[0]?.value || 'No query result');
            });
        }
        vscode.window.showInformationMessage('Query sent to REPL');
    });
    context.subscriptions.push(client, loadCommand, editCommand, queryCommand);
    // Restart command for LSP
    context.subscriptions.push(vscode.commands.registerCommand('cppfort.restartLsp', () => {
        if (client) {
            client.restart();
        }
    }));
    console.log('Cppfort REPL LSP Bridge activated');
}
function deactivate() {
    if (!client) {
        return undefined;
    }
    return client.stop();
}
//# sourceMappingURL=extension.js.map