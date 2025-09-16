import * as vscode from 'vscode';
import { LanguageClient, ServerOptions, TransportKind, Diagnostic, DiagnosticSeverity } from 'vscode-languageclient/node';

let client: LanguageClient;

export function activate(context: vscode.ExtensionContext) {
  console.log('Cppfort REPL LSP is now active.');

  // Server options: Spawn REPL as LSP server
  const serverOptions: ServerOptions = {
    run: { 
      command: 'oo_repl',
      args: ['--lsp-server'],
      options: { cwd: vscode.workspace.rootPath }
    },
    debug: { 
      command: 'oo_repl',
      args: ['--lsp-server']
    }
  };

  // Client options
  const clientOptions = {
    documentSelector: [
      { scheme: 'file', language: 'cpp' },
      { scheme: 'file', language: 'cppfort' }
    ],
    synchronize: {
      configurationSection: 'cppfort',
      fileEvents: vscode.workspace.createFileSystemWatcher('**/*.{cpp,cpp2}')
    },
    outputChannelName: 'Cppfort REPL LSP'
  };

  client = new LanguageClient(
    'cppfortReplLsp',
    'Cppfort REPL LSP',
    clientOptions,
    serverOptions
  );

  const disposable = client.start();
  context.subscriptions.push(disposable);

  // Diagnostics provider (from REPL/RETE/orbits)
  const diagnosticCollection = vscode.languages.createDiagnosticCollection('cppfort');
  context.subscriptions.push(diagnosticCollection);

  client.onReady().then(() => {
    // Register providers
    client.onRequest('diagnostics/publish', (params: { uri: string, diagnostics: Diagnostic[] }) => {
      diagnosticCollection.set(vscode.Uri.parse(params.uri), params.diagnostics);
    });
  });

  // Commands
  context.subscriptions.push(vscode.commands.registerCommand('cppfort.repl.load', async () => {
    const editor = vscode.window.activeTextEditor;
    if (editor) {
      const uri = editor.document.uri.toString();
      const result = await client.sendRequest('repl/load', { uri });
      vscode.window.showInformationMessage(result.message || 'Loaded to REPL/AST');
    }
  }));

  context.subscriptions.push(vscode.commands.registerCommand('cppfort.repl.edit', async () => {
    const desc = await vscode.window.showInputBox({ 
      prompt: 'Edit description (e.g., "add method baz() { return 42; }")',
      placeHolder: 'structural/semantic edit'
    });
    if (desc && client.outputChannel) {
      const result = await client.sendRequest('repl/edit', { desc });
      client.outputChannel.appendLine(`Edit result: ${result.diff || 'Applied'}`);
      if (result.orbit) {
        vscode.window.showInformationMessage(`Orbit stored: ${result.orbit}`);
      }
      // Trigger diagnostics
      await client.sendRequest('diagnostics/get', { uri: vscode.window.activeTextEditor?.document.uri.toString() });
    }
  }));

  context.subscriptions.push(vscode.commands.registerCommand('cppfort.repl.query', async () => {
    const query = await vscode.window.showInputBox({ 
      prompt: 'Inference query (e.g., "infer_type x")' 
    });
    if (query) {
      const result = await client.sendRequest('repl/query', { query });
      vscode.window.showInformationMessage(`Query: ${result.result || 'No result'}`);
    }
  }));

  context.subscriptions.push(vscode.commands.registerCommand('cppfort.repl.transform', async () => {
    const rule = await vscode.window.showInputBox({ 
      prompt: 'Transform rule (e.g., "loop_to_recursion")' 
    });
    if (rule) {
      const result = await client.sendRequest('repl/transform', { rule });
      client.outputChannel.appendLine(`Transform: ${result.message || 'Applied'}`);
    }
  }));

  context.subscriptions.push(vscode.commands.registerCommand('cppfort.repl.view', async () => {
    const what = await vscode.window.showQuickPick(['ast', 'edits', 'orbits'], { placeHolder: 'View what?' });
    if (what) {
      const result = await client.sendRequest('repl/view', { what });
      vscode.window.showInformationMessage(result.view || 'View generated');
    }
  }));

  // Hover provider for orbits (stub: show OID on hover)
  const hoverDisposable = vscode.languages.registerHoverProvider(['cpp', 'cppfort'], {
    provideHover(document, position, token) {
      return client.sendRequest('hover/orbit', { uri: document.uri.toString(), position });
    }
  });
  context.subscriptions.push(hoverDisposable);
}

export function deactivate(): Thenable<void> | undefined {
  if (!client) {
    return undefined;
  }
  return client.stop();
}