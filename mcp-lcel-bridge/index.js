#!/usr/bin/env node

/**
 * MCP-LCEL Bridge Server
 * Node.js MCP server that exposes LCEL (LangChain Expression Language) capabilities
 * through the Model Context Protocol.
 */

const { Server } = require('@modelcontextprotocol/sdk/server/index.js');
const { StdioServerTransport } = require('@modelcontextprotocol/sdk/server/stdio.js');
const { CallToolRequestSchema, ListToolsRequestSchema } = require('@modelcontextprotocol/sdk/types.js');
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');

class MCPLCELBridgeServer {
  constructor() {
    this.server = new Server(
      {
        name: 'mcp-lcel-bridge',
        version: '1.0.0',
      },
      {
        capabilities: {
          tools: {},
        },
      }
    );

    this.setupHandlers();
  }

  setupHandlers() {
    // List available tools
    this.server.setRequestHandler(ListToolsRequestSchema, async () => {
      return {
        tools: [
          {
            name: 'lcel_build_analysis',
            description: 'Run build analysis with LCEL-powered analysis using Python scripts',
            inputSchema: {
              type: 'object',
              properties: {
                build_output: {
                  type: 'string',
                  description: 'Build output or error messages to analyze'
                },
                analysis_type: {
                  type: 'string',
                  enum: ['summary', 'debug', 'improvement'],
                  description: 'Type of analysis to perform'
                }
              },
              required: ['build_output']
            }
          },
          {
            name: 'lcel_grammar_improvement',
            description: 'Generate grammar improvement recommendations using LCEL analysis',
            inputSchema: {
              type: 'object',
              properties: {
                grammar_errors: {
                  type: 'string',
                  description: 'Grammar parsing errors or issues'
                },
                context: {
                  type: 'string',
                  description: 'Additional context about the grammar or parsing'
                }
              },
              required: ['grammar_errors']
            }
          },
          {
            name: 'lcel_parser_analysis',
            description: 'Analyze parser behavior and grammar patterns using LCEL',
            inputSchema: {
              type: 'object',
              properties: {
                parser_output: {
                  type: 'string',
                  description: 'Parser output, logs, or behavior to analyze'
                },
                focus_area: {
                  type: 'string',
                  enum: ['performance', 'correctness', 'patterns'],
                  description: 'What aspect of parser behavior to focus on'
                }
              },
              required: ['parser_output']
            }
          },
          {
            name: 'lcel_diverse_quota_analysis',
            description: 'Multi-provider analysis with quota management using diverse LLM providers',
            inputSchema: {
              type: 'object',
              properties: {
                content: {
                  type: 'string',
                  description: 'Content to analyze across multiple providers'
                },
                analysis_type: {
                  type: 'string',
                  enum: ['summary', 'critique', 'improvement', 'debug'],
                  description: 'Type of analysis to perform'
                },
                providers: {
                  type: 'array',
                  items: { type: 'string' },
                  description: 'List of providers to use (optional, uses available ones)'
                }
              },
              required: ['content', 'analysis_type']
            }
          },
          {
            name: 'run_build_iterator',
            description: 'Execute the MCP build iterator for regression testing',
            inputSchema: {
              type: 'object',
              properties: {
                iterator_type: {
                  type: 'string',
                  enum: ['basic', 'enhanced', 'marathon', 'smart'],
                  description: 'Type of build iterator to run'
                },
                test_filter: {
                  type: 'string',
                  description: 'Optional filter for specific tests'
                }
              },
              required: ['iterator_type']
            }
          },
          {
            name: 'shell_run_command',
            description: 'Execute arbitrary shell commands in the project directory',
            inputSchema: {
              type: 'object',
              properties: {
                command: {
                  type: 'string',
                  description: 'Shell command to execute'
                },
                cwd: {
                  type: 'string',
                  description: 'Working directory (optional, defaults to project root)'
                },
                timeout: {
                  type: 'number',
                  description: 'Command timeout in seconds (optional, default 30)'
                }
              },
              required: ['command']
            }
          },
          {
            name: 'shell_run_build',
            description: 'Execute ninja build targets for the C++ project',
            inputSchema: {
              type: 'object',
              properties: {
                target: {
                  type: 'string',
                  description: 'Ninja build target (e.g., "full_build", "sandbox")'
                },
                clean_first: {
                  type: 'boolean',
                  description: 'Whether to run ninja -t clean first'
                }
              },
              required: ['target']
            }
          },
          {
            name: 'shell_run_tests',
            description: 'Execute test scripts and validation commands',
            inputSchema: {
              type: 'object',
              properties: {
                test_type: {
                  type: 'string',
                  enum: ['regression', 'ci', 'quick', 'custom'],
                  description: 'Type of test to run'
                },
                script_name: {
                  type: 'string',
                  description: 'Custom script name (for custom test_type)'
                },
                args: {
                  type: 'array',
                  items: { type: 'string' },
                  description: 'Additional arguments for the test script'
                }
              },
              required: ['test_type']
            }
          },
          {
            name: 'shell_file_operations',
            description: 'Perform basic file operations (read, write, list, check)',
            inputSchema: {
              type: 'object',
              properties: {
                operation: {
                  type: 'string',
                  enum: ['read', 'write', 'list', 'exists', 'grep'],
                  description: 'File operation to perform'
                },
                path: {
                  type: 'string',
                  description: 'File or directory path'
                },
                content: {
                  type: 'string',
                  description: 'Content to write (for write operation)'
                },
                pattern: {
                  type: 'string',
                  description: 'Search pattern (for grep operation)'
                }
              },
              required: ['operation', 'path']
            }
          },
          {
            name: 'shell_git_operations',
            description: 'Execute git commands for version control',
            inputSchema: {
              type: 'object',
              properties: {
                operation: {
                  type: 'string',
                  enum: ['status', 'diff', 'log', 'commit', 'push', 'pull'],
                  description: 'Git operation to perform'
                },
                message: {
                  type: 'string',
                  description: 'Commit message (for commit operation)'
                },
                files: {
                  type: 'array',
                  items: { type: 'string' },
                  description: 'Files to commit (for commit operation)'
                }
              },
              required: ['operation']
            }
          },
          {
            name: 'guided_regression_debug',
            description: 'MCP-guided regression test debugging with turn-taking between regression and LLVM phases',
            inputSchema: {
              type: 'object',
              properties: {
                test_filter: {
                  type: 'string',
                  description: 'Filter for specific regression tests to debug'
                },
                max_iterations: {
                  type: 'number',
                  description: 'Maximum debugging iterations (default 10)',
                  default: 10
                },
                debug_mode: {
                  type: 'string',
                  enum: ['full', 'llvm_only', 'regression_only'],
                  description: 'Debug mode - full turn-taking, LLVM only, or regression only',
                  default: 'full'
                },
                analysis_depth: {
                  type: 'string',
                  enum: ['basic', 'detailed', 'comprehensive'],
                  description: 'Depth of analysis for each phase',
                  default: 'detailed'
                }
              },
              required: []
            }
          },
          {
            name: 'lcel_regression_loop',
            description: 'Tight LCEL locked loop for regression tests: run tests, analyze with LCEL, generate/apply fixes, re-test until convergence',
            inputSchema: {
              type: 'object',
              properties: {
                test_filter: {
                  type: 'string',
                  description: 'Filter for specific regression tests (optional)'
                },
                max_iterations: {
                  type: 'number',
                  description: 'Maximum loop iterations (default 10)',
                  default: 10
                },
                analysis_depth: {
                  type: 'string',
                  enum: ['basic', 'detailed', 'comprehensive'],
                  description: 'Depth of LCEL analysis (default detailed)',
                  default: 'detailed'
                }
              },
              required: []
            }
          }
          ,
          {
            name: 'run_mcp_iterator',
            description: 'Run the Python MCP-LCEL iterator (single cycle or analyze a log file)',
            inputSchema: {
              type: 'object',
              properties: {
                mode: {
                  type: 'string',
                  enum: ['cycle', 'log'],
                  description: '"cycle" runs one MCP agenda; "log" analyzes a logfile'
                },
                logfile: {
                  type: 'string',
                  description: 'Path to a logfile to analyze (required when mode=log)'
                }
              },
              required: ['mode']
            }
          }
        ]
      };
    });

    // Handle tool calls
    this.server.setRequestHandler(CallToolRequestSchema, async (request) => {
      const { name, arguments: args } = request.params;

      try {
        switch (name) {
          case 'lcel_build_analysis':
            return await this.handleLCELBuildAnalysis(args);
          case 'lcel_grammar_improvement':
            return await this.handleLCELGrammarImprovement(args);
          case 'lcel_parser_analysis':
            return await this.handleLCELParserAnalysis(args);
          case 'lcel_diverse_quota_analysis':
            return await this.handleLCELDiverseQuotaAnalysis(args);
          case 'run_build_iterator':
            return await this.handleRunBuildIterator(args);
          case 'shell_run_command':
            return await this.handleShellRunCommand(args);
          case 'shell_run_build':
            return await this.handleShellRunBuild(args);
          case 'shell_run_tests':
            return await this.handleShellRunTests(args);
          case 'shell_file_operations':
            return await this.handleShellFileOperations(args);
          case 'shell_git_operations':
            return await this.handleShellGitOperations(args);
          case 'guided_regression_debug':
            return await this.handleGuidedRegressionDebug(args);
          case 'lcel_regression_loop':
            return await this.handleLCELRegressionLoop(args);
          default:
            throw new Error(`Unknown tool: ${name}`);
        }
      } catch (error) {
        return {
          content: [
            {
              type: 'text',
              text: `Error executing ${name}: ${error.message}`
            }
          ],
          isError: true
        };
      }
    });
  }

  async runPythonScript(scriptName, args = []) {
    return new Promise((resolve, reject) => {
      const scriptPath = path.join(__dirname, '..', `${scriptName}.py`);
      const pythonProcess = spawn('python3', [scriptPath, ...args], {
        cwd: path.join(__dirname, '..'),
        stdio: ['pipe', 'pipe', 'pipe']
      });

      let stdout = '';
      let stderr = '';

      pythonProcess.stdout.on('data', (data) => {
        stdout += data.toString();
      });

      pythonProcess.stderr.on('data', (data) => {
        stderr += data.toString();
      });

      pythonProcess.on('close', (code) => {
        if (code === 0) {
          resolve({ stdout, stderr });
        } else {
          reject(new Error(`Python script failed with code ${code}: ${stderr}`));
        }
      });

      pythonProcess.on('error', (error) => {
        reject(new Error(`Failed to start Python script: ${error.message}`));
      });
    });
  }

  async handleLCELBuildAnalysis(args) {
    const { build_output, analysis_type = 'summary' } = args;

    try {
      // Use the LCEL MCP build harness
      const result = await this.runPythonScript('lcel_mcp_build_harness', [
        'analyze',
        analysis_type,
        build_output
      ]);

      return {
        content: [
          {
            type: 'text',
            text: `LCEL Build Analysis (${analysis_type}):\n\n${result.stdout}`
          }
        ]
      };
    } catch (error) {
      return {
        content: [
          {
            type: 'text',
            text: `LCEL Build Analysis failed: ${error.message}`
          }
        ],
        isError: true
      };
    }
  }

  async handleLCELGrammarImprovement(args) {
    const { grammar_errors, context = '' } = args;

    try {
      const result = await this.runPythonScript('quick_grammar_fix', [
        grammar_errors,
        context
      ]);

      return {
        content: [
          {
            type: 'text',
            text: `Grammar Improvement Recommendations:\n\n${result.stdout}`
          }
        ]
      };
    } catch (error) {
      return {
        content: [
          {
            type: 'text',
            text: `Grammar improvement analysis failed: ${error.message}`
          }
        ],
        isError: true
      };
    }
  }

  async handleLCELParserAnalysis(args) {
    const { parser_output, focus_area = 'performance' } = args;

    try {
      const result = await this.runPythonScript('lcel_mcp_parser_analyzer', [
        focus_area,
        parser_output
      ]);

      return {
        content: [
          {
            type: 'text',
            text: `Parser Analysis (${focus_area}):\n\n${result.stdout}`
          }
        ]
      };
    } catch (error) {
      return {
        content: [
          {
            type: 'text',
            text: `Parser analysis failed: ${error.message}`
          }
        ],
        isError: true
      };
    }
  }

  async handleLCELDiverseQuotaAnalysis(args) {
    const { content, analysis_type, providers = [] } = args;

    try {
      const providerArgs = providers.length > 0 ? providers : ['auto'];
      const result = await this.runPythonScript('lcel_mcp_build_harness_diverse', [
        'analyze',
        analysis_type,
        content,
        ...providerArgs
      ]);

      return {
        content: [
          {
            type: 'text',
            text: `Diverse Provider Analysis (${analysis_type}):\n\n${result.stdout}`
          }
        ]
      };
    } catch (error) {
      return {
        content: [
          {
            type: 'text',
            text: `Diverse quota analysis failed: ${error.message}`
          }
        ],
        isError: true
      };
    }
  }

  async handleRunBuildIterator(args) {
    const { iterator_type, test_filter = '' } = args;

    try {
      let scriptName;
      switch (iterator_type) {
        case 'basic':
          scriptName = 'build_mcp_iterator';
          break;
        case 'enhanced':
          scriptName = 'enhanced_mcp_iterator';
          break;
        case 'marathon':
          scriptName = 'mcp_marathon_demo';
          break;
        case 'smart':
          scriptName = 'smart_mcp_iterator';
          break;
        default:
          throw new Error(`Unknown iterator type: ${iterator_type}`);
      }

      const scriptArgs = test_filter ? [test_filter] : [];
      const result = await this.runPythonScript(scriptName, scriptArgs);

      return {
        content: [
          {
            type: 'text',
            text: `Build Iterator Results (${iterator_type}):\n\n${result.stdout}`
          }
        ]
      };
    } catch (error) {
      return {
        content: [
          {
            type: 'text',
            text: `Build iterator failed: ${error.message}`
          }
        ],
        isError: true
      };
    }
  }

  async runShellCommand(command, options = {}) {
    const { cwd = path.join(__dirname, '..'), timeout = 30000 } = options;

    return new Promise((resolve, reject) => {
      const shellProcess = spawn('bash', ['-c', command], {
        cwd,
        stdio: ['pipe', 'pipe', 'pipe'],
        env: { ...process.env, PATH: process.env.PATH }
      });

      let stdout = '';
      let stderr = '';

      const timeoutId = setTimeout(() => {
        shellProcess.kill();
        reject(new Error(`Command timed out after ${timeout}ms: ${command}`));
      }, timeout);

      shellProcess.stdout.on('data', (data) => {
        stdout += data.toString();
      });

      shellProcess.stderr.on('data', (data) => {
        stderr += data.toString();
      });

      shellProcess.on('close', (code) => {
        clearTimeout(timeoutId);
        if (code === 0) {
          resolve({ stdout, stderr, code });
        } else {
          reject(new Error(`Command failed with code ${code}: ${stderr || stdout}`));
        }
      });

      shellProcess.on('error', (error) => {
        clearTimeout(timeoutId);
        reject(new Error(`Failed to execute command: ${error.message}`));
      });
    });
  }

  async handleShellRunCommand(args) {
    const { command, cwd, timeout } = args;

    try {
      const result = await this.runShellCommand(command, { cwd, timeout });

      return {
        content: [
          {
            type: 'text',
            text: `Command executed successfully:\n\nCommand: ${command}\nExit Code: ${result.code}\n\nOutput:\n${result.stdout}${result.stderr ? `\nStderr:\n${result.stderr}` : ''}`
          }
        ]
      };
    } catch (error) {
      return {
        content: [
          {
            type: 'text',
            text: `Shell command failed: ${error.message}`
          }
        ],
        isError: true
      };
    }
  }

  async handleShellRunBuild(args) {
    const { target, clean_first = false } = args;

    try {
      let commands = [];
      if (clean_first) {
        commands.push('ninja -t clean');
      }
      commands.push(`ninja -C build ${target}`);

      const fullCommand = commands.join(' && ');
      const result = await this.runShellCommand(fullCommand);

      return {
        content: [
          {
            type: 'text',
            text: `Build target '${target}' ${clean_first ? '(with clean) ' : ''}executed successfully:\n\n${result.stdout}${result.stderr ? `\nStderr:\n${result.stderr}` : ''}`
          }
        ]
      };
    } catch (error) {
      return {
        content: [
          {
            type: 'text',
            text: `Build failed: ${error.message}`
          }
        ],
        isError: true
      };
    }
  }

  async handleShellRunTests(args) {
    const { test_type, script_name, args: scriptArgs = [] } = args;

    try {
      let command;
      switch (test_type) {
        case 'regression':
          command = './scripts/ci_test_harness.sh full';
          break;
        case 'ci':
          command = './scripts/ci_test_harness.sh ci';
          break;
        case 'quick':
          command = './scripts/ci_test_harness.sh quick';
          break;
        case 'custom':
          if (!script_name) {
            throw new Error('script_name required for custom test_type');
          }
          command = `./scripts/${script_name}.sh ${scriptArgs.join(' ')}`;
          break;
        default:
          throw new Error(`Unknown test type: ${test_type}`);
      }

      const result = await this.runShellCommand(command);

      return {
        content: [
          {
            type: 'text',
            text: `Test execution (${test_type}) completed:\n\n${result.stdout}${result.stderr ? `\nStderr:\n${result.stderr}` : ''}`
          }
        ]
      };
    } catch (error) {
      return {
        content: [
          {
            type: 'text',
            text: `Test execution failed: ${error.message}`
          }
        ],
        isError: true
      };
    }
  }

  async handleShellFileOperations(args) {
    const { operation, path: filePath, content, pattern } = args;

    try {
      let result;
      switch (operation) {
        case 'read':
          if (!fs.existsSync(filePath)) {
            throw new Error(`File does not exist: ${filePath}`);
          }
          result = fs.readFileSync(filePath, 'utf8');
          break;

        case 'write':
          if (!content) {
            throw new Error('Content required for write operation');
          }
          fs.writeFileSync(filePath, content);
          result = `File written successfully: ${filePath}`;
          break;

        case 'list':
          const stats = fs.statSync(filePath);
          if (stats.isDirectory()) {
            const items = fs.readdirSync(filePath);
            result = `Directory contents of ${filePath}:\n${items.join('\n')}`;
          } else {
            result = `${filePath} is a file`;
          }
          break;

        case 'exists':
          const exists = fs.existsSync(filePath);
          result = `File/Directory ${filePath} ${exists ? 'exists' : 'does not exist'}`;
          break;

        case 'grep':
          if (!pattern) {
            throw new Error('Pattern required for grep operation');
          }
          if (!fs.existsSync(filePath)) {
            throw new Error(`File does not exist: ${filePath}`);
          }
          const fileContent = fs.readFileSync(filePath, 'utf8');
          const lines = fileContent.split('\n');
          const matches = lines
            .map((line, index) => ({ line: index + 1, content: line }))
            .filter(item => item.content.includes(pattern));
          result = `Grep results for "${pattern}" in ${filePath}:\n${
            matches.map(m => `Line ${m.line}: ${m.content}`).join('\n')
          }`;
          break;

        default:
          throw new Error(`Unknown file operation: ${operation}`);
      }

      return {
        content: [
          {
            type: 'text',
            text: `File operation result:\n\n${result}`
          }
        ]
      };
    } catch (error) {
      return {
        content: [
          {
            type: 'text',
            text: `File operation failed: ${error.message}`
          }
        ],
        isError: true
      };
    }
  }

  async handleShellGitOperations(args) {
    const { operation, message, files = [] } = args;

    try {
      let command;
      switch (operation) {
        case 'status':
          command = 'git status --porcelain';
          break;
        case 'diff':
          command = 'git diff';
          break;
        case 'log':
          command = 'git log --oneline -10';
          break;
        case 'commit':
          if (!message) {
            throw new Error('Commit message required');
          }
          if (files.length > 0) {
            command = `git add ${files.join(' ')} && git commit -m "${message}"`;
          } else {
            command = `git commit -a -m "${message}"`;
          }
          break;
        case 'push':
          command = 'git push';
          break;
        case 'pull':
          command = 'git pull';
          break;
        default:
          throw new Error(`Unknown git operation: ${operation}`);
      }

      const result = await this.runShellCommand(command);

      return {
        content: [
          {
            type: 'text',
            text: `Git operation (${operation}) completed:\n\n${result.stdout}${result.stderr ? `\nStderr:\n${result.stderr}` : ''}`
          }
        ]
      };
    } catch (error) {
      return {
        content: [
          {
            type: 'text',
            text: `Git operation failed: ${error.message}`
          }
        ],
        isError: true
      };
    }
  }

  async handleGuidedRegressionDebug(args) {
    const {
      test_filter = '',
      max_iterations = 10,
      debug_mode = 'full',
      analysis_depth = 'detailed'
    } = args;

    try {
      let debugSession = {
        iteration: 0,
        phase: 'initialization',
        regression_results: null,
        llvm_analysis: null,
        fixes_applied: [],
        turn_history: []
      };

      let output = `🧪 Starting MCP-Guided Regression Debug Session\n`;
      output += `Mode: ${debug_mode} | Max Iterations: ${max_iterations} | Analysis: ${analysis_depth}\n\n`;

      // Phase 1: Initial Regression Test Run
      output += `📊 Phase 1: Initial Regression Testing\n`;
      debugSession.phase = 'regression_initial';
      debugSession.turn_history.push({ phase: 'regression_initial', timestamp: new Date().toISOString() });

      const regressionResult = await this.runShellCommand(
        `./scripts/ci_test_harness.sh ${test_filter ? `filter ${test_filter}` : 'full'}`
      );

      debugSession.regression_results = {
        stdout: regressionResult.stdout,
        stderr: regressionResult.stderr,
        code: regressionResult.code
      };

      output += `Regression Test Results (Exit Code: ${regressionResult.code}):\n`;
      output += `${regressionResult.stdout}\n`;
      if (regressionResult.stderr) {
        output += `Stderr:\n${regressionResult.stderr}\n`;
      }

      // Parse regression results for failures
      const failures = this.parseRegressionFailures(regressionResult.stdout);
      debugSession.failures = failures;

      if (failures.length === 0) {
        output += `✅ No regression failures found. All tests passed!\n`;
        return {
          content: [{ type: 'text', text: output }]
        };
      }

      output += `❌ Found ${failures.length} regression failure(s)\n\n`;

      // Main debugging loop with turn-taking
      for (let i = 0; i < max_iterations; i++) {
        debugSession.iteration = i + 1;
        output += `🔄 Iteration ${debugSession.iteration}/${max_iterations}\n`;

        // Regression Analysis Turn
        if (debug_mode === 'full' || debug_mode === 'regression_only') {
          output += `📈 Regression Analysis Turn:\n`;
          debugSession.phase = 'regression_analysis';
          debugSession.turn_history.push({ phase: 'regression_analysis', iteration: i + 1, timestamp: new Date().toISOString() });

          const regressionAnalysis = await this.analyzeRegressionFailures(failures, analysis_depth);
          debugSession.regression_analysis = regressionAnalysis;
          output += `${regressionAnalysis}\n\n`;
        }

        // LLVM Analysis Turn (separate from regression)
        if (debug_mode === 'full' || debug_mode === 'llvm_only') {
          output += `🔧 LLVM Analysis Turn:\n`;
          debugSession.phase = 'llvm_analysis';
          debugSession.turn_history.push({ phase: 'llvm_analysis', iteration: i + 1, timestamp: new Date().toISOString() });

          const llvmAnalysis = await this.analyzeLLVMFailures(failures, analysis_depth);
          debugSession.llvm_analysis = llvmAnalysis;
          output += `${llvmAnalysis}\n\n`;
        }

        // Generate Fix Recommendations
        output += `💡 Fix Recommendations:\n`;
        debugSession.phase = 'fix_generation';
        debugSession.turn_history.push({ phase: 'fix_generation', iteration: i + 1, timestamp: new Date().toISOString() });

        const fixRecommendations = await this.generateFixRecommendations(failures, debugSession, analysis_depth);
        output += `${fixRecommendations}\n\n`;

        // Apply Fixes (if in automated mode)
        if (analysis_depth === 'comprehensive') {
          output += `🔧 Applying Automated Fixes:\n`;
          const appliedFixes = await this.applyAutomatedFixes(fixRecommendations);
          debugSession.fixes_applied.push(...appliedFixes);
          output += `Applied ${appliedFixes.length} fix(es)\n\n`;
        }

        // Re-test after fixes
        output += `🔄 Re-testing After Fixes:\n`;
        debugSession.phase = 'retest';
        debugSession.turn_history.push({ phase: 'retest', iteration: i + 1, timestamp: new Date().toISOString() });

        const retestResult = await this.runShellCommand(
          `./scripts/ci_test_harness.sh ${test_filter ? `filter ${test_filter}` : 'quick'}`
        );

        const remainingFailures = this.parseRegressionFailures(retestResult.stdout);
        output += `Re-test Results: ${remainingFailures.length} failure(s) remaining\n`;

        if (remainingFailures.length === 0) {
          output += `🎉 All regressions fixed!\n`;
          break;
        }

        // Update failures for next iteration
        failures.splice(0, failures.length, ...remainingFailures);

        // Check for convergence (same failures repeating)
        if (this.detectConvergence(failures, debugSession)) {
          output += `⚠️  Detected convergence - same failures repeating. Manual intervention needed.\n`;
          break;
        }

        output += `\n`;
      }

      // Final summary
      output += `📋 Debug Session Summary:\n`;
      output += `- Total Iterations: ${debugSession.iteration}\n`;
      output += `- Fixes Applied: ${debugSession.fixes_applied.length}\n`;
      output += `- Final Status: ${debugSession.failures?.length === 0 ? 'SUCCESS' : 'INCOMPLETE'}\n`;
      output += `- Turn History: ${debugSession.turn_history.length} turns\n`;

      return {
        content: [
          {
            type: 'text',
            text: output
          }
        ]
      };
    } catch (error) {
      return {
        content: [
          {
            type: 'text',
            text: `Guided regression debug failed: ${error.message}`
          }
        ],
        isError: true
      };
    }
  }

  parseRegressionFailures(output) {
    // Parse test harness output for failures
    const failures = [];
    const lines = output.split('\n');

    for (const line of lines) {
      // Look for failure patterns in test output
      if (line.includes('FAILED') || line.includes('ERROR') || line.includes('✗')) {
        const match = line.match(/(?:FAILED|ERROR|✗)\s*(.+)/);
        if (match) {
          failures.push({
            description: match[1].trim(),
            line: line,
            timestamp: new Date().toISOString()
          });
        }
      }
    }

    return failures;
  }

  async analyzeRegressionFailures(failures, depth) {
    let analysis = `Analyzing ${failures.length} regression failure(s):\n\n`;

    for (let i = 0; i < failures.length; i++) {
      const failure = failures[i];
      analysis += `${i + 1}. ${failure.description}\n`;

      if (depth === 'detailed' || depth === 'comprehensive') {
        // Use LCEL analysis for deeper insights
        try {
          const lcelResult = await this.runPythonScript('lcel_mcp_build_harness', [
            'analyze', 'debug', failure.description
          ]);
          analysis += `   LCEL Analysis: ${lcelResult.stdout.substring(0, 200)}...\n`;
        } catch (e) {
          analysis += `   LCEL Analysis: Unavailable\n`;
        }
      }
    }

    return analysis;
  }

  async analyzeLLVMFailures(failures, depth) {
    let analysis = `LLVM-specific analysis of failures:\n\n`;

    // Look for LLVM/Clang specific error patterns
    const llvmPatterns = [
      /clang.*error/i,
      /llvm.*error/i,
      /undefined reference/i,
      /linking failed/i,
      /compilation failed/i
    ];

    let llvmFailures = failures.filter(f =>
      llvmPatterns.some(pattern => pattern.test(f.description))
    );

    if (llvmFailures.length === 0) {
      analysis += `No LLVM-specific failures detected in this iteration.\n`;
      return analysis;
    }

    analysis += `Found ${llvmFailures.length} LLVM-related failure(s):\n\n`;

    for (let i = 0; i < llvmFailures.length; i++) {
      const failure = llvmFailures[i];
      analysis += `${i + 1}. ${failure.description}\n`;

      if (depth === 'comprehensive') {
        // Run build analysis for LLVM-specific issues
        try {
          const buildResult = await this.runShellCommand('ninja -C build 2>&1 | head -20');
          analysis += `   Build Context: ${buildResult.stdout}\n`;
        } catch (e) {
          analysis += `   Build Context: Unavailable\n`;
        }
      }
    }

    return analysis;
  }

  async generateFixRecommendations(failures, session, depth) {
    let recommendations = `Fix recommendations for ${failures.length} failure(s):\n\n`;

    for (let i = 0; i < failures.length; i++) {
      const failure = failures[i];
      recommendations += `${i + 1}. ${failure.description}\n`;

      // Generate context-aware recommendations
      if (failure.description.includes('undefined reference')) {
        recommendations += `   → Check library dependencies and linking order\n`;
        recommendations += `   → Verify header includes and forward declarations\n`;
      } else if (failure.description.includes('syntax error')) {
        recommendations += `   → Review grammar rules and parser logic\n`;
        recommendations += `   → Check for missing tokens or incorrect precedence\n`;
      } else if (failure.description.includes('test failed')) {
        recommendations += `   → Verify test expectations match implementation\n`;
        recommendations += `   → Check test data and setup procedures\n`;
      } else {
        recommendations += `   → General: Review recent changes and revert if necessary\n`;
      }

      if (depth === 'comprehensive') {
        // Use LCEL for advanced recommendations
        try {
          const lcelResult = await this.runPythonScript('lcel_mcp_build_harness', [
            'analyze', 'improvement', failure.description
          ]);
          recommendations += `   → LCEL Suggestion: ${lcelResult.stdout.substring(0, 150)}...\n`;
        } catch (e) {
          // Continue without LCEL if unavailable
        }
      }
    }

    return recommendations;
  }

  async applyAutomatedFixes(recommendations) {
    // This would implement automated fix application
    // For now, return empty array as automated fixes are complex
    return [];
  }

  detectConvergence(currentFailures, session) {
    // Simple convergence detection - same failures for 2+ iterations
    if (session.iteration < 2) return false;

    // Compare with previous iteration's failures
    const prevIteration = session.turn_history
      .filter(turn => turn.phase === 'retest')
      .slice(-2)[0]; // Get second-to-last retest

    if (!prevIteration || !prevIteration.failures) return false;

    // Simple comparison - same number of failures with similar descriptions
    return currentFailures.length === prevIteration.failures.length &&
           currentFailures.every((f, i) =>
             prevIteration.failures[i] &&
             f.description === prevIteration.failures[i].description
           );
  }

  async start() {
    const transport = new StdioServerTransport();
    await this.server.connect(transport);
    console.error('MCP-LCEL Bridge Server started successfully');
  }
}

// Start the server if this file is run directly
if (require.main === module) {
  const server = new MCPLCELBridgeServer();
  server.start().catch((error) => {
    console.error('Failed to start MCP-LCEL Bridge Server:', error);
    process.exit(1);
  });
}

module.exports = MCPLCELBridgeServer;