import { Tool } from "langchain/tools";
import { exec } from "child_process";
import { promisify } from "util";

const execPromise = promisify(exec);

class ShellTool extends Tool {
    name = "shell";
    description = "A tool for executing shell commands. Input should be a valid shell command. The output will be the stdout of the command.";

    async _call(command) {
        try {
            const { stdout, stderr } = await execPromise(command);
            if (stderr) {
                // Log stderr but return stdout as the primary output
                console.error(`Stderr from command "${command}":\n${stderr}`);
            }
            return stdout;
        } catch (error) {
            return `Error executing command: ${error.message}`;
        }
    }
}

export { ShellTool };