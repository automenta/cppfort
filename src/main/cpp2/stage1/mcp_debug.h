#pragma once
#include <iostream>
#include <vector>
#include <string>
#include <sstream>

namespace mcp {

class DebugContext {
private:
    struct Frame {
        std::string function;
        std::string context;
        size_t token_pos;
    };

    static std::vector<Frame> call_stack;
    static bool enabled;

public:
    class ScopedFrame {
        bool active;
    public:
        ScopedFrame(const std::string& func, const std::string& ctx, size_t pos) : active(enabled) {
            if (active) {
                call_stack.push_back({func, ctx, pos});
                if (call_stack.size() == 1) {
                    std::cerr << "\n=== MCP Debug Session Start ===\n";
                }
                std::cerr << std::string(call_stack.size() * 2, ' ')
                          << "→ " << func << " [pos=" << pos << "] " << ctx << "\n";
            }
        }

        explicit operator bool() const { return active; }

        ~ScopedFrame() {
            if (active && !call_stack.empty()) {
                auto frame = call_stack.back();
                call_stack.pop_back();
                if (call_stack.empty()) {
                    std::cerr << "=== MCP Debug Session End ===\n\n";
                }
            }
        }

        void trace(const std::string& msg) {
            if (active) {
                std::cerr << std::string(call_stack.size() * 2 + 2, ' ')
                          << "• " << msg << "\n";
            }
        }

        void fail(const std::string& reason) {
            if (active) {
                std::cerr << std::string(call_stack.size() * 2 + 2, ' ')
                          << "✗ FAIL: " << reason << "\n";
                dump_stack();
            }
        }

        void success(const std::string& what) {
            if (active) {
                std::cerr << std::string(call_stack.size() * 2 + 2, ' ')
                          << "✓ " << what << "\n";
            }
        }
    };

    // Regional boundary adaptation
    class ScopedRegion {
        ScopedFrame frame;
        std::shared_ptr<stage1::SystemsCodeRegion> region;

    public:
        ScopedRegion(const std::string& region_name, size_t start_line, size_t end_line)
            : frame("RegionEntry", region_name, start_line) {
            if (frame) {
                region = std::make_shared<stage1::SystemsCodeRegion>(region_name);
                region->set_boundaries(start_line, end_line);
                frame.trace("Entering regional boundary");
                
                // Pre-region validation hook
                if (!region->validate_boundaries()) {
                    frame.fail("Invalid regional boundaries");
                }
                
                if (!region->is_within_limits()) {
                    frame.fail("Region exceeds complexity limits");
                }
                
                if (region->detect_assumption_fraying()) {
                    frame.trace("Mature patterns detected - protecting from simplification");
                }
                
                // Set region in current frame for access
                call_stack.back().region_ptr = region;
            }
        }

        ~ScopedRegion() {
            if (frame) {
                // Post-region validation hook
                if (call_stack.back().region_ptr) {
                    auto& current_region = call_stack.back().region_ptr;
                    if (!current_region->validate_abstraction_integrity()) {
                        frame.fail("Abstraction layer integrity violated");
                    }
                    
                    if (!current_region->check_cross_layer_dependencies()) {
                        frame.fail("Cross-layer dependency issues detected");
                    }
                    
                    frame.trace("Exiting regional boundary - validation complete");
                    frame.success("Region processed safely");
                }
            }
        }

        // Access current region for operations
        std::shared_ptr<stage1::SystemsCodeRegion> get_region() const {
            if (!call_stack.empty() && call_stack.back().region_ptr) {
                return call_stack.back().region_ptr;
            }
            return nullptr;
        }
    };
    static void enable() { enabled = true; }
    static void disable() { enabled = false; }
    static bool is_enabled() { return enabled; }

    static void dump_stack() {
        if (!enabled) return;
        std::cerr << "\n--- Call Stack ---\n";
        for (size_t i = 0; i < call_stack.size(); ++i) {
            const auto& frame = call_stack[i];
            std::cerr << "  " << i << ": " << frame.function
                      << " @ token " << frame.token_pos
                      << " (" << frame.context << ")\n";
        }
        std::cerr << "--- End Stack ---\n\n";
    }

    static std::string get_trace_json() {
        std::ostringstream oss;
        oss << "{\"stack\":[";
        for (size_t i = 0; i < call_stack.size(); ++i) {
            if (i > 0) oss << ",";
            const auto& f = call_stack[i];
            oss << "{\"fn\":\"" << f.function
                << "\",\"pos\":" << f.token_pos
                << ",\"ctx\":\"" << f.context << "\"}";
        }
        oss << "]}";
        return oss.str();
    }
};

inline std::vector<DebugContext::Frame> DebugContext::call_stack;
inline bool DebugContext::enabled = false;

#define MCP_FRAME(func, ctx) \
    mcp::DebugContext::ScopedFrame _mcp_frame(func, ctx, pos)

#define MCP_TRACE(msg) \
    if (_mcp_frame) _mcp_frame.trace(msg)

#define MCP_FAIL(reason) \
    _mcp_frame.fail(reason)

#define MCP_SUCCESS(what) \
    _mcp_frame.success(what)

} // namespace mcp