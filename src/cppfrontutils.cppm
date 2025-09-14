module;

#include <string>
#include <vector>
#include <iostream>

export module cppfrontutils;

export struct Config {
    std::string name;
    int version;
    Config(const std::string& n, int v) : name(n), version(v) {}
};

export void print_config(const Config& cfg) {
    std::cout << "Name: " << cfg.name << ", Version: " << cfg.version << std::endl;
}

export std::vector<int> filter_even(const std::vector<int>& input) {
    std::vector<int> result;
    for (int num : input) {
        if (num % 2 == 0) {
            result.push_back(num);
        }
    }
    return result;
}
