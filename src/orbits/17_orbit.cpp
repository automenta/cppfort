#line 5 "src/orbits/17_orbit.cpp2"
#include <iostream>
#include <vector>
#include <string>


//=== Cpp2 type declarations ====================================================


#include "cpp2util.h"

#line 1 "src/orbits/17_orbit.cpp2"


//=== Cpp2 type definitions and function declarations ===========================

#line 1 "src/orbits/17_orbit.cpp2"
// 17_orbit.cpp2 - C++17 Orbit Specialization (Baseline)
// Delta from C++14: Structured bindings, constexpr lambda, auto template parameters
// Expansions: Parallel algorithms, filesystem, string_view, optional, variant, any

#line 8 "src/orbits/17_orbit.cpp2"

using std::string;
using std::vector;
using std::cout;
using std::endl;

#line 14 "src/orbits/17_orbit.cpp2"
[[nodiscard]] auto main() -> int;

//=== Cpp2 function definitions =================================================

#line 1 "src/orbits/17_orbit.cpp2"

#line 14 "src/orbits/17_orbit.cpp2"
[[nodiscard]] auto main() -> int{
    string orbit_name {"17_orbit"}; 
    double orbit_energy {1.7}; 

    vector<string> core_features {"structured_bindings", "constexpr_if", "fold_expressions", "inline_variables"}; 
    vector<string> library_features {"std_filesystem", "std_variant", "std_optional", "std_any"}; 
    vector<string> delta_from_cpp14 {"structured_bindings_new", "constexpr_if_new", "fold_expressions_new", "inline_variables_new"}; 

    cout << "Cpp17 Orbit: " << cpp2::move(orbit_name) << endl;
    cout << "Energy Level: " << cpp2::move(orbit_energy) << endl;
    cout << "Core Features: " << CPP2_UFCS(size)(cpp2::move(core_features)) << endl;
    cout << "Library Features: " << CPP2_UFCS(size)(cpp2::move(library_features)) << endl;
    cout << "Delta from C++14: " << CPP2_UFCS(size)(cpp2::move(delta_from_cpp14)) << endl;

    return 0; 
}

