#ifndef ORBITOPS_H
#define ORBITOPS_H

#include <string>
#include <vector>
#include <cstdint>

struct OrbitEvent {
    const char* kind;
    const char* name;
    const char** params;
    int num_params;
    const char* verbatim;
    const char* level;
};

extern "C" void log_orbit(OrbitEvent* event);

#endif