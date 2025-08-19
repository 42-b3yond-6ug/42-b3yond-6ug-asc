#include "llvm/Pass.h"
#include "llvm/IR/Function.h"
#include "llvm/Support/raw_ostream.h"
#include "llvm/IR/LegacyPassManager.h"
#include "llvm/Transforms/IPO/PassManagerBuilder.h"
#include "llvm/ADT/Statistic.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Function.h"
#include "llvm/IR/BasicBlock.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/Pass.h"
#include "llvm/Support/raw_ostream.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include "llvm/Analysis/AliasAnalysis.h"
#include "llvm/Analysis/MemoryLocation.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Analysis/OptimizationRemarkEmitter.h"
#include "llvm/IR/Dominators.h"
#include "llvm/Transforms/Utils/LoopUtils.h"
#include "llvm/Transforms/Utils/LoopPeel.h"
#include "llvm/Transforms/Utils/UnrollLoop.h"
#include "llvm/Analysis/AssumptionCache.h"
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/Analysis/ScalarEvolutionExpressions.h"
#include "llvm/Analysis/TargetTransformInfo.h"
#include <iostream>
#include <map>
#include <vector>
#include <utility>
#include <assert.h>

using namespace llvm;

namespace
{
    struct Inliner : public FunctionPass
    {
        static char ID;

        Inliner() : FunctionPass(ID) {}

        bool checkRecursion(Function &F) {
            for (auto &BB : F) {
                for (auto &I : BB) {
                    if (CallInst *CI = dyn_cast<CallInst>(&I)) {
                        Function *callee = CI->getCalledFunction();
                        // Indirect call or direct call to self
                        if (!callee || (callee->getName() == F.getName())) {
                        return true;
                        }
                    }
                }
            }
            return false;
        }


        bool runOnFunction(Function &F) override
        {
            bool modified = false;
            std::set<CallInst*> toBeInlined;
            for (auto &BB : F) {
                for (auto &I : BB) {
                    if (CallInst *CI = dyn_cast<CallInst>(&I)) {
                        Function *callee = CI->getCalledFunction();
                        if (callee && !callee->empty() &&
                            (callee->getName().str() != "harness") && 
                            !callee->getName().startswith("syz_") &&
                            !checkRecursion(*callee)) {
                            toBeInlined.insert(CI);
                        }
                    }
                }
            }
            for (auto CI : toBeInlined) {
                Function *callee = CI->getCalledFunction();
                InlineFunctionInfo IFI;
                auto inlined = InlineFunction(*CI, IFI);
                if (inlined.isSuccess()) {
                    errs() << "INLINE SUCCESSFUL:\n";
                    modified = true;
                } else {
                    errs() << "INLINE FAILED\n";
                }
                errs() << "===> Caller: " << F.getName() << "\n";
                errs() << "===> Callee: " << callee->getName() << "\n";
            }
            return modified;
        }


        void getAnalysisUsage(AnalysisUsage &AU) const override
        {
            AU.addRequired<LoopInfoWrapperPass>();
            AU.setPreservesAll();
        }
    };

    char Inliner::ID = 0;
    RegisterPass<Inliner> X("inliner", "inliner");
}