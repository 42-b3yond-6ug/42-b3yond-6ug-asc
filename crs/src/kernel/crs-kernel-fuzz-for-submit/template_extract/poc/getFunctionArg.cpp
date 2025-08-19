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

        GetFunctionCall() : FunctionPass(ID) {}

        bool runOnFunction(Function &F) override {
            for (auto &BB : F) {
                for (auto &I : BB) {
                    if (auto *callInst = dyn_cast<CallInst>(&I)) {
                        Function *callee = callInst->getCalledFunction();
                        if (callee) {
                            std::string calleeName = callee->getName().str();
                            if(calleeName == "socket"){
                                int operandCount = callInst->getNumOperands() - 1;
                                errs() << operandCount << "\n";
                                for(int i = 0; i < operandCount; i++){
                                    errs() << F.getName().str() << "\n " << calleeName << ": " << *(callInst->getOperand(i)) << "\n";
                                }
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

static RegisterPass<GetFunctionCall> X("getFunctionArg", "Get Function Call Pass");