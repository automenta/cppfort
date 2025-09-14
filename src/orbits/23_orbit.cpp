#line 5 "src/orbits/23_orbit.cpp2"
#include <iostream>
#include <vector>
#include <string>


//=== Cpp2 type declarations ====================================================


#include "cpp2util.h"

#line 1 "src/orbits/23_orbit.cpp2"


//=== Cpp2 type definitions and function declarations ===========================

#line 1 "src/orbits/23_orbit.cpp2"
// 23_orbit.cpp2 - C++23 Orbit Specialization
// Delta from C++20: Modules, executors, networking, reflection prototype
// Expansions: Multidimensional subscript, deducing this, if consteval

#line 8 "src/orbits/23_orbit.cpp2"

using std::string;
using std::vector;
using std::cout;
using std::endl;

#line 14 "src/orbits/23_orbit.cpp2"
[[nodiscard]] auto main() -> int;

//=== Cpp2 function definitions =================================================

#line 1 "src/orbits/23_orbit.cpp2"

#line 14 "src/orbits/23_orbit.cpp2"
[[nodiscard]] auto main() -> int{
    string orbit_name {"23_orbit"}; 
    double orbit_energy {2.3}; 

    vector<string> core_features {"modules", "executors", "networking", "multidim_subscript"}; 
    vector<string> library_features {"std_flat_map", "std_flat_set", "std_mdspan", "std_expected"}; 
    vector<string> delta_from_cpp20 {"modules_from_ts", "executors_new", "networking_new", "multidim_subscript_new"}; 

    cout << "Cpp23 Orbit: " << cpp2::move(orbit_name) << endl;
    cout << "Energy Level: " << cpp2::move(orbit_energy) << endl;
    cout << "Core Features: " << CPP2_UFCS(size)(cpp2::move(core_features)) << endl;
    cout << "Library Features: " << CPP2_UFCS(size)(cpp2::move(library_features)) << endl;
    cout << "Delta from C++20: " << CPP2_UFCS(size)(cpp2::move(delta_from_cpp20)) << endl;

    return 0; 
}

