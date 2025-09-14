// cppfort_orbits_presence_test.cpp
// TDD RED: Presence test for cppfort orbit files
// Checks for C++ standard orbit specializations

#include <iostream>
#include <fstream>
#include <string>
#include <vector>
#include <filesystem>

int main() {
    std::vector<std::string> expected_orbits = {
        "cpp26_orbit.cpp2",
        "2b_orbit.cpp2",
        "25_orbit.cpp2",
        "23_orbit.cpp2",
        "20_orbit.cpp2",
        "17_orbit.cpp2"
    };

    std::string orbits_dir = "src/orbits/";
    bool all_found = true;

    std::cout << "=== Cppfort Orbit Presence Test (TDD RED) ===\n";

    for (const auto& orbit_file : expected_orbits) {
        std::filesystem::path orbit_path = orbits_dir + orbit_file;
        if (!std::filesystem::exists(orbit_path)) {
            std::cout << "❌ MISSING: " << orbit_path << std::endl;
            all_found = false;
        } else {
            std::cout << "✅ FOUND:   " << orbit_path << std::endl;
        }
    }

    std::cout << "\n=== Test Result ===\n";
    if (!all_found) {
        std::cout << "🔴 TDD RED: Some cppfort orbit files are missing\n";
        std::cout << "Next: Create the missing orbit files with C++ standard specializations\n";
        return 1; // TDD RED - test fails
    }

    std::cout << "🟢 TDD GREEN: All cppfort orbit files present\n";
    return 0; // TDD GREEN - test passes
}