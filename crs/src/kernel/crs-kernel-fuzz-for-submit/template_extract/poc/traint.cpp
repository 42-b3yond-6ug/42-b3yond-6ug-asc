#include "llvm/Analysis/LoopInfo.h"
#include "llvm/IR/Function.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/Pass.h"
#include "llvm/Support/raw_ostream.h"
#include <nlohmann/json.hpp>
#include <map>
#include <set>
#include <string>
#include <vector>
#include <fstream>
#include <iostream>
#include <unordered_map>
#include <vector>

using namespace llvm;

namespace
{
    struct TestTranit : public FunctionPass
    {
        static char ID;
        TestTranit() : FunctionPass(ID){};

        bool runOnFunction(Function &F) override
        {
            errs() << "=============" << F.getName() << "=============\n";
            for (auto &BB : F)
            {
                for (auto &I : BB)
                {
                    if (auto *callIns = dyn_cast<CallInst>(&I))
                    {
                        Function *callee = callIns->getCalledFunction();
                        if (callee && callee->getName() == "socket")
                        {
                            for (unsigned i = 0; i < callIns->getNumOperands() - 1; ++i)
                            {
                                Value *arg = callIns->getArgOperand(i);
                                if (auto *argInst = dyn_cast<Instruction>(arg))
                                {
                                    for (unsigned j = 0; j < argInst->getNumOperands(); ++j) // if is Insturction
                                    {
                                        Value *operand = argInst->getOperand(j); // 遍历operand
                                        for (auto &funcArg : F.args())
                                        {
                                            if (operand->getName().contains(".addr") && operand->getName().contains(funcArg.getName()))
                                            {
                                                Module *M = F.getParent();
                                                errs() << getFunctionCall(*M, F, funcArg.getArgNo()) << "\n";
                                            }
                                        }
                                    }
                                }
                                else if (auto *constInt = dyn_cast<ConstantInt>(arg))
                                {
                                    errs() << constInt->getZExtValue() << "\n";
                                }
                            }
                        }
                    }
                }
            }

            return false; // Indicating that the function was not modified by this pass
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
                                            errs() << *operand << "\n";
                                            if (operand->getName().contains(".addr"))
                                            {
                                                // If the operand is a .addr, then make a recursive call
                                                Function *functionToCheck = ins->getFunction();
                                                if (functionToCheck)
                                                {
                                                    return getFunctionCall(M,*functionToCheck, j);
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
    };
    char TestTranit::ID = 0;
    RegisterPass<TestTranit> X("traint", "template");
}
