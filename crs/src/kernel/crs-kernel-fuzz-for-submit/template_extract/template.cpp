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

using json = nlohmann::json;
using namespace llvm;

class SyscallInfo
{
public:
    std::string syscallName;
    json args;
    json ret;

    SyscallInfo(std::string name)
        : syscallName(std::move(name)), args(json::array()), ret(json::object()) {}

    void addArgument(const std::string &name, const std::string &type, const std::string &value)
    {
        args.push_back({{"name", name},
                        {"type", type},
                        {"value", value}});
    }

    void setReturn(const std::string &type, const std::string &value)
    {
        ret = {
            {"type", type},
            {"value", value}};
    }

    void changeName(const std::string name)
    {
        syscallName = name;
    }

    json toJson() const
    {
        return {
            {"name", syscallName},
            {"args", args},
            {"return", ret}};
    }
};
bool isNumber(const std::string &str);
bool isNumber(const std::string &str)
{
    return !str.empty() && std::all_of(str.begin(), str.end(), ::isdigit);
}

class LoopInfoDetails
{
public:
    LoopInfoDetails(int maxIter) : maxIterations(maxIter) {}
    LoopInfoDetails() : maxIterations(-1) {}

    bool hasItems() const
    {
        return !items.empty();
    }

    void addItem(const SyscallInfo &syscall)
    {
        json syscallJsonObj = {
            {"syscall", syscall.toJson()}};

        items.push_back(syscallJsonObj);
    }

    void addSwitchItem(json swicthJson)
    {
        items.push_back(swicthJson);
    }

    json toJson() const
    {
        return {{"loop_item", items}, {"loop_max_count", maxIterations}};
    }
    std::vector<json> items;
    int maxIterations;
};

namespace
{
    struct CallGraphBuilder : public FunctionPass
    {
        static char ID;
        std::map<const Function *, std::vector<SyscallInfo>> functionSyscalls;
        std::map<const Function *, LoopInfoDetails> loopDetails;
        std::set<BasicBlock *> visitedBlocks;
        LoopInfo *LI;
        std::unordered_map<std::string, json> syscallMap;
        std::vector<json> swicthItems;
        std::set<std::string> functionNames;
        std::set<int, Function *> switchSyscalls;
        std::map<BasicBlock *, int> switchCases;
        void analyzeBasicBlockAndSuccessors(BasicBlock *BB)
        {
            if (!BB || visitedBlocks.find(BB) != visitedBlocks.end())
            {
                return;
            }
            visitedBlocks.insert(BB);

            for (auto &I : *BB)
            {
                if (auto *brInst = dyn_cast<BranchInst>(&I))
                {
                    if (brInst->isConditional())
                    {
                        analyzeBasicBlockAndSuccessors(brInst->getSuccessor(0));
                        analyzeBasicBlockAndSuccessors(brInst->getSuccessor(1));
                    }
                    else if (brInst->getNumSuccessors() == 1)
                    {
                        analyzeBasicBlockAndSuccessors(brInst->getSuccessor(0));
                    }
                }
            }
        }

        CallGraphBuilder() : FunctionPass(ID) {}

        bool runOnFunction(Function &F) override
        {
            int flags = 0;
            LI = &getAnalysis<LoopInfoWrapperPass>().getLoopInfo();
            bool modified = false;
            std::string protoContent = "";
            std::ofstream file("./template.proto", std::ios_base::app); // Open in append mode
            if (!file.is_open()) {
                std::cerr << "Failed to open file for appending.\n";
                return 0;
            }

            std::vector<SyscallInfo> syscalls;
            bool isInLoop = false;
            LoopInfoDetails loopInfo(-1);

            for (auto &BB : F)
            {
                for (auto &I : BB)
                {
                    if (auto *SI = dyn_cast<SwitchInst>(&I))
                    {
                        protoContent+="message Command {\n";
                        protoContent+="   oneof cmd {\n";
                        int caseCounter=1;
                        for (auto Case : SI->cases())
                        {
                            protoContent+="      Packet package_"+ std::to_string(caseCounter) +" = "+ std::to_string(caseCounter++) +";\n";
                            analyzeBasicBlockAndSuccessors(Case.getCaseSuccessor());
                        }
                        protoContent+="   }\n\n";
                        protoContent+="}\n\n";
                    }
                    if (auto *callInst = dyn_cast<CallInst>(&I))
                    {
                        Function *callee = callInst->getCalledFunction();
                        if (callee && !callee->isIntrinsic())
                        {
                            std::string calleeName = callee->getName().str();
                            if (calleeName == "printf" || calleeName == "malloc" || calleeName == "free" || calleeName == "close" || callee->getName().startswith("llvm") || calleeName == "perror")
                            {
                                continue;
                            }
                            SyscallInfo syscallInfo(calleeName);
                            for (unsigned argIdx = 0; argIdx < callInst->getNumOperands() - 1; ++argIdx) // get all arguments
                            {
                                auto *arg = callInst->getArgOperand(argIdx);
                                if (auto *argInst = dyn_cast<Instruction>(arg))
                                {
                                    for (unsigned j = 0; j < argInst->getNumOperands(); ++j)//get Name
                                    {
                                        Value *operand = argInst->getOperand(j);
                                        for (auto &funcArg : F.args())
                                        {
                                            if (operand->getName().contains(".addr") && operand->getName().contains(funcArg.getName()))
                                            {
                                                Module *M = F.getParent();
                                                std::string value = getFunctionCall(*M, F, funcArg.getArgNo());
                                                if(isNumber(value)){
                                                    callInst->setArgOperand(argIdx, ConstantInt::get(arg->getType(), std::stoll(value)));
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                            for (unsigned argIdx = 0; argIdx < callInst->getNumOperands() - 1; ++argIdx){
                                auto *arg = callInst->getArgOperand(argIdx);
                                syscallInfo.addArgument(getValueName(arg), getTypeString(arg), getValueRepresentation(arg));
                            }

                            syscallInfo.setReturn(getTypeString(callInst), getReturnValue(callInst));
                            if (LI->getLoopFor(&BB))
                            {
                                if (visitedBlocks.find(&BB) != visitedBlocks.end())
                                {
                                    json syscallJsonObj = {
                                        {"syscall", syscallInfo.toJson()}};
                                    swicthItems.push_back(syscallJsonObj);
                                    flags = 1;
                                }
                                else
                                {
                                    loopInfo.addItem(syscallInfo);
                                }
                            }

                            else
                            {
                                syscalls.push_back(syscallInfo);
                            }
                        }
                    }
                }
            }
            functionSyscalls[&F] = syscalls;



            if (flags == 1)
            {
                json syscallJsonObj = {
                    {"one_of_item", swicthItems}};

                loopInfo.addSwitchItem(syscallJsonObj);
                loopDetails[&F] = loopInfo;

                //### To be Fixed ###
                //build input protobuf message
                protoContent+="message FuzzInput {\n   ";
                protoContent+="repeated ";
                protoContent+="Command commands = 1;\n";
                protoContent+="}\n\n";
            }
            else
            {
                if (loopInfo.hasItems())
                {
                    loopDetails[&F] = loopInfo;
                    
                   
                }
            }
            file << protoContent;
            file.close();

            return false;
        }
        std::string getFunctionCall(Module &M, Function &FF, int argIndex = 0)
        {
            for (auto &F : M)
            {
                for (auto &BB : F)
                {
                    for (auto &I : BB)
                    {
                        if (auto *callIns = dyn_cast<CallInst>(&I))
                        {
                            Function *callee = callIns->getCalledFunction();
                            if (callee && callee->getName() == FF.getName())
                            {
                                // Check if the argument index is within bounds
                                if (argIndex < callIns->getNumOperands())
                                {
                                    Value *arg = callIns->getArgOperand(argIndex);
                                    if (auto *constInt = dyn_cast<ConstantInt>(arg))
                                    {
                                        return std::to_string(constInt->getZExtValue());
                                    }
                                    else if (Instruction *ins = dyn_cast<Instruction>(arg))
                                    {
                                        for (unsigned j = 0; j < ins->getNumOperands(); ++j)
                                        {
                                            Value *operand = ins->getOperand(j);
                                            // errs() << *operand << "\n";
                                            if (operand->getName().contains(".addr"))
                                            {
                                                // If the operand is a .addr, then make a recursive call
                                                Function *functionToCheck = ins->getFunction();
                                                if (functionToCheck)
                                                {
                                                    return getFunctionCall(M, *functionToCheck, j);
                                                }
                                            }
                                            else
                                            {
                                                return operand->getName().str();
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }

            return ""; // No matching call found, or the provided index is out of range
        }
        std::string getCalledRefs(llvm::Value *value)
        {
            if (!value)
            {
                return "-";
            }
            std::string name;
            if (ConstantInt *ci = dyn_cast<ConstantInt>(value)) // if is ConstantInt
            {
                name = "\\[" + std::to_string(ci->getZExtValue()) + "\\]-";
                return name;
            }
            else
            {
                auto ins = dyn_cast<Instruction>(value);
                // todo: Query static values recursively.
                return ".*-";
            }
        }
        std::string getArgRefs(llvm::Value *value) // Check the parameter cross-reference to see if it is the return value of a function
        {
            if (!value)
            {
                return "";
            }
            std::string name;
            auto user = value->users();
            for (auto u : user)
            {
                StoreInst *iu = dyn_cast<StoreInst>(u);
                if (iu)
                {
                    CallInst *CalledFunction = dyn_cast<CallInst>(iu->getValueOperand());
                    if (CalledFunction) // If it is the return value of a function
                    {
                        for (int i = 0; i < CalledFunction->getNumOperands() - 1; i++) // Traverse all parameters to recursively query static values
                        {
                            name += getCalledRefs(CalledFunction->getArgOperand(i));
                        }
                        size_t lastCommaPos = name.find_last_of('-');
                        if (lastCommaPos != std::string::npos)
                        {
                            name.erase(lastCommaPos, 1);
                        }
                        return CalledFunction->getCalledFunction()->getName().str() + "-" + name;
                    }
                }
            }
            return "";
        }
        std::string getValueName(llvm::Value *value) // get arg name
        {
            std::string argName;
            llvm::raw_string_ostream rso(argName);
            value->print(rso);
            rso.flush();
            auto ins = dyn_cast<Instruction>(value);
            if (ins)
            {
                if (ins->getOpcode() == Instruction::Load) // load instruction
                {
                    auto name = (ins->getOperand(0))->getName().str();
                    return name;
                }
                else if (ins->getOpcode() == Instruction::ZExt) // ZExt instruction
                {
                    auto i0 = ins->getOperand(0);
                    if (isa<Instruction>(i0))
                    {
                        auto i1 = dyn_cast<Instruction>(i0);
                        if (i1->getOpcode() == Instruction::Load)
                        {
                            auto name = i1->getOperand(0)->getName().str();
                            return name;
                        }
                    }
                }
                else if (ins->getOpcode() == Instruction::BitCast) // BitCast instruction
                {
                    auto name = (ins->getOperand(0))->getName().str();
                    return name;
                }
                else if (ins->getOpcode() == Instruction::Alloca) // Alloca Instruction
                {
                    auto name = ins->getName().str();
                    return name;
                }
                else if(ins->getOpcode() == Instruction::Call){
                    std::string value = getReturnValue(ins);
                    if(value.empty()){
                        return ins->getName().str();
                    }
                    else{
                        return value;
                    }
                }
            }
            else if (isa<ConstantExpr>(value)) // if use static strings eg: "127.0.0.1"
            {
                auto inss = dyn_cast<ConstantExpr>(value);
                if (inss)
                {
                    auto variable = dyn_cast<GlobalVariable>(inss->getOperand(0));
                    return variable->getName().str();
                }
            }
            else if (!ins) // const
            {
                return "const";
            }
            return argName;
        }

        std::string getTypeString(llvm::Value *value) // get arg type
        {
            std::string typeName;
            llvm::raw_string_ostream rso(typeName);
            value->getType()->print(rso);
            rso.flush();
            auto ins = dyn_cast<Instruction>(value);
            if (isa<ConstantExpr>(value))
            {
                auto inss = dyn_cast<ConstantExpr>(value);
                if (inss)
                {
                    auto variable = dyn_cast<GlobalVariable>(inss->getOperand(0));
                    if (isa<ConstantDataArray>(variable->getInitializer()))
                    {
                        return "string";
                    }
                }
            }
            if (!ins)
            {
                return "const";
            }
            return typeName;
        }

        std::string getValueRepresentation(llvm::Value *value) // get arg content
        {
            std::string valueRep;
            llvm::raw_string_ostream rso(valueRep);
            value->print(rso);
            rso.flush();
            if (isa<ConstantExpr>(value))
            {
                auto constExpr = dyn_cast<ConstantExpr>(value);
                if (constExpr->getOpcode() == Instruction::GetElementPtr)
                {
                    if (isa<GlobalVariable>(constExpr->getOperand(0)))
                    {
                        auto var = dyn_cast<GlobalVariable>(constExpr->getOperand(0));
                        auto a5 = dyn_cast<ConstantDataArray>(var->getInitializer());
                        if (a5)
                        {
                            std::string testString;
                            testString = a5->getAsString().str();
                            return testString;
                        }
                    }
                }
            }
            if (isa<ConstantInt>(value))
            {
                auto constExpr = dyn_cast<ConstantInt>(value);
                return std::to_string(constExpr->getZExtValue());
            }
            else if (isa<ConstantPointerNull>(value))
            {
                return "null";
            }
            else
            {
                auto ins = dyn_cast<Instruction>(value);
                if (ins)
                {
                    if (ins->getOpcode() == Instruction::Load) // load instruction
                    {
                        auto value = (ins->getOperand(0))->getName().str();
                        value = getArgRefs(ins->getOperand(0)).length() > 0 ? getArgRefs((ins->getOperand(0))) : "None";
                        return value;
                    }
                    else if (ins->getOpcode() == Instruction::ZExt) // ZExt instruction
                    {
                        auto i0 = ins->getOperand(0);
                        if (isa<Instruction>(i0))
                        {
                            auto i1 = dyn_cast<Instruction>(i0);
                            if (i1->getOpcode() == Instruction::Load)
                            {
                                auto value = i1->getOperand(0)->getName().str();
                                value = getArgRefs(i1->getOperand(0)).length() > 0 ? getArgRefs(ins) : "None";
                                return value;
                            }
                        }
                    }
                    else if (ins->getOpcode() == Instruction::BitCast) // BitCast instruction
                    {
                        auto value = (ins->getOperand(0))->getName().str();
                        value = getArgRefs(ins->getOperand(0)).length() > 0 ? getArgRefs(ins) : "None";
                        return value;
                    }
                    else if (ins->getOpcode() == Instruction::Alloca) // Alloca Instruction
                    {
                        auto value = ins->getName().str();
                        value = getArgRefs(ins).length() > 0 ? getArgRefs(ins) : "None";
                        return value;
                    }
                }
                return "None";
            }
        }
        std::string getReturnValue(llvm::Value *value) // get arg content
        {
            std::string valueRep;
            llvm::raw_string_ostream rso(valueRep);
            value->print(rso);
            rso.flush();
            auto callIns = dyn_cast<CallInst>(value);
            for (auto user : callIns->users()) // refs to callIns
            {
                if (StoreInst *storeInst = dyn_cast<StoreInst>(user))
                {
                    Value *storedTo = storeInst->getPointerOperand();
                    if (storedTo->hasName())
                    {
                        return storedTo->getName().str();
                    }
                }
            }
            return "";
        }

        void getAnalysisUsage(AnalysisUsage &AU) const override
        {
            AU.addRequired<LoopInfoWrapperPass>();
            AU.setPreservesAll();
        }
        void getSyscall(json &input, json &output) // Recursively extract the functionCall of a custom function
        {
            for (json &item : input)
            {
                if (item.contains("syscall"))
                {
                    std::string calledFunctionName = item["syscall"]["name"];
                    if (syscallMap.find(calledFunctionName) != syscallMap.end())
                    {
                        getSyscall(syscallMap[calledFunctionName]["syscall_info"], output);
                    }
                    else
                    {
                        output.push_back(item);
                    }
                }
                else
                {
                    output.push_back(item);
                }
            }
        }
        void processLoopItem(json &input, json &output) // Process the part containing loop_item and recursively extract the FunctionCall in the custom function
        {
            json newItem = input;
            for (json &item : newItem)
            {
                if (item.contains("loop_item"))
                {
                    for (json &loopItem : item["loop_item"])
                    {
                        if (loopItem.contains("one_of_item")) // If it contains one_of_item, recursively extract
                        {
                            for (json &switchItem : loopItem["one_of_item"])
                            {
                                if (switchItem.contains("syscall"))
                                {
                                    std::string calledFunctionName = switchItem["syscall"]["name"];
                                    if (syscallMap.find(calledFunctionName) != syscallMap.end())
                                    {
                                        getSyscall(syscallMap[calledFunctionName]["syscall_info"], output);
                                    }
                                }
                            }

                            loopItem["one_of_item"] = output;
                        }
                        else if (loopItem.contains("syscall")) // If it does not contain one_of_item
                        {
                            std::string calledFunctionName = loopItem["syscall"]["name"];
                            if (syscallMap.find(calledFunctionName) != syscallMap.end())
                            {
                                getSyscall(syscallMap[calledFunctionName]["syscall_info"], output);
                            }
                            loopItem["syscall"] = output;
                        }
                    }
                }
            }
            output = newItem;
        }
        std::vector<std::string> matchSyscall(const std::string &funcName, std::string valuePattern = "")
        {
            std::string fileName = "./syz-features/struct.txt";
            std::ifstream inFile(fileName);
            if (!inFile.is_open())
            {
                std::cerr << "Unable to open file: " << fileName << std::endl;
                return {};
            }
            std::string line;
            std::regex pattern("^" + funcName + "\\$([\\w-]+).*"); // Regex pattern with capturing group for variant
            std::vector<std::string> retFunc = {};
            while (std::getline(inFile, line))
            {
                std::smatch match;
                if (std::regex_search(line, match, pattern))
                {
                    std::regex mpattern(valuePattern);
                    std::string ll = match[0].str();
                    std::smatch mm;
                    if (std::regex_search(ll, mm, mpattern))
                    {
                        // errs() << "Matched: " << funcName + '$' + match[1].str() << "\n";
                        if (std::find(retFunc.begin(), retFunc.end(), funcName) == retFunc.end())
                        {
                            retFunc.push_back(funcName + '$' + match[1].str());
                        }
                    }
                }
            }
            inFile.close();
            return retFunc;
        }
        void processItem(json &item)
        {
            if (!item.contains("syscall"))
                return;

            json args = item["syscall"]["args"];
            std::string funcName = item["syscall"]["name"];
            std::vector<std::string> funcList;
            std::vector<std::string> newFunc;
            for (json &arg : args)
            {
                std::string value = arg["value"];
                if (funcName == "sendto")
                {
                    funcName = "sendmsg";
                }
                if (value.find("[") != std::string::npos)
                {
                    newFunc = matchSyscall(funcName, value);
                }
                for (auto &f : newFunc)
                {
                    if (std::find(funcList.begin(), funcList.end(), f) == funcList.end())
                    {
                        funcList.push_back(f);
                    }
                }
            }
            if (funcList.empty())
            {
                funcList.push_back(funcName); // Retain original function name if no matches
            }
            json oneOf = {{"one_of", funcList}};
            item["syscall"]["name"] = oneOf;
        }

        void parserJson(json &input, json &output)
        {
            output = input; // Work on a copy to preserve input
            for (json &item : output)
            {
                processItem(item);

                if (item.contains("loop_item"))
                {
                    for (json &loopItem : item["loop_item"])
                    {
                        processItem(loopItem);

                        if (loopItem.contains("one_of_item"))
                        {
                            for (json &switchItem : loopItem["one_of_item"])
                            {
                                processItem(switchItem);
                            }
                        }
                    }
                }
            }
        }
        bool doFinalization(Module &M) override
        {
            json finalJson = json::array();

            for (const auto &funcSyscallEntry : functionSyscalls)
            {
                json funcJson = json::array();
                const Function *func = funcSyscallEntry.first;

                for (const SyscallInfo &syscall : funcSyscallEntry.second)
                {
                    json syscallJsonObj = {
                        {"syscall", syscall.toJson()}};

                    funcJson.push_back(syscallJsonObj);
                }

                auto loopEntry = loopDetails.find(func);
                if (loopEntry != loopDetails.end())
                {
                    const LoopInfoDetails &loopInfo = loopEntry->second;
                    funcJson.push_back(loopInfo.toJson());
                }
                functionNames.insert(func->getName().str());
                json functionJsonObj = {
                    {"Function", func->getName().str()},
                    {"syscall_info", funcJson}};
                finalJson.push_back(functionJsonObj);
            }

            std::string jsonString = finalJson.dump(4);
            json inputJson = json::parse(jsonString);
            json outputJson = json::array();
            json loopItemJson = json::array();
            for (const auto &funcItem : inputJson)
            {
                std::string funcName = funcItem["Function"];
                syscallMap[funcName] = funcItem;
            }

            getSyscall(syscallMap["main"]["syscall_info"], outputJson);
            processLoopItem(outputJson, loopItemJson);
            parserJson(loopItemJson, outputJson);
            json functionJsonObj = {
                {"syscall_info", outputJson}};
            std::string filename = "syscall_analysis.json";
            std::ofstream outFile(filename);
            if (outFile.is_open())
            {
                outFile << functionJsonObj.dump(4);
                outFile.close();
                // errs() << "JSON output saved to " << filename << "\n";
            }
            else
            {
                errs() << "Error opening file: " << filename << "\n";
            }

            return false;
        }
    };

    char CallGraphBuilder::ID = 0;
    RegisterPass<CallGraphBuilder> X("template", "template");
}