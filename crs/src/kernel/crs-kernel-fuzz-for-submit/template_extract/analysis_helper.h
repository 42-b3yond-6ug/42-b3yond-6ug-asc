#include "llvm/Analysis/LoopInfo.h"
#include "llvm/IR/Function.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/Pass.h"
#include "llvm/Support/raw_ostream.h"
#include <nlohmann/json.hpp>
#include <map>
#include <set>
#include <cctype>
#include <string>
#include <vector>
#include <fstream>
#include <iostream>
#include <unordered_map>
#include <vector>
#include <algorithm>
#include <regex>
#include <sstream>


using namespace llvm;

struct FieldType {
};

class AnalysisHelper {
public:
    static std::map<std::string, std::string> g_defined_;
    AnalysisHelper() {};
    std::string callAnalysis(CallInst *callInst, int idx);
    std::string getValueRepresentation(llvm::Value *value);
    std::string getArgRefs(llvm::Value *value);
    std::string getCalledRefs(llvm::Value *value);
    void addArgRegex(std::stringstream &ss, CallInst *callInst, int idx);
    std::string getArgTypes(std::string line, int idx);
};