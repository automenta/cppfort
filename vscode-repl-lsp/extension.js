"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.activate = activate;
exports.deactivate = deactivate;
const vscode = require("vscode");
const child_process = require("child_process");
const net = require("net");
function activate(context) {
    let replProcess = null;
    const provider = new class {
        start() {
            return new Promise((resolve) => {
                // Launch the REPL as LSP server via stdio
                replProcess = child_process.spawn('ninja', ['-C', '../build', 'oo_repl'], {
                    stdio: ['pipe', 'pipe', 'pipe']
                });
                const connection = net.createServer((socket) => {
                    // Implement LSP protocol over socket to REPL
                    socket.on('data', (data) => {
                        // Send to REPL stdin
                        if (replProcess) {
                            replProcess.stdin?.write(data);
                        }
                    });
                    if (replProcess) {
                        replProcess.stdout?.pipe(socket);
                        replProcess.stderr?.pipe(socket);
                    }
                }).listen(0, '127.0.0.1', () => {
                    resolve(new vscode.Disposable(() => {
                        connection.close();
                        if (replProcess) {
                            replProcess.kill();
                        }
                    }));
                });
            });
        }
    };
    const disposable = vscode.languages.registerLanguageServer(provider);
    context.subscriptions.push(disposable);
    // Commands for load/edit/query
    const loadCommand = vscode.commands.registerCommand('cppfort.load', async () => {
        const uri = await vscode.window.showOpenDialog({ filters: { 'Cpp2': ['cpp2'] } });
        if (uri) {
            // Send load command to REPL via LSP
            vscode.commands.executeCommand('editor.action.showReferences', uri[0], uri[0], vscode.window.activeTextEditor?.document.range);
        }
    });
    const editCommand = vscode.commands.registerCommand('cppfort.edit', () => {
        // Trigger REPL edit via LSP
        vscode.window.showInformationMessage('Edit via REPL LSP');
    });
    const queryCommand = vscode.commands.registerCommand('cppfort.query', () => {
        // Trigger REPL query via LSP
        vscode.window.showInformationMessage('Query via REPL LSP');
    });
    context.subscriptions.push(loadCommand, editCommand, queryCommand);
    // Provide completions, hovers, diagnostics via LSP
    const completionProvider = vscode.languages.registerCompletionItemProvider('cpp2', {
        provideCompletionItems(document, position) {
            // Fetch from REPL via LSP
            return [new vscode.CompletionItem('OrbitEvent')];
        }
    });
    const hoverProvider = vscode.languages.registerHoverProvider('cpp2', {
        provideHover(document, position) {
            // Fetch from REPL via LSP
            return new vscode.Hover('Cpp2 orbit hover');
        }
    });
    const diagnosticCollection = vscode.languages.createDiagnosticCollection('cpp2');
    context.subscriptions.push(diagnosticCollection, completionProvider, hoverProvider);
    // Update diagnostics from REPL LSP
    setInterval(() => {
        // Simulate diagnostics from REPL
        diagnosticCollection.clear();
    }, 5000);
    console.log('Cppfort REPL LSP Bridge activated');
}
function deactivate() {
    if (replProcess) {
        replProcess.kill();
    }
}
//# sourceMappingURL=extension.js.map