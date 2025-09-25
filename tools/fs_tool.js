import { Tool } from "langchain/tools";
import { promises as fs } from "fs";

class FileSystemTool extends Tool {
    name = "fs-read";
    description = "A tool for reading files from the file system. Input should be a valid file path. The output will be the content of the file.";

    async _call(filePath) {
        try {
            const content = await fs.readFile(filePath, "utf-8");
            return content;
        } catch (error) {
            return `Error reading file: ${error.message}`;
        }
    }
}

export { FileSystemTool };