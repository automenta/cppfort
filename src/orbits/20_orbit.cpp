#line 5 "src/orbits/20_orbit.cpp2"
#include <iostream>
#include <vector>
#include <string>


//=== Cpp2 type declarations ====================================================


#include "cpp2util.h"

#line 1 "src/orbits/20_orbit.cpp2"


//=== Cpp2 type definitions and function declarations ===========================

#line 1 "src/orbits/20_orbit.cpp2"
// 20_orbit.cpp2 - C++20 Orbit Specialization
// Delta from C++17: Concepts, modules, coroutines, ranges, three-way comparison
// Expansions: Compile-time programming, functional programming, concurrency

#line 8 "src/orbits/20_orbit.cpp2"

using std::string;
using std::vector;
using std::cout;
using std::endl;

#line 14 "src/orbits/20_orbit.cpp2"
[[nodiscard]] auto main() -> int;

//=== Cpp2 function definitions =================================================

#line 1 "src/orbits/20_orbit.cpp2"

#line 14 "src/orbits/20_orbit.cpp2"
[[nodiscard]] auto main() -> int{
    string orbit_name {"20_orbit"}; 
    double orbit_energy {2.0}; 

    vector<string> major_features {"concepts", "modules", "coroutines", "ranges"}; 
    vector<string> library_features {"std_concepts", "std_ranges", "std_coroutine", "std_format"}; 
    vector<string> delta_from_cpp17 {"concepts_new", "modules_from_ts", "coroutines_new", "ranges_new"}; 

    cout << "Cpp20 Orbit: " << cpp2::move(orbit_name) << endl;
    cout << "Energy Level: " << cpp2::move(orbit_energy) << endl;
    cout << "Major Features: " << CPP2_UFCS(size)(cpp2::move(major_features)) << endl;
    cout << "Library Features: " << CPP2_UFCS(size)(cpp2::move(library_features)) << endl;
    cout << "Delta from C++17: " << CPP2_UFCS(size)(cpp2::move(delta_from_cpp17)) << endl;

    return 0; 
}

