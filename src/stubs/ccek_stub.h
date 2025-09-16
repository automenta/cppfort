#ifndef CCEK_STUB_H
#define CCEK_STUB_H

#include <vector>
#include <string>

// Minimal stubs for CCEK types referenced in reactor
struct CCEKNode {
    std::string name;
    std::vector<std::string> params;
};

struct CCEKGraph {
    std::vector<CCEKNode> nodes;
    // Empty implementation; add methods as needed
};

struct CCEKMeta {
    CCEKMeta(CCEKGraph& g) {}  // Constructor stub
    // Other members/methods stubbed
};

// Stub for attestEvent (simple string return for logging)
std::string attestEvent(const std::string& kind) {
    return "attested:" + kind;  // Minimal stub
}

#endif  // CCEK_STUB_H
