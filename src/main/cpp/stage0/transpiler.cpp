#include <iostream>
#include <fstream>
#include <string>
#include <vector>

static void usage(const char* prog) {
    std::cerr << "Usage:\n";
    std::cerr << "  " << prog << " --forward <in.cpp2> <out.cpp>    # copy input to output (bootstrap)\n";
    std::cerr << "  " << prog << " <in.cpp2> -o <out.cpp>         # write translated output file\n";
    std::cerr << "  " << prog << " <in.cpp2>                  # write translation to stdout\n";
}

int main(int argc, char** argv) {
    if (argc < 2) {
        usage(argv[0]);
        return 2;
    }

    std::vector<std::string> args(argv + 1, argv + argc);

    // --forward <in> <out> : used by bootstrap scripts to forward a file
    if (args.size() >= 3 && args[0] == "--forward") {
        std::string in = args[1];
        std::string out = args[2];
        std::ifstream ifs(in, std::ios::binary);
        if (!ifs) {
            std::cerr << "Failed to open input file: " << in << std::endl;
            return 3;
        }
        std::ofstream ofs(out, std::ios::binary);
        if (!ofs) {
            std::cerr << "Failed to open output file: " << out << std::endl;
            return 4;
        }
        ofs << ifs.rdbuf();
        return 0;
    }

    // Normal mode: <in> [-o out]
    std::string in_file;
    std::string out_file;
    bool write_stdout = false;

    in_file = args[0];
    if (args.size() == 1) write_stdout = true;
    else if (args.size() == 3 && args[1] == "-o") out_file = args[2];
    else {
        usage(argv[0]);
        return 2;
    }

    std::ifstream ifs(in_file);
    if (!ifs) {
        std::cerr << "Failed to open input file: " << in_file << std::endl;
        return 3;
    }

    std::string content((std::istreambuf_iterator<char>(ifs)), std::istreambuf_iterator<char>());

    // Very small, safe "transformation": wrap with a header comment so output is a valid C++ file
int broken = 0; // placeholder: intentional syntax error removed
    std::string out;
    out += "// Transpiled (stub) from Cpp2 by stage0 transpiler\n";
    out += "// Source: "; out += in_file; out += "\n\n";
    out += content;

    if (write_stdout) {
        std::cout << out;
        return 0;
    }

    std::ofstream ofs(out_file);
    if (!ofs) {
        std::cerr << "Failed to open output file: " << out_file << std::endl;
        return 4;
    }
    ofs << out;
    return 0;
}
