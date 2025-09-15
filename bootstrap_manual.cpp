// Stage0k bootstrap - BACKWARD processing: C++ → TableGen → Cpp2
// Per AGENTS.md: "YOU ARE WORKING BACKWARD FROM THE IR, THEN THE C++"

#include <iostream>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>
#include <regex>

// Orbit scanner for lexer-free parsing
class OrbitScanner {
public:
    // Parse C++ to generate TableGen IR
    std::string scanToTableGen(const std::string& cpp_code) {
        std::stringstream td;

        // Scan for main function (backward from C++)
        std::regex main_pattern(R"(int\s+main\s*\(\s*\)\s*\{([^}]*)\})");
        std::smatch match;

        if (std::regex_search(cpp_code, match, main_pattern)) {
            // Generate TableGen for main orbit
            td << "// TableGen output from orbit scanner\n";
            td << "def MainOrbit : OrbitNode {\n";
            td << "  let name = \"main\";\n";
            td << "  let params = [];\n";
            td << "  let return_type = \"i32\";\n";

            std::string body = match[1].str();

            // Scan for cout statements
            std::regex cout_pattern(R"(std::cout\s*<<\s*\"([^\"]*)\")");
            std::smatch cout_match;
            if (std::regex_search(body, cout_match, cout_match)) {
                td << "  let body = [PrintOrbit<\"" << cout_match[1].str() << "\">];\n";
            }

            // Scan for return
            std::regex return_pattern(R"(return\s+(\d+))");
            std::smatch ret_match;
            if (std::regex_search(body, ret_match, return_pattern)) {
                td << "  let return_value = " << ret_match[1].str() << ";\n";
            }

            td << "}\n";
        }

        return td.str();
    }

    // Convert TableGen IR to Cpp2 (completing backward chain)
    std::string tableGenToCpp2(const std::string& td_content) {
        std::stringstream cpp2;

        // Parse TableGen and generate Cpp2
        if (td_content.find("def MainOrbit") != std::string::npos) {
            cpp2 << "main: () -> i32 = {\n";

            // Extract print statement if present
            std::regex print_pattern(R"(PrintOrbit<\"([^\"]*)\">)");
            std::smatch match;
            if (std::regex_search(td_content, match, print_pattern)) {
                cpp2 << "    print(\"" << match[1].str() << "\");\n";
            }

            // Extract return value
            std::regex return_pattern(R"(let return_value = (\d+))");
            if (std::regex_search(td_content, match, return_pattern)) {
                cpp2 << "    return " << match[1].str() << ";\n";
            }

            cpp2 << "}\n";
        }

        return cpp2.str();
    }
};

// Backward transpiler: C++ → TableGen → Cpp2
class BackwardTranspiler {
public:
    std::string transpile(const std::string& input_code, bool is_cpp2) {
        OrbitScanner scanner;

        if (is_cpp2) {
            // Forward path for Cpp2 input (Cpp2 → TableGen → C++)
            std::string td = generateTableGenFromCpp2(input_code);
            return generateCppFromTableGen(td);
        } else {
            // Backward path for C++ input (C++ → TableGen → Cpp2)
            std::string td = scanner.scanToTableGen(input_code);

            // Write TableGen to ISAM cursor (append-block)
            writeTableGenToISAM(td);

            return scanner.tableGenToCpp2(td);
        }
    }

private:
    void writeTableGenToISAM(const std::string& td) {
        // Append TableGen to ISAM cursor file
        std::ofstream isam("orbit_events.isam", std::ios::app | std::ios::binary);
        uint32_t size = td.size();
        isam.write(reinterpret_cast<const char*>(&size), sizeof(size));
        isam.write(td.c_str(), size);
        isam.close();
    }

    std::string generateTableGenFromCpp2(const std::string& cpp2) {
        std::stringstream td;
        td << "// TableGen from Cpp2\n";

        // Parse Cpp2 main signature
        std::regex main_pattern(R"(main\s*:\s*\(\s*\)\s*->\s*(int|i32)\s*=\s*\{([^}]*)\})");
        std::smatch match;

        if (std::regex_search(cpp2, match, main_pattern)) {
            td << "def MainOrbit : OrbitNode {\n";
            td << "  let name = \"main\";\n";
            td << "  let params = [];\n";
            td << "  let return_type = \"" << match[1].str() << "\";\n";
            td << "}\n";
        }

        return td.str();
    }

    std::string generateCppFromTableGen(const std::string& td) {
        std::stringstream cpp;
        cpp << "#include <iostream>\n#include <string>\n\n";

        if (td.find("def MainOrbit") != std::string::npos) {
            cpp << "int main() {\n";

            // Extract print if present
            std::regex print_pattern(R"(PrintOrbit<\"([^\"]*)\">)");
            std::smatch match;
            if (std::regex_search(td, match, print_pattern)) {
                cpp << "    std::cout << \"" << match[1].str() << "\" << std::endl;\n";
            }

            cpp << "    return 0;\n}\n";
        }

        return cpp.str();
    }
};

int main(int argc, char* argv[]) {
    if (argc < 3) {
        std::cerr << "Usage: " << argv[0] << " input.cpp2 -o output.cpp\n";
        return 1;
    }

    std::string input_file = argv[1];
    std::string output_file = argv[3];  // After -o

    // Read input
    std::ifstream ifs(input_file);
    if (!ifs) {
        std::cerr << "Error: Cannot open " << input_file << "\n";
        return 1;
    }

    std::string cpp2_code((std::istreambuf_iterator<char>(ifs)),
                          std::istreambuf_iterator<char>());
    ifs.close();

    // Transpile
    MinimalTranspiler transpiler;
    std::string cpp_code = transpiler.transpile(cpp2_code);

    // Write output
    std::ofstream ofs(output_file);
    if (!ofs) {
        std::cerr << "Error: Cannot write to " << output_file << "\n";
        return 1;
    }

    ofs << cpp_code;
    ofs.close();

    std::cout << "Transpiled " << input_file << " to " << output_file << "\n";
    return 0;
}