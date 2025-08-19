#include "llvm/Pass.h"
#include "llvm/IR/Function.h"
#include "llvm/IR/BasicBlock.h"
#include "llvm/IR/Instructions.h"
#include "llvm/Support/raw_ostream.h"
#include "llvm/Analysis/LoopInfo.h"

#include <map>
#include <set>
#include <string>

using namespace llvm;

namespace {
    struct GetFunctionCall : public FunctionPass {
        static char ID;
        std::map<std::string, std::set<std::string>> functionCalls;
        std::set<std::string> functionNames;
        LoopInfo *LI;
        GetFunctionCall() : FunctionPass(ID) {}

        bool runOnFunction(Function &F) override {
            std::string functionName = F.getName().str();
            
            if (functionCalls.find(functionName) == functionCalls.end()) {
                functionCalls[functionName] = std::set<std::string>();
                functionNames.insert(functionName);
            }

            for (auto &BB : F) {
                for (auto &I : BB) {
                    if (auto *callInst = dyn_cast<CallInst>(&I)) {
                        Function *callee = callInst->getCalledFunction();
                        if (callee) {
                            std::string calleeName = callee->getName().str();
                            if (calleeName == "printf" || calleeName == "puts" || callee->getName().startswith("llvm")
                                || calleeName == "malloc" || calleeName == "free"
                            )
                                continue;
                            functionCalls[functionName].insert(calleeName);
                        }
                    }
                }
            }
            // LoopInfo &LI = getAnalysis<LoopInfoWrapperPass>().getLoopInfo();
            // for (auto &L : LI) {
            //     // for (auto *BB : L->getBlocks()) {
            //     //     for (auto &I : *BB) { 
            //     //     if (auto *call = dyn_cast<CallInst>(&I)) {
            //     //         Function *calledFunction = call->getCalledFunction();
            //     //         if (calledFunction) {
            //     //         errs() << "Function " << F.getName() << " has a call to " << calledFunction->getName() << " inside loop\n"; // 输出信息
            //     //         }
            //     //     }
            //     //     }
            //     // }
            // }
    
            return false;
        }
        void printPythonDict() {
            std::function<void(std::vector<std::string>&, const std::string&)> addFunctionCalls;
            addFunctionCalls = [&](std::vector<std::string>& collectedCalls, const std::string& funcName) {
                //if not found function; return
                if (functionCalls.find(funcName) == functionCalls.end()) return;
                //if function
                for (const auto& calledFunc : functionCalls[funcName]) {
                //if syscall
                    if (functionNames.find(calledFunc) == functionNames.end()) {
                        //save syscall
                        collectedCalls.push_back(calledFunc);
                    } else {//if function; continue
                        addFunctionCalls(collectedCalls, calledFunc);
                    }
                }
            };

            std::map<std::string, std::vector<std::string>> updatedFunctionCalls;

            for (const auto& entry : functionCalls) {
                std::vector<std::string> collectedCalls;
                addFunctionCalls(collectedCalls, entry.first);
                std::reverse(collectedCalls.begin(), collectedCalls.end());
                updatedFunctionCalls[entry.first] = collectedCalls;
            }

            errs() << "{\n";
            for (const auto& entry : updatedFunctionCalls) {
                if(entry.first == "main"){
                    errs() << "  \"" << entry.first << "\": [";
                    for (const auto& syscall : entry.second) {
                        errs() << "\"" << syscall << "\", ";
                    }
                    if (!entry.second.empty()) errs() << "\b\b";
                    errs() << "],\n";
                    errs() << "}\n";
                }
            }
        }

        bool doFinalization(Module &M) override {
            printPythonDict();
            return false;
        }
    };
}

char GetFunctionCall::ID = 0;

static RegisterPass<GetFunctionCall> X("generateSyscallsJSON", "Get Function Call Pass");