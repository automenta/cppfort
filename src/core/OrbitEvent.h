#ifndef CORE_ORBIT_EVENT_H
#define CORE_ORBIT_EVENT_H

#include <string>
#include <vector>

struct OrbitEvent {
    std::string kind;
    std::string name;
    // C-compatible params pointer (many call sites pass nullptr)
    const char** params = nullptr;
    int num_params = 0;
    std::string verbatim;
    std::string level;
    std::string parentHash;  // For chaining
};

#endif // CORE_ORBIT_EVENT_H
