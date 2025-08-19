#include "llvm/IR/IRBuilder.h"
#include "llvm/Pass.h"
#include "llvm/IR/Function.h"
#include "llvm/Support/raw_ostream.h"

using namespace llvm;

namespace {
    struct InstrumentPass : public FunctionPass {
        static char ID; // Pass identification
        InstrumentPass() : FunctionPass(ID) {}
        
        virtual bool runOnFunction(Function &F) override {
            LLVMContext &Ctx = F.getContext();
            IRBuilder<> Builder(Ctx);
            
            for (auto &BB : F) {
                Builder.SetInsertPoint(&BB, BB.getFirstInsertionPt());
                llvm::FunctionCallee putsFuncCallee = F.getParent()->getOrInsertFunction("puts", FunctionType::get(IntegerType::getInt32Ty(Ctx), PointerType::get(Type::getInt8Ty(Ctx), 0), false));

                Builder.CreateCall(putsFuncCallee, Builder.CreateGlobalStringPtr(F.getName().data()));
                
                for(auto &I : BB) {
                    if(auto *callInst = dyn_cast<CallInst>(&I)) {
                        Function *callee = callInst->getCalledFunction();
                        if (callee && callee->getName().startswith("printf")) {
                            Builder.SetInsertPoint(&I);
                            Builder.CreateCall(callee, Builder.CreateGlobalStringPtr("Instrumented printf call\n"));
                        }
                    }
                }
            }
            return true;
        }
    };
}

char InstrumentPass::ID = 0;
static RegisterPass<InstrumentPass> X("LLVMinsert", "Instrumentation Pass", false, false);