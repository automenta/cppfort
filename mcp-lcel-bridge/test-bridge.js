#!/usr/bin/env node

const { spawn } = require("child_process");
const path = require("path");

// Simple test to verify Python script communication
async function testPythonBridge() {
  console.log("Testing Python LCEL bridge communication...");
  
  return new Promise((resolve, reject) => {
    const scriptPath = path.join(__dirname, "..", "mcp_lcel_integration.py");
    const process = spawn("python3", [scriptPath, "test-session"], {
      cwd: path.join(__dirname, ".."),
      stdio: ["pipe", "pipe", "pipe"]
    });
    
    let output = "";
    let errorOutput = "";
    
    process.stdout.on("data", (data) => {
      output += data.toString();
    });
    
    process.stderr.on("data", (data) => {
      errorOutput += data.toString();
    });
    
    process.on("close", (code) => {
      if (code === 0) {
        console.log("✓ Python script executed successfully");
        console.log("Output preview:", output.substring(0, 200) + "...");
        resolve({ success: true, output, error: errorOutput });
      } else {
        console.log("✗ Python script failed with code", code);
        console.log("Error:", errorOutput);
        reject(new Error(`Python script failed: ${errorOutput}`));
      }
    });
    
    setTimeout(() => {
      process.kill();
      reject(new Error("Timeout"));
    }, 10000);
  });
}

testPythonBridge().then(() => {
  console.log("✓ Node.js to Python bridge test passed");
}).catch((error) => {
  console.log("✗ Bridge test failed:", error.message);
  process.exit(1);
});
