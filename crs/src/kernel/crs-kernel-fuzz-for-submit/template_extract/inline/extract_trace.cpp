#include "llvm/IR/BasicBlock.h"
#include "llvm/IR/Function.h"
#include "llvm/IR/Instruction.h"
#include "llvm/IR/Module.h"
#include "llvm/Pass.h"
#include "llvm/Support/raw_ostream.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/Path.h"

#include <set>
#include <vector>
#include <string>
#include <fstream>

using namespace llvm;

namespace {
struct ExecutionTracePass : public ModulePass {
    static char ID;
    ExecutionTracePass() : ModulePass(ID) {}

    bool runOnModule(Module &M) override {
        for (Function &F : M) {
            if (F.isDeclaration()) continue;  // Skip external function declarations
            // Check if the function name is "harness"
            if (F.getName() == "harness") {
                std::vector<BasicBlock*> CurrentPath;
                std::set<BasicBlock*> Visited;
                traceFunctionFromEntry(F, CurrentPath, Visited);
            }
        }
        return false;
    }

    void traceFunctionFromEntry(Function &F, std::vector<BasicBlock*> &CurrentPath, std::set<BasicBlock*> &Visited) {
        BasicBlock &Entry = F.getEntryBlock();
        traceBasicBlock(Entry, CurrentPath, Visited);
    }

    void traceBasicBlock(BasicBlock &BB, std::vector<BasicBlock*> &CurrentPath, std::set<BasicBlock*> &Visited) {
        CurrentPath.push_back(&BB);
        Visited.insert(&BB);

        const Instruction *TInst = BB.getTerminator();
        if (!TInst) return;  // Safe guard if getTerminator fails

        unsigned NSucc = TInst->getNumSuccessors();
        if (NSucc == 0) {
            // We've reached a terminal block in this function; output the path.
            outputTrace(CurrentPath, BB.getParent()->getName());
        } else {
            for (unsigned i = 0; i < NSucc; ++i) {
                BasicBlock *Succ = TInst->getSuccessor(i);
                if (Visited.find(Succ) == Visited.end()) {
                    traceBasicBlock(*Succ, CurrentPath, Visited);
                }
            }
        }

        CurrentPath.pop_back();
        Visited.erase(&BB);
    }

    void outputTrace(const std::vector<BasicBlock*> &Path, StringRef FunctionName) {
        static unsigned int FileCount = 0;
        std::string Filename = "execution_traces/" + FunctionName.str() + "_trace_" + std::to_string(FileCount++) + ".txt";
        std::ofstream OutFile(Filename.c_str());
        if (!OutFile.is_open()) {
            errs() << "Failed to open file: " << Filename << "\n";
            return;
        }

        for (BasicBlock *BB : Path) {
            std::string BBName = (BB->hasName()) ? BB->getName().str() : "BB_" + std::to_string(reinterpret_cast<uintptr_t>(BB));
            OutFile << FunctionName.str() + ":" + BBName << "\n";
        }
        OutFile.close();
    }
};

char ExecutionTracePass::ID = 0;
RegisterPass<ExecutionTracePass> X("exec-trace", "Execution Trace Pass", false, false);
}
