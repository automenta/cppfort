#pragma once
// Minimal stub for stage1/mcp_debug.h – provides required symbols for the transpiler.

// Define the MCP macros as no‑ops so the generated code compiles.
#define MCP_FRAME(...)               (void)0
#define MCP_TRACE(msg)              (void)0
#define MCP_SUCCESS(msg)            (void)0
#define MCP_FAIL(msg)               (void)0

namespace mcp {
    struct DebugContext {
        // Enable/disable debugging (no‑op stubs).
        static void enable() { enabled = true; }
        static void disable() { enabled = false; }
        static bool is_enabled() { return enabled; }

        // Simple no‑op scoped frame.
        struct ScopedFrame {
            ScopedFrame(const char* /*func*/, const char* /*ctx*/, size_t /*pos*/) {}
            ~ScopedFrame() {}
            explicit operator bool() const { return false; }
            void trace(const std::string& /*msg*/) {}
            void success(const std::string& /*msg*/) {}
            void fail(const std::string& /*msg*/) {}
        };

        // Dump stack – does nothing in this stub.
        static void dump_stack() {}

    private:
        static bool enabled;
    };

    // Definition of the static member.
    bool DebugContext::enabled = false;
}