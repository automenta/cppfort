#ifndef ORBIT_EVENT_H
#define ORBIT_EVENT_H

#include <string>
#include <vector>

struct OrbitEvent {
    std::string kind;
    std::string name;
    std::vector<std::string> params;
    std::string verbatim;
    OrbitEvent(const std::string& k, const std::string& n, const std::vector<std::string>& p, const std::string& v)
        : kind(k), name(n), params(p), verbatim(v) {}
};

void logOrbitEvent(const OrbitEvent& ev) {
    // Stub: print to console
    std::cout << "Orbit: " << ev.kind << " " << ev.name << std::endl;
}

#endif
