#include <algorithm>
#include <array>
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <iostream>
#include <memory>
#include <string>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>
#include <vector>

std::string strip(std::string str) {
    str.erase(str.begin(), std::find_if(str.begin(), str.end(), [](unsigned char ch) {
        return !std::isspace(ch);
    }));
    str.erase(std::find_if(str.rbegin(), str.rend(), [](unsigned char ch) {
        return !std::isspace(ch);
    }).base(), str.end());

    return str;
}

std::string getoutput(const std::string& cmd) {
    std::array<char, 1024> buffer;
    std::string result;
    std::unique_ptr<FILE, decltype(&pclose)> pipe(popen(cmd.c_str(), "r"), pclose);
    if (!pipe) {
        throw std::runtime_error("popen() failed!");
    }
    while (fgets(buffer.data(), buffer.size(), pipe.get()) != nullptr) {
        result += buffer.data();
    }

    // strip output
    return result;
}

void check_and_append(std::vector<std::string>& argv, const std::string& flag) {
    if (std::find(argv.begin(), argv.end(), flag) == argv.end()) {
        argv.push_back(flag);
    }
}

void build(const std::string& llvmcc, int __argc, char** __argv) {
    std::vector<std::string> argv;
    for (int i = 1; i < __argc; ++i) {
        argv.push_back(__argv[i]);
    }

    argv.erase(std::remove_if(argv.begin(), argv.end(), [](const std::string& x) { 
        return x.find("-O") == 0 || x.find("-g") == 0; 
    }), argv.end());

    check_and_append(argv, "-g");
    check_and_append(argv, "-O0");
    check_and_append(argv, "-U_FORTIFY_SOURCE");
    check_and_append(argv, "-fno-omit-frame-pointer");
    check_and_append(argv, "-Wno-everything");

    std::vector<std::string> asanSharedLibs = {"libclang_rt.asan-x86_64.so", "libclang_rt.asan.so"};

    std::string libclang_rt_asan_path;
    for (const auto& asanShared : asanSharedLibs) {
        std::string command = llvmcc + " -print-file-name=" + asanShared;
        std::string output = strip(getoutput(command));
        size_t found = output.find(asanShared);
        if (found != std::string::npos)
            output = output.substr(0, found);
        if (!output.empty()) {
            libclang_rt_asan_path = output;
            break;
        }
    }

    assert(access(libclang_rt_asan_path.c_str(), F_OK) != -1);

    std::vector<char*> args;
    args.push_back(const_cast<char*>(llvmcc.c_str()));
    for (const auto& arg : argv) {
        args.push_back(const_cast<char*>(arg.c_str()));
    }
    args.push_back(nullptr);

    if (execvp(args[0], args.data()) == -1) {
        perror("execvp failed");
        exit(EXIT_FAILURE);
    }
}
