#!/usr/bin/env node

/**
 * MCP Test Client
 * Tests the MCP-LCEL Bridge Server using the Model Context Protocol
 */

const { spawn } = require('child_process');
const path = require('path');

class MCPTestClient {
  constructor() {
    this.serverProcess = null;
    this.messageId = 1;
    this.pendingRequests = new Map();
  }

  startServer() {
    return new Promise((resolve, reject) => {
      const serverPath = path.join(__dirname, 'index.js');
      this.serverProcess = spawn('node', [serverPath], {
        stdio: ['pipe', 'pipe', 'pipe'],
        cwd: __dirname
      });

      this.serverProcess.stderr.on('data', (data) => {
        console.log('SERVER STDERR:', data.toString().trim());
      });

      this.serverProcess.stdout.on('data', (data) => {
        const lines = data.toString().split('\n').filter(line => line.trim());
        for (const line of lines) {
          try {
            const message = JSON.parse(line);
            this.handleMessage(message);
          } catch (e) {
            console.log('Received non-JSON:', line);
          }
        }
      });

      this.serverProcess.on('error', (error) => {
        console.error('Server process error:', error);
        reject(error);
      });

      // Wait a bit for server to start
      setTimeout(() => {
        console.log('✓ Server started');
        resolve();
      }, 1000);
    });
  }

  sendMessage(message) {
    return new Promise((resolve, reject) => {
      const id = this.messageId++;
      const fullMessage = { jsonrpc: '2.0', id, ...message };

      this.pendingRequests.set(id, { resolve, reject, message: fullMessage });

      console.log('>>', JSON.stringify(fullMessage, null, 2));
      this.serverProcess.stdin.write(JSON.stringify(fullMessage) + '\n');

      // Timeout after 10 seconds
      setTimeout(() => {
        if (this.pendingRequests.has(id)) {
          this.pendingRequests.get(id).reject(new Error('Request timeout'));
          this.pendingRequests.delete(id);
        }
      }, 10000);
    });
  }

  handleMessage(message) {
    console.log('<<', JSON.stringify(message, null, 2));

    if (message.id && this.pendingRequests.has(message.id)) {
      const { resolve, reject } = this.pendingRequests.get(message.id);
      this.pendingRequests.delete(message.id);

      if (message.error) {
        reject(new Error(message.error.message));
      } else {
        resolve(message.result);
      }
    }
  }

  async testInitialize() {
    console.log('\n=== Testing MCP Initialize ===');
    const result = await this.sendMessage({
      method: 'initialize',
      params: {
        protocolVersion: '2024-11-05',
        capabilities: {},
        clientInfo: {
          name: 'mcp-test-client',
          version: '1.0.0'
        }
      }
    });
    console.log('✓ Initialize successful:', result);
    return result;
  }

  async testListTools() {
    console.log('\n=== Testing List Tools ===');
    const result = await this.sendMessage({
      method: 'tools/list',
      params: {}
    });
    console.log('✓ Available tools:', result.tools.map(t => t.name));
    return result.tools;
  }

  async testToolCall(toolName, args) {
    console.log(`\n=== Testing Tool: ${toolName} ===`);
    const result = await this.sendMessage({
      method: 'tools/call',
      params: {
        name: toolName,
        arguments: args
      }
    });
    console.log('✓ Tool result:', result);
    return result;
  }

  async runTests() {
    try {
      await this.startServer();
      await this.testInitialize();

      const tools = await this.testListTools();

      // Test a simple tool call
      if (tools.some(t => t.name === 'lcel_build_analysis')) {
        await this.testToolCall('lcel_build_analysis', {
          build_output: 'Test build output with some errors',
          analysis_type: 'summary'
        });
      }

      console.log('\n✓ All tests passed!');
    } catch (error) {
      console.error('\n✗ Test failed:', error.message);
    } finally {
      this.cleanup();
    }
  }

  cleanup() {
    if (this.serverProcess) {
      this.serverProcess.kill();
      console.log('✓ Server stopped');
    }
  }
}

// Run tests if this file is executed directly
if (require.main === module) {
  const client = new MCPTestClient();
  client.runTests().then(() => {
    process.exit(0);
  }).catch((error) => {
    console.error('Test suite failed:', error);
    process.exit(1);
  });
}

module.exports = MCPTestClient;

/**
 * Test LCEL Components in Node.js
 * Verifies that @langchain/core components are working properly
 */

const { RunnableParallel, RunnablePassthrough, RunnableLambda } = require('@langchain/core/runnables');
const { PromptTemplate } = require('@langchain/core/prompts');

async function testLCELComponents() {
  console.log('🧪 Testing LCEL components in Node.js...\n');

  try {
    // Test 1: Basic RunnableLambda
    console.log('1. Testing RunnableLambda...');
    const addOne = RunnableLambda.from((x) => x + 1);
    const result1 = await addOne.invoke(5);
    console.log(`   ✓ RunnableLambda: 5 + 1 = ${result1}`);

    // Test 2: RunnablePassthrough
    console.log('2. Testing RunnablePassthrough...');
    const passthrough = new RunnablePassthrough();
    const result2 = await passthrough.invoke({ message: 'hello', value: 42 });
    console.log(`   ✓ RunnablePassthrough: ${JSON.stringify(result2)}`);

    // Test 3: RunnableParallel
    console.log('3. Testing RunnableParallel...');
    const parallel = RunnableParallel.from({
      doubled: RunnableLambda.from((x) => x * 2),
      squared: RunnableLambda.from((x) => x * x),
      original: new RunnablePassthrough()
    });
    const result3 = await parallel.invoke(3);
    console.log(`   ✓ RunnableParallel: ${JSON.stringify(result3)}`);

    // Test 4: PromptTemplate
    console.log('4. Testing PromptTemplate...');
    const template = PromptTemplate.fromTemplate('Hello {name}, you are {age} years old!');
    const prompt = await template.invoke({ name: 'Alice', age: 30 });
    console.log(`   ✓ PromptTemplate: "${prompt}"`);

    console.log('\n🎉 All LCEL component tests passed!');
    console.log('✅ Pure Node.js LCEL implementation is ready');

    return { success: true };

  } catch (error) {
    console.error('❌ LCEL component test failed:', error.message);
    return { success: false, error: error.message };
  }
}

async function runTests() {
  console.log('🚀 Running LCEL component tests...\n');

  const lcelResult = await testLCELComponents();

  if (lcelResult.success) {
    console.log('\n✅ All tests passed! LCEL components are working.');
    process.exit(0);
  } else {
    console.log('\n❌ Some tests failed.');
    process.exit(1);
  }
}

if (require.main === module) {
  runTests().catch((error) => {
    console.error('Test runner failed:', error);
    process.exit(1);
  });
}