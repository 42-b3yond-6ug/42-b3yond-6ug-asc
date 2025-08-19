#include "llvm/Pass.h"
#include "llvm/IR/Function.h"
#include "llvm/IR/BasicBlock.h"
#include "llvm/IR/Instructions.h"
#include "llvm/Support/raw_ostream.h"

#include <set>

using namespace llvm;

namespace {
    struct GetFunctionCall : public FunctionPass {
        static char ID;
        std::set<std::string> calledFunctions;

        GetFunctionCall() : FunctionPass(ID) {}

        bool runOnFunction(Function &F) override {
            errs() << "FunctionName: ";
            std::string functionName = F.getName().str();
            errs().write_escaped(functionName) << '\n';
            if(calledFunctions.find(functionName) == calledFunctions.end()){
                calledFunctions.insert(functionName);
            }

            for (auto &BB : F) {
                for (auto &I : BB) {
                    if (auto *callInst = dyn_cast<CallInst>(&I)) {
                        Function *callee = callInst->getCalledFunction();
                        if (callee) {
                            std::string calleeName = callee->getName().str();
                            if (calleeName == "printf" || calleeName == "puts" || callee->getName().startswith("llvm"))
                                continue; // Use 'continue' instead of 'Pass', which is not a valid C++ statement.

                            // Check if we have already seen this function name
                            if (calledFunctions.find(calleeName) == calledFunctions.end()) {
                                // calledFunctions.insert(calleeName);
                                errs() << "MayBeFunctionCall: " << calleeName << "\n";
                            }
                        }
                    }
                }
            }
            return false;
        }
    };
}

char GetFunctionCall::ID = 0;

// LLVM's static registration machinery
static RegisterPass<GetFunctionCall> X("getFunctionCall", "Get Function Call Pass");