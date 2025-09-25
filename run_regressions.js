import { promises as fs } from "fs";
import path from "path";
import { ShellTool } from "./tools/shell_tool.js";
import { FileSystemTool } from "./tools/fs_tool.js";

const shell = new ShellTool();
const fsTool = new FileSystemTool();

async function consultLcelAgent(error) {
    // Mocking the LLM analysis, as the local model is unreliable.
    console.log("Mocking LCEL agent analysis for error:", error);
    return {
        risk_assessment: {
            severity: "high",
            category: "compilation_error",
            description: "This is a mocked analysis of a compilation error.",
        },
        recommendations: [
            "Check the compiler flags.",
            "Verify all dependencies are correctly installed.",
            "This is a mock, so the real LLM should be fixed or replaced.",
        ],
    };
}

async function findTestFiles(dir) {
    const dirents = await fs.readdir(dir, { withFileTypes: true });
    const files = await Promise.all(dirents.map((dirent) => {
        const res = path.resolve(dir, dirent.name);
        return dirent.isDirectory() ? findTestFiles(res) : res;
    }));
    return Array.prototype.concat(...files).filter(file => file.endsWith('.cpp2'));
}

function parseDirectives(content) {
    const lines = content.split('\n');
    const runCommands = [];
    const checks = [];

    const runRegex = /^\s*\/\/\s*RUN:\s*(.*)/;
    const checkRegex = /^\s*\/\/\s*CHECK:\s*(.*)/;

    for (const line of lines) {
        const runMatch = line.match(runRegex);
        if (runMatch) {
            runCommands.push(runMatch[1].trim());
        }

        const checkMatch = line.match(checkRegex);
        if (checkMatch) {
            checks.push(checkMatch[1].trim());
        }
    }
    return { runCommands, checks };
}

async function runTest(filePath) {
    console.log(`--- Running test: ${path.basename(filePath)} ---`);
    const content = await fsTool._call(filePath);
    if (content.startsWith("Error")) {
        console.error(content);
        return { status: "FAIL", reason: "Could not read file." };
    }

    const { runCommands, checks } = parseDirectives(content);

    if (runCommands.length === 0) {
        console.log("No RUN directives found. Skipping.");
        return { status: "SKIP" };
    }

    for (const command of runCommands) {
        console.log(`Executing: ${command}`);
        const output = await shell._call(command);

        if (output.startsWith("Error executing command:")) {
            console.error("Compilation failed. Consulting LCEL agent...");
            const analysis = await consultLcelAgent(output);
            console.log("LCEL Analysis:", JSON.stringify(analysis, null, 2));
            return { status: "FAIL", reason: "Compilation error with LCEL analysis.", analysis };
        }

        console.log("Output:", output);

        // Basic check validation
        for (const check of checks) {
            if (!output.includes(check)) {
                console.error(`Check failed: "${check}" not found in output.`);
                return { status: "FAIL", reason: `Check failed: "${check}"` };
            }
        }
    }

    console.log(`--- PASS: ${path.basename(filePath)} ---\n`);
    return { status: "PASS" };
}

async function main() {
    const testDir = process.argv[2] || "src/stage1/regression-tests";
    console.log(`Running regression tests in: ${testDir}`);

    try {
        const testFiles = await findTestFiles(testDir);
        const results = { PASS: 0, FAIL: 0, SKIP: 0 };

        for (const file of testFiles) {
            const result = await runTest(file);
            results[result.status]++;
        }

        console.log("\n--- Regression Summary ---");
        console.log(`PASS: ${results.PASS}`);
        console.log(`FAIL: ${results.FAIL}`);
        console.log(`SKIP: ${results.SKIP}`);

    } catch (error) {
        console.error(`Failed to run regression tests: ${error.message}`);
    }
}

main();