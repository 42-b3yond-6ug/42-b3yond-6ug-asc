#include "llvm/Analysis/LoopInfo.h"
#include "llvm/IR/Function.h"
#include "llvm/IR/Instructions.h"
#include "llvm/Pass.h"
#include "llvm/Support/raw_ostream.h"
#include <nlohmann/json.hpp>
#include "llvm/Pass.h"
#include <map>
#include <set>
#include <string>
#include <vector>

using namespace llvm;
nlohmann::json j;
class SyscallInfo
{
public:
    std::string functionName;
    std::string description;
    const llvm::Instruction *inst;
    std::vector<std::string> args;

    SyscallInfo(std::string fName, std::string desc, const Instruction *in)
        : functionName(fName), description(desc), inst(in) {}

    void updateDescription(const std::string &desc)
    {
        if (description.empty())
        {
            description = desc;
        }
        else
        {
            description += " " + desc;
        }
    }

    void addArguments(const CallInst *callInst)
    {
        // errs() << callInst->getCalledFunction()->getName() << "\n";
        // errs() << callInst->getNumOperands() << "\n";
        for (unsigned i = 0, e = callInst->getNumOperands() - 1; i != e; ++i)
        {
            if (Value *arg = callInst->getArgOperand(i))
            {
                errs() << callInst->getArgOperand(i) << "\n";
                if (arg->hasName())
                {
                    args.push_back(arg->getName().str());
                }
                else
                {
                    // If argument does not have a name, represent it with its operand value
                    std::string str;
                    llvm::raw_string_ostream rso(str);
                    arg->print(rso);
                    args.push_back(rso.str());
                }
            }
        }
    }
};

namespace
{
    struct CallGraphBuilder : public FunctionPass
    {
        static char ID;
        std::vector<std::pair<std::string, std::string>> callGraph;
        LoopInfo *LI;
        std::map<BasicBlock *, int> switchCases;
        std::set<BasicBlock *> visitedBlocks;
        std::set<Instruction *> instructions;
        std::map<const Function *, std::vector<SyscallInfo>> functionSyscalls;
        CallGraphBuilder() : FunctionPass(ID) {}

        void analyzeBasicBlockAndSuccessors(BasicBlock *BB, const std::string &currentCaseLabel)
        {
            if (!BB || visitedBlocks.find(BB) != visitedBlocks.end())
            {
                return; // Base case to end recursion or block already visited
            }
            visitedBlocks.insert(BB);

            for (auto &I : *BB)
            {
                if (auto *Call = dyn_cast<CallInst>(&I))
                {
                    Function *parentFunction = BB->getParent();
                    for (SyscallInfo &syscallInfo : functionSyscalls[parentFunction])
                    {
                        if (syscallInfo.inst == &I && instructions.find(&I) == instructions.end())
                        {
                            instructions.insert(&I);
                            syscallInfo.updateDescription(currentCaseLabel);
                            break;
                        }
                    }
                }
                else if (auto *brInst = dyn_cast<BranchInst>(&I))
                {
                    if (brInst->isConditional())
                    {
                        analyzeBasicBlockAndSuccessors(brInst->getSuccessor(0), currentCaseLabel);
                        analyzeBasicBlockAndSuccessors(brInst->getSuccessor(1), currentCaseLabel);
                    }
                    else if (brInst->getNumSuccessors() == 1)
                    {
                        analyzeBasicBlockAndSuccessors(brInst->getSuccessor(0), currentCaseLabel);
                    }
                }
            }
        }

        bool runOnFunction(Function &F) override
        {
            LI = &getAnalysis<LoopInfoWrapperPass>().getLoopInfo();

            // First pass over the function to find all switch cases
            for (auto &BB : F)
            {
                for (auto &I : BB)
                {
                    if (auto *SI = dyn_cast<SwitchInst>(&I))
                    {
                        for (auto Case : SI->cases())
                        {
                            const BasicBlock *CaseBB = Case.getCaseSuccessor();
                            auto *CaseVal = cast<ConstantInt>(Case.getCaseValue());
                            switchCases[const_cast<BasicBlock *>(CaseBB)] = CaseVal->getSExtValue();
                        }
                    }
                }
            }
            for (auto &BB : F)
            {
                std::string functionName = F.getName().str();
                for (auto &I : BB)
                {
                    if (auto *callInst = dyn_cast<CallInst>(&I))
                    {
                        Function *callee = callInst->getCalledFunction();
                        if (callee)
                        {
                            std::string calleeName = callee->getName().str();
                            if (calleeName == "printf" || calleeName == "puts" ||
                                callee->getName().startswith("llvm") ||
                                calleeName == "malloc" || calleeName == "free")
                                continue;

                            SyscallInfo syscallInfo(functionName, "", callInst);
                            syscallInfo.addArguments(callInst);

                            if (LI->getLoopFor(&BB))
                            {
                                syscallInfo.updateDescription("in loop");
                            }

                            functionSyscalls[&F].push_back(syscallInfo);
                        }
                    }
                }
            }

            // Second pass to analyze function calls, in BB involved in a switch case
            for (auto &casePair : switchCases)
            {
                visitedBlocks.clear(); // Clear visited blocks before the new traversal
                std::string currentCaseLabel = "(Case " + std::to_string(casePair.second) + ")";
                analyzeBasicBlockAndSuccessors(casePair.first, currentCaseLabel);
            }

            return false;
        }

        void getAnalysisUsage(AnalysisUsage &AU) const override
        {
            AU.addRequired<LoopInfoWrapperPass>();
            AU.setPreservesAll();
        }

        bool doFinalization(Module &M) override
        {
            return false;
        }
    };

    char CallGraphBuilder::ID = 0;
    RegisterPass<CallGraphBuilder> X("template", "Build call graph with loop/switch annotations");
}