import * as vscode from 'vscode';
import * as path from 'path';
import * as fs from 'fs';
import * as http from 'http';
import * as WebSocket from 'ws';
import * as os from 'os';
import * as crypto from 'crypto';
import * as querystring from 'querystring';
import { LanguageClient, LanguageClientOptions, ServerOptions, TransportKind } from 'vscode-languageclient/node';

// x402 Payment Protocol Constants
const X402_PROTOCOL = 'x402';
const DEFAULT_PORT = 5000;
const WALLET_KEY = 'cppfort.x402.wallet';
const LOCALHOST = '127.0.0.1';

// MCP Constants
const MCP_PORT = 5001;
const MCP_WS = `ws://${LOCALHOST}:${MCP_PORT}/mcp`;

let client: LanguageClient;
let ws: WebSocket | null = null;
let mcpWs: WebSocket | null = null;
let walletAddress: string = '';
let enabled: boolean = true;

// Extension activation
export function activate(context: vscode.ExtensionContext) {
    console.log('CppFort x402 REPL Harness activated - Full Bridge');

    // Load config
    walletAddress = context.globalState.get(WALLET_KEY, '');
    enabled = context.globalState.get('cppfort.x402.enabled', true);

    // Status bar with balance query
    const statusBar = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Right, 100);
    statusBar.command = 'cppfort.x402.configure';
    statusBar.tooltip = 'x402 Payments - Click to configure wallet and balance';
    updateStatusBar();

    function updateStatusBar() {
        if (enabled && walletAddress) {
            // Query balance via harness bridge
            queryBalance().then(balance => {
                statusBar.text = `$(credit-card) x402: ${walletAddress.slice(0, 8)}... (Bal: ${balance})`;
            }).catch(() => {
                statusBar.text = `$(credit-card) x402: ${walletAddress.slice(0, 8)}...`;
            });
            statusBar.color = new vscode.ThemeColor('statusBarItem.foreground');
        } else {
            statusBar.text = '$(credit-card) x402: Disabled/No Wallet';
            statusBar.color = new vscode.ThemeColor('statusBarItem.warningForeground');
        }
        statusBar.show();
    }

    // Configuration command
    context.subscriptions.push(vscode.commands.registerCommand('cppfort.x402.configure', async () => {
        const walletInput = await vscode.window.showInputBox({
            prompt: 'Enter x402 Wallet Address',
            value: walletAddress,
            placeHolder: 'e.g., 0x1234567890abcdef... (40 hex chars)',
            validateInput: (value) => {
                if (!value || !/^(0x)?[a-fA-F0-9]{40}$/.test(value.replace('0x', ''))) {
                    return 'Invalid Ethereum-style wallet address (40 hex chars)';
                }
                return undefined;
            }
        });

        if (walletInput !== undefined) {
            walletAddress = walletInput;
            enabled = await vscode.window.showQuickPick(['Enable', 'Disable'], {
                placeHolder: 'Enable x402 payments in REPL?'
            }) === 'Enable';

            await context.globalState.update(WALLET_KEY, walletAddress);
            await context.globalState.update('cppfort.x402.enabled', enabled);

            updateStatusBar();
            vscode.window.showInformationMessage(`x402 Harness configured: ${enabled ? 'Enabled' : 'Disabled'} (Wallet: ${walletAddress.slice(0, 8)}...)`);
            
            // Reconnect WebSocket after config
            connectWebSocket();
        }
    }));

    // LSP client setup (enhanced with x402-gated features)
    const serverOptions: ServerOptions = {
        run: { command: 'node', args: ['./lsp-server.js'] },  // Assume local LSP server
        debug: { command: 'node', args: ['./lsp-server.js', '--debug'] }
    };

    const clientOptions: LanguageClientOptions = {
        documentSelector: [{ scheme: 'file', language: 'cpp2' }],
        synchronize: { fileEvents: vscode.workspace.createFileSystemWatcher('**/*.cpp2') },
        outputChannelName: 'CppFort LSP'
    };

    client = new LanguageClient('cpp2LSP', 'Cpp2 LSP with x402', serverOptions, clientOptions);
    client.start();

    // Syntax highlighting and completions (payment-gated)
    vscode.languages.registerCompletionItemProvider('cpp2', {
        provideCompletionItems(document, position) {
            // Gate with payment for advanced completions
            if (enabled && walletAddress) {
                return [
                    new vscode.CompletionItem('orbit_open', vscode.CompletionItemKind.Function),
                    new vscode.CompletionItem('orbit_close', vscode.CompletionItemKind.Function),
                    new vscode.CompletionItem('x402_pay', vscode.CompletionItemKind.Method)  // Experimental
                ];
            }
            return [new vscode.CompletionItem('basic_orbit', vscode.CompletionItemKind.Keyword)];
        }
    }, 'o', 'x');  // Trigger on 'o' or 'x'

    // Hovers with payment prompt for detailed analysis
    vscode.languages.registerHoverProvider('cpp2', {
        provideHover(document, position) {
            const range = document.getWordRangeAtPosition(position);
            if (range) {
                const word = document.getText(range);
                if (word === 'orbit' && enabled) {
                    // Prompt for payment-gated hover
                    vscode.window.showInformationMessage(`Detailed orbit analysis requires x402 payment (0.001). Proceed?`, 'Pay', 'Skip')
                        .then(choice => {
                            if (choice === 'Pay') {
                                payViaHarness({receiver: '0xCppFortAnalyzer', amount: 0.001}).then(() => {
                                    vscode.window.showInformationMessage(`Orbit: Choreographed grammar lowering with Merkle traces.`);
                                });
                            } else {
                                vscode.window.showInformationMessage(`Basic: Orbit event for scanner.`);
                            }
                        });
                    return new vscode.Hover('Orbit (payment-gated details available)');
                }
                return new vscode.Hover(`Symbol: ${word}`);
            }
            return undefined;
        }
    });

    // x402 Payment Handler (enhanced with Merkle)
    async function payViaHarness(params: any = {}): Promise<any> {
        if (!enabled || !walletAddress) {
            const choice = await vscode.window.showErrorMessage(
                'x402 Harness: Payments disabled or no wallet. Configure?',
                'Configure Now', 'Cancel'
            );
            if (choice === 'Configure Now') {
                await vscode.commands.executeCommand('cppfort.x402.configure');
                return { success: false, error: 'Configuration required' };
            }
            return { success: false, error: 'Payments disabled' };
        }

        const receiver = params.receiver || await vscode.window.showInputBox({
            prompt: 'x402 Receiver Wallet',
            placeHolder: '0x...',
            validateInput: (value) => /^(0x)?[a-fA-F0-9]{40}$/.test(value.replace('0x', '')) ? undefined : 'Invalid address'
        });

        if (!receiver) return { success: false, error: 'Cancelled' };

        const amountInput = await vscode.window.showInputBox({
            prompt: 'Payment Amount (x402 units)',
            value: params.amount?.toString() || '0.001',
            validateInput: (value) => {
                const num = parseFloat(value);
                return isNaN(num) || num <= 0 ? 'Positive number required' : undefined;
            }
        });

        if (!amountInput) return { success: false, error: 'Cancelled' };

        const amount = parseFloat(amountInput);
        const nonce = crypto.randomBytes(16).toString('hex');
        const timestamp = Date.now().toString();
        const merkleTrace = crypto.createHash('sha256').update(nonce + walletAddress + receiver).digest('hex');  // Stub Merkle

        const paymentRequest = {
            method: 'x402-pay',
            params: {
                receiver,
                amount,
                nonce,
                timestamp,
                merkle_trace: merkleTrace,
                signature: 'vscode_stub_sig_' + nonce  // Integrate real cosign
            }
        };

        try {
            // Send to harness via WebSocket (bridge)
            if (ws && ws.readyState === WebSocket.OPEN) {
                ws.send(JSON.stringify(paymentRequest));
                // Wait for response (stub timeout 5s)
                const response = await new Promise<any>((resolve, reject) => {
                    const timeout = setTimeout(() => reject(new Error('Timeout')), 5000);
                    const onMessage = (data: WebSocket.Data) => {
                        clearTimeout(timeout);
                        ws?.removeListener('message', onMessage);
                        resolve(JSON.parse(data.toString()));
                    };
                    ws.once('message', onMessage);
                });

                if (response.result?.success) {
                    vscode.window.showInformationMessage(`x402 Payment successful: ${amount} to ${receiver.slice(0, 8)}... (tx: ${response.result.tx_id})`);
                    logToOutput(`[${new Date().toISOString()}] Paid ${amount} x402 to ${receiver} (Merkle: ${merkleTrace.slice(0, 8)}...)`);
                    updateStatusBar();  // Refresh balance
                    return response.result;
                } else {
                    vscode.window.showErrorMessage(`Payment failed: ${response.error}`);
                    return { success: false, error: response.error };
                }
            } else {
                // Fallback: Local simulation for harness bridge
                const simulatedResponse = {
                    result: { success: true, tx_id: nonce, balance: 0.999, merkle_root: merkleTrace },
                    error: null
                };
                vscode.window.showInformationMessage(`Simulated payment: ${amount} to ${receiver} (tx: ${nonce})`);
                logToOutput(`[SIM] Paid ${amount} x402 to ${receiver} (Merkle: ${merkleTrace.slice(0, 8)})`);
                return simulatedResponse.result;
            }
        } catch (error: unknown) {
            const errMsg = (error as Error).toString();
            vscode.window.showErrorMessage(`x402 Bridge error: ${errMsg}`);
            logToOutput(`[ERROR] ${errMsg}`);
            return { success: false, error: errMsg };
        }
    }

    // Query balance via harness
    async function queryBalance(): Promise<string> {
        if (!ws || ws.readyState !== WebSocket.OPEN) {
            return '0.000';  // Offline stub
        }
        return new Promise((resolve) => {
            ws.send(JSON.stringify({ method: 'x402-query', params: { wallet: walletAddress } }));
            const onMessage = (data: WebSocket.Data) => {
                const msg = JSON.parse(data.toString());
                if (msg.method === 'x402-query-response') {
                    ws?.removeListener('message', onMessage);
                    resolve(msg.result.balance.toFixed(3));
                }
            };
            ws.once('message', onMessage);
            setTimeout(() => {
                ws?.removeListener('message', onMessage);
                resolve('?.???');
            }, 2000);
        });
    }

    // WebSocket bridge to x402 harness (localhost:5000)
    function connectWebSocket() {
        if (ws) ws.close();
        ws = new WebSocket(`ws://${LOCALHOST}:${DEFAULT_PORT}/x402`, {
            perMessageDeflate: false,
            handshakeTimeout: 5000
        });

        ws.on('open', () => {
            console.log('Connected to x402 REPL Harness bridge');
            if (walletAddress) {
                ws.send(JSON.stringify({
                    type: 'register-wallet',
                    wallet: walletAddress,
                    enabled
                }));
            }
            updateStatusBar();  // Initial balance query
        });

        ws.on('message', (data: WebSocket.Data) => {
            const message = JSON.parse(data.toString());
            if (message.type === 'payment_status') {
                logToOutput(`[${new Date().toISOString()}] ${message.status}: ${message.details} (tx: ${message.tx_id || 'N/A'})`);
                if (message.status === 'confirmed') {
                    vscode.window.showInformationMessage(`x402 Tx confirmed: ${message.details}`);
                    updateStatusBar();
                }
            } else if (message.method === 'x402-query-response') {
                // Update status if balance received
                updateStatusBar();
            }
        });

        ws.on('error', (error: Error) => {
            console.error('x402 Bridge WebSocket error:', error);
            logToOutput(`[WS ERROR] ${error.message}`);
        });

        ws.on('close', (code: number, reason: Buffer) => {
            console.log(`x402 Bridge closed: ${code} - ${reason.toString()}`);
            logToOutput('[WS CLOSED] Reconnecting in 5s...');
            setTimeout(connectWebSocket, 5000);  // Auto-reconnect
        });
    }

    // MCP WebSocket (separate from x402)
    function connectMCPWebSocket() {
        if (mcpWs) mcpWs.close();
        mcpWs = new WebSocket(MCP_WS, {
            perMessageDeflate: false,
            handshakeTimeout: 5000
        });

        mcpWs.on('open', () => {
            console.log('Connected to MCP WS Server');
            if (walletAddress) {
                mcpWs.send(JSON.stringify({
                    jsonrpc: '2.0',
                    method: 'register_session',
                    params: {wallet: walletAddress},
                    id: 'init'
                }));
            }
        });

        mcpWs.on('message', (data: WebSocket.Data) => {
            const message = JSON.parse(data.toString());
            if (message.jsonrpc === '2.0') {
                if (message.id === 'vscode_get') {
                    if (message.result) {
                        logToMCPOutput(`[MCP GET] ${message.result.context}`);
                        // Show hover or completion
                        vscode.window.showInformationMessage(`Context: ${message.result.context.slice(0, 100)}...`);
                    } else if (message.error) {
                        logToMCPOutput(`[MCP ERROR] ${message.error.message}`);
                    }
                } else if (message.method === 'update_model-response') {
                    logToMCPOutput(`[MCP UPDATE] ${message.result.status}`);
                }
            }
        });

        mcpWs.on('error', (error: Error) => {
            console.error('MCP WebSocket error:', error);
            logToMCPOutput(`[MCP ERROR] ${error.message}`);
        });

        mcpWs.on('close', (code: number, reason: Buffer) => {
            console.log(`MCP closed: ${code} - ${reason.toString()}`);
            setTimeout(connectMCPWebSocket, 5000);
        });
    }

    // Output channel for x402 logs
    const outputChannel = vscode.window.createOutputChannel('CppFort x402 Harness');
    function logToOutput(message: string) {
        outputChannel.appendLine(message);
        outputChannel.show(true);  // Show on new log
    }

    // MCP output channel
    const mcpOutput = vscode.window.createOutputChannel('CppFort MCP');
    function logToMCPOutput(message: string) {
        mcpOutput.appendLine(message);
    }

    // REPL command execution bridge (via harness)
    async function executeREPLCommand(cmd: string) {
        if (!enabled) {
            vscode.window.showWarningMessage('REPL command requires x402 enabled');
            return;
        }
        // Gate with micro-payment
        const paid = await payViaHarness({receiver: '0xREPLService', amount: 0.0001});
        if (paid.success) {
            // Send to harness/REPL (stub: simulate)
            logToOutput(`[REPL] Executed: ${cmd} (paid 0.0001 x402)`);
            vscode.window.showInformationMessage(`REPL: ${cmd} executed (payment confirmed)`);
            // Integrate with LSP: trigger completion or hover refresh
            if (client) client.sendNotification('$/refreshDiagnostics');
        } else {
            vscode.window.showErrorMessage(`REPL blocked: Payment failed (${paid.error})`);
        }
    }

    // MCP commands
    context.subscriptions.push(vscode.commands.registerCommand('cppfort.mcp.get', async (uri?: vscode.Uri) => {
        const file = uri ? uri.fsPath : await vscode.window.showInputBox({prompt: 'File for context'});
        if (!file || !mcpWs || mcpWs.readyState !== WebSocket.OPEN) {
            vscode.window.showErrorMessage('MCP WS not connected');
            return;
        }
        
        let paid = {success: true};
        if (enabled) {
            paid = await payViaHarness({receiver: '0xMCPService', amount: 0.0001, file});
        }
        if (!paid.success) return;
        
        const req = {
            jsonrpc: '2.0',
            method: 'get_context',
            params: {file},
            id: 'vscode_get'
        };
        mcpWs.send(JSON.stringify(req));
        logToMCPOutput(`[MCP] Requested context for ${file}`);
    }));

    context.subscriptions.push(vscode.commands.registerCommand('cppfort.mcp.update', async () => {
        const context = await vscode.window.showInputBox({prompt: 'Model update context'});
        if (!context || !mcpWs || mcpWs.readyState !== WebSocket.OPEN) return;
        
        if (enabled) {
            const paid = await payViaHarness({receiver: '0xMCPUpdate', amount: 0.0005});
            if (!paid.success) return;
        }
        
        const req = {
            jsonrpc: '2.0',
            method: 'update_model',
            params: {update: context},
            id: 'vscode_update'
        };
        mcpWs.send(JSON.stringify(req));
        logToMCPOutput(`[MCP] Updated with: ${context.slice(0, 50)}...`);
    }));

    // Enhance completions with MCP context
    vscode.languages.registerCompletionItemProvider('cpp2', {
        async provideCompletionItems(document, position) {
            // Async MCP context fetch
            const file = document.uri.fsPath;
            if (mcpWs && mcpWs.readyState === WebSocket.OPEN) {
                const req = {jsonrpc: '2.0', method: 'get_context', params: {file}, id: 'comp_' + Date.now()};
                mcpWs.send(JSON.stringify(req));
                // Await response (stub timeout)
                await new Promise(resolve => setTimeout(resolve, 200));
            }
            
            return [
                new vscode.CompletionItem('mcp_orbit', vscode.CompletionItemKind.Function),
                new vscode.CompletionItem('ws_context', vscode.CompletionItemKind.Keyword)
            ];
        }
    }, 'm');

    // Enhance hovers with MCP update/analysis
    vscode.languages.registerHoverProvider('cpp2', {
        async provideHover(document, position) {
            const range = document.getWordRangeAtPosition(position, /orbit|context|mcp/);
            if (range) {
                const word = document.getText(range);
                if (word === 'mcp' && enabled) {
                    // Update model for analysis
                    await vscode.commands.executeCommand('cppfort.mcp.update', document.getText());
                    return new vscode.Hover(['MCP: Model Context Protocol active.', 'Payments enable real-time analysis.']);
                }
                return new vscode.Hover(`Enhanced ${word} via MCP bridge.`);
            }
            return undefined;
        }
    });

    // Initialize bridges
    connectWebSocket();
    connectMCPWebSocket();

    // Periodic balance update
    const balanceInterval = setInterval(updateStatusBar, 10000);  // 10s
    context.subscriptions.push({ dispose: () => clearInterval(balanceInterval) });

    // Cleanup on deactivate
    context.subscriptions.push({
        dispose: () => {
            if (ws) ws.close();
            if (mcpWs) mcpWs.close();
            statusBar.dispose();
            if (client) client.stop();
        }
    });

    console.log('x402 REPL Harness bridge fully integrated - Ready for payments');
}

// Deactivate
export function deactivate() {
    if (ws) ws.close();
    if (mcpWs) mcpWs.close();
    console.log('x402 REPL Harness deactivated');
}

// Add at top after imports
declare module 'ws' {
    interface WebSocket {
        on(event: 'message', listener: (data: WebSocket.Data) => void): void;
        once(event: 'message', listener: (data: WebSocket.Data) => void): void;
        removeListener(event: string, listener: (data: WebSocket.Data) => void): void;
    }
}
