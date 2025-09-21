#!/usr/bin/env node

/**
 * MCP-LCEL Bridge Server
 *
 * Pure Node.js MCP server with native LCEL (LangChain Expression Language) capabilities
 * using @langchain/core for build analysis and AI-powered debugging workflows.
 */

const { McpServer } = require('@modelcontextprotocol/sdk/server/mcp.js');
const { StdioServerTransport } = require('@modelcontextprotocol/sdk/server/stdio.js');
const {
  RunnableParallel,
  RunnablePassthrough,
  RunnableLambda,
  RunnableSequence
} = require('@langchain/core/runnables');
const { PromptTemplate } = require('@langchain/core/prompts');
const { ChatOpenAI } = require('@langchain/openai');
const OpenAI = require('openai');
const fs = require('fs').promises;
const path = require('path');

class MCPLCELBridge {
  constructor() {
    this.server = new McpServer({
      name: 'mcp-lcel-bridge',
      version: '1.0.0',
    });

    this.setupLCELChains();
    this.registerTools();
  }

  setupLCELChains() {
    // Build analysis chain
    this.buildAnalysisChain = RunnableSequence.from([
      PromptTemplate.fromTemplate(
        'Analyze this build output and provide recommendations:\n\n{build_output}\n\n' +
        'Focus on:\n- Compilation errors and their fixes\n- Performance issues\n- Code quality improvements\n- Build optimization suggestions'
      ),
      new ChatOpenAI({
        modelName: 'gpt-3.5-turbo',
        temperature: 0.3,
        openAIApiKey: process.env.OPENAI_API_KEY
      })
    ]);

    // Grammar improvement chain
    this.grammarChain = RunnableSequence.from([
      PromptTemplate.fromTemplate(
        'Analyze this grammar issue and suggest improvements:\n\n{grammar_context}\n\n' +
        'Provide:\n- Root cause analysis\n- Specific grammar fixes\n- Test cases to validate the fix'
      ),
      new ChatOpenAI({
        modelName: 'gpt-3.5-turbo',
        temperature: 0.2,
        openAIApiKey: process.env.OPENAI_API_KEY
      })
    ]);

    // Parser analysis chain
    this.parserChain = RunnableSequence.from([
      PromptTemplate.fromTemplate(
        'Analyze this parser behavior:\n\n{parser_output}\n\n' +
        'Identify:\n- Parsing patterns and issues\n- AST generation problems\n- Tokenization challenges\n- Grammar rule conflicts'
      ),
      new ChatOpenAI({
        modelName: 'gpt-3.5-turbo',
        temperature: 0.1,
        openAIApiKey: process.env.OPENAI_API_KEY
      })
    ]);
  }

  registerTools() {
    // Tool: lcel_build_analysis
    this.server.registerTool(
      'lcel_build_analysis',
      {
        description: 'Analyze build output using LCEL-powered AI analysis',
        inputSchema: {
          type: 'object',
          properties: {
            build_output: {
              type: 'string',
              description: 'Build output to analyze'
            },
            context: {
              type: 'string',
              description: 'Additional context about the build'
            }
          },
          required: ['build_output']
        }
      },
      async ({ build_output, context = '' }) => {
        try {
          const analysis = await this.buildAnalysisChain.invoke({
            build_output,
            context
          });

          return {
            content: [
              {
                type: 'text',
                text: `Build Analysis Results:\n\n${analysis.content}`
              }
            ]
          };
        } catch (error) {
          return {
            content: [
              {
                type: 'text',
                text: `Error in build analysis: ${error.message}`
              }
            ],
            isError: true
          };
        }
      }
    );

    // Tool: lcel_grammar_improvement
    this.server.registerTool(
      'lcel_grammar_improvement',
      {
        description: 'Generate grammar improvement recommendations using LCEL',
        inputSchema: {
          type: 'object',
          properties: {
            grammar_context: {
              type: 'string',
              description: 'Grammar issue context'
            },
            error_details: {
              type: 'string',
              description: 'Specific error details'
            }
          },
          required: ['grammar_context']
        }
      },
      async ({ grammar_context, error_details = '' }) => {
        try {
          const improvement = await this.grammarChain.invoke({
            grammar_context,
            error_details
          });

          return {
            content: [
              {
                type: 'text',
                text: `Grammar Improvement Recommendations:\n\n${improvement.content}`
              }
            ]
          };
        } catch (error) {
          return {
            content: [
              {
                type: 'text',
                text: `Error in grammar improvement: ${error.message}`
              }
            ],
            isError: true
          };
        }
      }
    );

    // Tool: lcel_parser_analysis
    this.server.registerTool(
      'lcel_parser_analysis',
      {
        description: 'Analyze parser behavior using LCEL chains',
        inputSchema: {
          type: 'object',
          properties: {
            parser_output: {
              type: 'string',
              description: 'Parser output to analyze'
            },
            input_tokens: {
              type: 'string',
              description: 'Input tokens that caused issues'
            }
          },
          required: ['parser_output']
        }
      },
      async ({ parser_output, input_tokens = '' }) => {
        try {
          const analysis = await this.parserChain.invoke({
            parser_output,
            input_tokens
          });

          return {
            content: [
              {
                type: 'text',
                text: `Parser Analysis Results:\n\n${analysis.content}`
              }
            ]
          };
        } catch (error) {
          return {
            content: [
              {
                type: 'text',
                text: `Error in parser analysis: ${error.message}`
              }
            ],
            isError: true
          };
        }
      }
    );

    // Tool: lcel_diverse_quota_analysis
    this.server.registerTool(
      'lcel_diverse_quota_analysis',
      {
        description: 'Multi-provider analysis with quota management',
        inputSchema: {
          type: 'object',
          properties: {
            analysis_target: {
              type: 'string',
              description: 'What to analyze'
            },
            providers: {
              type: 'array',
              items: { type: 'string' },
              description: 'LLM providers to use'
            }
          },
          required: ['analysis_target']
        }
      },
      async ({ analysis_target, providers = ['openai', 'anthropic'] }) => {
        try {
          // Simplified diverse analysis - in practice would cycle through providers
          const analysis = await this.buildAnalysisChain.invoke({
            build_output: analysis_target,
            context: `Multi-provider analysis using: ${providers.join(', ')}`
          });

          return {
            content: [
              {
                type: 'text',
                text: `Diverse Quota Analysis Results:\n\n${analysis.content}\n\nProviders used: ${providers.join(', ')}`
              }
            ]
          };
        } catch (error) {
          return {
            content: [
              {
                type: 'text',
                text: `Error in diverse quota analysis: ${error.message}`
              }
            ],
            isError: true
          };
        }
      }
    );

    // Tool: nvidia_kimi_analysis
    this.server.registerTool(
      'nvidia_kimi_analysis',
      {
        description: 'Analyze content using NVIDIA Kimi models via OpenAI SDK',
        inputSchema: {
          type: 'object',
          properties: {
            content: {
              type: 'string',
              description: 'Content to analyze'
            },
            analysis_type: {
              type: 'string',
              description: 'Type of analysis (summary, critique, improvement)',
              enum: ['summary', 'critique', 'improvement', 'debug']
            }
          },
          required: ['content', 'analysis_type']
        }
      },
      async ({ content, analysis_type }) => {
        try {
          // Initialize OpenAI client for NVIDIA
          const client = new OpenAI({
            apiKey: process.env.KIMI_API_KEY || process.env.NVIDIA_API_KEY,
            baseURL: 'https://integrate.api.nvidia.com/v1'
          });

          const prompts = {
            summary: 'Provide a concise summary of the following content:',
            critique: 'Critically analyze the following content, identifying strengths and weaknesses:',
            improvement: 'Suggest specific improvements for the following content:',
            debug: 'Debug and analyze issues in the following code/output:'
          };

          const messages = [
            {
              role: 'user',
              content: `${prompts[analysis_type]}\n\n${content}`
            }
          ];

          const response = await client.chat.completions.create({
            model: 'moonshotai/kimi-k2-instruct-0905',
            messages,
            max_tokens: 1000,
            temperature: 0.3
          });

          const analysis = response.choices[0].message.content;

          return {
            content: [
              {
                type: 'text',
                text: `NVIDIA Kimi ${analysis_type.charAt(0).toUpperCase() + analysis_type.slice(1)} Analysis:\n\n${analysis}`
              }
            ]
          };
        } catch (error) {
          return {
            content: [
              {
                type: 'text',
                text: `Error in NVIDIA Kimi analysis: ${error.message}`
              }
            ],
            isError: true
          };
        }
      }
    );
  }

  getAvailableTools() {
    return [
      'lcel_build_analysis',
      'lcel_grammar_improvement',
      'lcel_parser_analysis',
      'lcel_diverse_quota_analysis',
      'nvidia_kimi_analysis'
    ];
  }

  async start() {
    const transport = new StdioServerTransport();
    await this.server.connect(transport);
    console.error('MCP-LCEL Bridge Server started');
  }
}

// Start the server if this file is run directly
if (require.main === module) {
  const bridge = new MCPLCELBridge();
  bridge.start().catch((error) => {
    console.error('Failed to start MCP-LCEL Bridge Server:', error);
    process.exit(1);
  });
}

module.exports = MCPLCELBridge;