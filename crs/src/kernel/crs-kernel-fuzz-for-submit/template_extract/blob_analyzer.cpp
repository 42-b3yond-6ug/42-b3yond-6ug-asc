#include "llvm/Analysis/LoopInfo.h"
#include "llvm/IR/Function.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/Pass.h"
#include "llvm/Support/raw_ostream.h"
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

using namespace llvm;

bool isInteger(const std::string& s) {
    std::istringstream iss(s);
    int temp;
    return iss >> temp && iss.eof();
}

struct messageField{
    std::string name;
    std::string size;
    std::string offset;

    messageField(std::string name, std::string size, std::string offset)
        : name(name), size(size), offset(offset) {}

    // To be Fix
    int getDynamicOffset() const {
        std::istringstream iss(offset);
        std::string number;
        int sum = 0;

        while (std::getline(iss, number, '+')) {
            if (!isInteger(number)) {
                // Midas: This is just a hacky way to do it by assuming indices are constants across all usages of it in a single switch case
                // This is probably not always the case, but I have NO IDEA how to do an analysis that can keep track of indices' values
                // Because they all exists in a loop, a traditional DFA would just loop forever
                sum += 1000;
            } else {
                sum += stoi(number);
            }
        }

        return sum;
    }
};
bool sortByOffset(const messageField& a, const messageField& b) {
    // Assume that when a field's size is not a number, it will be a buffer
    // and buffer always goes at the end of a command
    if (!isInteger(a.size)) {
        return false;
    }
    if (!isInteger(b.size)) {
        return true;
    }
    // Assume that fields in each switch case shares the same initial index
    // Therefore, string comparison is possible
    return a.getDynamicOffset() < b.getDynamicOffset();
}

class BlobDependentVar {
public:
    Value* val;
    std::string name;
    std::string size;
    std::string offset;

    BlobDependentVar(Value* val, std::string name, std::string size, std::string offset)
        : val(val), name(name), size(size), offset(offset) {}

    bool operator==(const BlobDependentVar& other) const {
        return (val == other.val) && (name == other.name) && (size == other.size) && (offset == other.offset);
    }
    bool operator<(const BlobDependentVar& other) const {
        // if (offset != other.offset) {
        //     return offset < other.offset;
        // }
        if (val != other.val) {
            return val < other.val;
        }
        if (name != other.name) {
            return name < other.name;
        }
        return size < other.size;
    }
};

bool isNumber(const std::string &str);
bool isNumber(const std::string &str)
{
    return !str.empty() && std::all_of(str.begin(), str.end(), ::isdigit);
}

std::string removeSubstring(std::string str, const std::string& substr) {
    size_t pos = str.find(substr);
    while (pos != std::string::npos) {
        str.erase(pos, substr.length());
        pos = str.find(substr, pos); // Find the next occurrence
    }
    return str;
}

std::string cleanVarName(std::string str) {
    return removeSubstring(removeSubstring(str, ".i"), ".addr");
}

std::string cleanOffset(std::string str) {
    return removeSubstring(removeSubstring(str, "+0"), "-0");
}

namespace
{
    struct BlobAnalyzerPass : public FunctionPass
    {
        static char ID;
        LoopInfo *loopInfo;
        SwitchInst* switchCommand;
        std::vector<std::set<BasicBlock *>> switchBlockSets;

        std::set<Instruction *> workList;
        std::map<Instruction *, std::set<BlobDependentVar>> genSets;
        std::map<Instruction *, std::set<BlobDependentVar>> killSets;
        std::map<Instruction *, std::set<BlobDependentVar>> inSets;
        std::map<Instruction *, std::set<BlobDependentVar>> outSets;

        std::map<Value*, std::set<Value*>> aliasInfo;

        void getAliasInfo(Function &F) {
            // Midas: THIS IS JUST A TEMPORARY SOLUTION
            // NEED TO DO PROPER ALIAS ANALYSIS INSTEAD FOR GENERALITY
            aliasInfo.clear();
            for (auto &BB : F) {
                for (auto &I : BB) {
                    aliasInfo[&I] = std::set<Value*>();

                    std::set<std::pair<Value*, std::string>> rootVarsSrc = std::set<std::pair<Value*, std::string>>();
                    std::set<std::pair<Value*, std::string>> rootVarsDest = std::set<std::pair<Value*, std::string>>();
                    if (auto *SI = dyn_cast<StoreInst>(&I)) {
                        getRootVars(SI->getOperand(0), rootVarsSrc, "0");
                        getRootVars(SI->getOperand(1), rootVarsDest, "0");
                        for (auto src : rootVarsSrc) {
                            if (isa<AllocaInst>(src.first) && SI->getOperand(0)->getType()->isPointerTy()) {
                                for (auto dest : rootVarsDest) {
                                    aliasInfo[dest.first].insert(src.first);
                                }
                            }
                        }
                    }
                }
            }
        }

        void initSets(Function &F, Value* blob) {
            workList.clear();
            genSets.clear();
            killSets.clear();
            inSets.clear();
            outSets.clear();
            for (auto &BB : F) {
                for (auto &I : BB) {
                    workList.insert(&I);
                    genSets[&I] = std::set<BlobDependentVar>();
                    killSets[&I] = std::set<BlobDependentVar>();
                    inSets[&I] = std::set<BlobDependentVar>();
                    outSets[&I] = std::set<BlobDependentVar>();

                    if (auto *SI = dyn_cast<StoreInst>(&I)) {
                        auto *op = SI->getOperand(0);
                        if (op == blob) {
                            genSets[&I].insert(BlobDependentVar(SI->getOperand(1), "blob_data", "X", "blob"));
                        }
                    }
                }
            }
        }

        void getRootVars(Value* var, std::set<std::pair<Value*, std::string>> &rootVars, std::string offset) {
            if (!isa<Instruction>(var)) {
                if (isa<Argument>(var)) {
                    rootVars.insert(std::make_pair(var, offset));
                }
                return;
            }

            Instruction* I = dyn_cast<Instruction>(var);

            if (isa<AllocaInst>(I)) {
                rootVars.insert(std::make_pair(I, offset));
                
            } else if (auto *GEP = dyn_cast<GetElementPtrInst>(I)) {
                auto gepOffset = GEP->getOperand(1);
                std::string offsetStr;
                if (auto constOffset = dyn_cast<ConstantInt>(gepOffset)) {
                    offsetStr = std::to_string(constOffset->getZExtValue());
                } else {
                    offsetStr = getValueName(gepOffset);
                }

                getRootVars(I->getOperand(0), rootVars, offset + "+" + offsetStr);
                for (auto rootVar : rootVars) {
                    if (aliasInfo.find(rootVar.first) != aliasInfo.end()) {
                        for (auto aliasVal : aliasInfo[rootVar.first]) {
                            getRootVars(aliasVal, rootVars, offset + "+" + offsetStr);
                        }
                    }
                }

            } else if (auto *CI = dyn_cast<CallInst>(I)) {
                // Midas: Do we need to handle this?

            } else if (isa<UnaryInstruction>(I)) {
                getRootVars(I->getOperand(0), rootVars, offset);
                
            } else if (isa<BinaryOperator>(I)) {
                getRootVars(I->getOperand(0), rootVars, offset);
                getRootVars(I->getOperand(1), rootVars, offset);
            }
        }

        void computeBlobDependency(
            Function &F,
            std::map<Instruction *, std::set<BlobDependentVar>> &gen,
            std::map<Instruction *, std::set<BlobDependentVar>> &kill,
            std::map<Instruction *, std::set<BlobDependentVar>> &in,
            std::map<Instruction *, std::set<BlobDependentVar>> &out,
            std::set<Instruction *> &workList
        ) {
            while (workList.size() != 0) {
                auto I = *workList.begin();
                auto BB = I->getParent();
                workList.erase(I);
                std::set<BlobDependentVar> oldOut = out[I];
                std::set<BlobDependentVar> newInSet = std::set<BlobDependentVar>();
                std::set<BlobDependentVar> newOutSet = std::set<BlobDependentVar>();

                if (I == &(BB->front())) {
                    for (auto predBB : predecessors(BB)) {
                        auto lastInstOfPredBB = predBB->getTerminator();
                        newInSet.insert(out[lastInstOfPredBB].begin(), out[lastInstOfPredBB].end());
                    }
                } else {
                    newInSet.insert(out[I->getPrevNode()].begin(), out[I->getPrevNode()].end());
                }

                newOutSet.insert(gen[I].begin(), gen[I].end());
                for (auto inInst : newInSet) {
                    if (kill[I].find(inInst) == kill[I].end()) {
                        newOutSet.insert(inInst);
                    }
                }

                std::set<std::pair<Value*, std::string>> rootVarsSrc = std::set<std::pair<Value*, std::string>>();
                std::set<std::pair<Value*, std::string>> rootVarsDest = std::set<std::pair<Value*, std::string>>();

                if (auto *SI = dyn_cast<StoreInst>(I)) {
                    getRootVars(SI->getOperand(0), rootVarsSrc, "0");
                    getRootVars(SI->getOperand(1), rootVarsDest, "0");
                    for (auto src : rootVarsSrc) {
                        for (auto var : newInSet) {
                            if (src.first == var.val) {
                                for (auto dest : rootVarsDest) {
                                    newOutSet.insert(BlobDependentVar(dest.first, var.name, var.size, var.offset + "+" + src.second));
                                }
                            }
                        }
                    }
                    // Midas: Need to deal with KILL sets as well eventually here
                    // In case data from a different blob offset is stored in an old variable
                
                } else if (auto *CI = dyn_cast<CallInst>(I)) {
                    Function *callee = CI->getCalledFunction();
                    // Assume that all data from the blob are either used directly
                    // or copy over to other vars using `memcpy`
                    // no usage of direct dereference and assignment
                    if (callee->isIntrinsic() && callee->getName().startswith("llvm.memcpy")) {
                        getRootVars(CI->getArgOperand(1), rootVarsSrc, "0");
                        getRootVars(CI->getArgOperand(0), rootVarsDest, "0");

                        auto *size = CI->getArgOperand(2);
                        std::string sizeVal;
                        if (auto* constSize = dyn_cast<ConstantInt>(size)) {
                            sizeVal = std::to_string(constSize->getZExtValue());
                        } else {
                            sizeVal = getValueName(size);
                        }

                        for (auto src : rootVarsSrc) {
                            for (auto var : newInSet) {
                                if (var.val == src.first) {
                                    for (auto dest : rootVarsDest) {
                                        newOutSet.insert(BlobDependentVar(dest.first, getValueName(dest.first), sizeVal, var.offset + "+" + src.second));
                                    }
                                }
                            }
                        }
                    }
                    // Midas: Need to deal with KILL sets as well eventually here
                    // In case data from a different blob offset is stored in an old variable
                }
                

                if (newOutSet != oldOut) {
                    if (I == BB->getTerminator()) {
                        for (auto succBB : successors(BB)) {
                            auto firstInstOfSuccBB = &(succBB->front());
                            workList.insert(firstInstOfSuccBB);
                        }
                    } else {
                        workList.insert(I->getNextNode());
                    }
                }
                in[I] = newInSet;
                out[I] = newOutSet;
            }
        }

        void printBlobDependency(
            Function &F, 
            std::map<Instruction *, std::set<BlobDependentVar>> in, 
            std::map<Instruction *, std::set<BlobDependentVar>> out,
            std::map<Instruction *, std::set<BlobDependentVar>> gen,
            std::map<Instruction *, std::set<BlobDependentVar>> kill
        ) {
            errs() << "Function \"" << F.getName() << "\"\n";
            for (auto &BB : F) {
                for (auto &I : BB) {
                    errs() << "INSTRUCTION:   " << I << "\n***************** IN\n{\n";
                    for (auto inInst : in[&I]) {
                        errs() << "   " << *inInst.val << " " << inInst.name << " " << inInst.size << " " << inInst.offset << "\n";
                    }
                    errs() << "}\n**************************************\n***************** OUT\n{\n";
                    for (auto outInst : out[&I]) {
                        errs() << "   " << *outInst.val << " " << outInst.name << " " << outInst.size << " " << outInst.offset << "\n";
                    }
                    // errs() << "}\n**************************************\n***************** GEN\n{\n";
                    // for (auto genInst : gen[&I]) {
                    //     errs() << "   " << *genInst.val << " " << genInst.name << " " << genInst.size <<  "\n";
                    // }
                    errs() << "}\n**************************************\n\n\n\n";
                }
            }
        }

        void analyzeBasicBlockAndSuccessors(BasicBlock *rootBB, BasicBlock *BB, std::set<BasicBlock *> &blockSet)
        {
            if (!BB || (blockSet.find(BB) != blockSet.end()) || (BB == rootBB))
            {
                return;
            }
            blockSet.insert(BB);

            for (auto &I : *BB)
            {
                if (auto *brInst = dyn_cast<BranchInst>(&I))
                {
                    if (brInst->isConditional())
                    {
                        analyzeBasicBlockAndSuccessors(rootBB, brInst->getSuccessor(0), blockSet);
                        analyzeBasicBlockAndSuccessors(rootBB, brInst->getSuccessor(1), blockSet);
                    }
                    else if (brInst->getNumSuccessors() == 1)
                    {
                        analyzeBasicBlockAndSuccessors(rootBB, brInst->getSuccessor(0), blockSet);
                    }
                }
            }
        }

        BlobAnalyzerPass() : FunctionPass(ID) {}

        bool runOnFunction(Function &F) override
        {
            bool modified = false;

            loopInfo = &getAnalysis<LoopInfoWrapperPass>().getLoopInfo();

            if (F.getName().str() != "harness") {
                return false;
            }

            getAliasInfo(F);
            initSets(F, &(*F.arg_begin()));
            computeBlobDependency(F, genSets, killSets, inSets, outSets, workList);
            //printBlobDependency(F, inSets, outSets, genSets, killSets);

            // for (const auto& pair : aliasInfo) {
            //     if (pair.second.size() != 0) {
            //         errs() << *pair.first << "\n";
            //     }
            //     for (auto x : pair.second) {
            //         errs() << *x << " ";
            //     }
            // }
            // errs() << "\n";

            for (auto &BB : F)
            {
                for (auto &I : BB)
                {
                    if (auto *SI = dyn_cast<SwitchInst>(&I))
                    {
                        std::set<std::pair<Value*, std::string>> rootVars = std::set<std::pair<Value*, std::string>>();
                        getRootVars(SI->getCondition(), rootVars, "0");
                        for (auto var : inSets[&I]) {
                            // Only care about SwitchInst whose condvar is dependent on blob
                            for (auto rootVar : rootVars) {
                                if (rootVar.first == var.val) {
                                    switchCommand = SI;
                                    for (auto Case : SI->cases())
                                    {
                                        std::set<BasicBlock *> blockSet = std::set<BasicBlock *>();
                                        analyzeBasicBlockAndSuccessors(&BB, Case.getCaseSuccessor(), blockSet);
                                        switchBlockSets.push_back(blockSet);
                                    }
                                    break;
                                }
                            }
                        }
                    }
                }
            }

            std::string protoContent = "syntax = \"proto2\";\n";
            protoContent += "import \"syzkaller.proto\";\n\n";
            int commandId = 0;
            for (const auto& blockSet : switchBlockSets) {
                std::vector<messageField> fieldList;
                std::map<CallInst*, std::set<std::string>> blobDependentCalls;
                errs() << "All blob's usage in Command #" << commandId << "\n";
                for (BasicBlock* BB : blockSet) {
                    for (Instruction& I : *BB) {
                        if (auto *callInst = dyn_cast<CallInst>(&I)) {
                            Function *callee = callInst->getCalledFunction();
                            if (callee && !callee->isIntrinsic())
                            {
                                std::string calleeName = callee->getName().str();
                                if (calleeName == "printf" || calleeName == "malloc" || calleeName == "free" || calleeName == "close" || callee->getName().startswith("llvm") || calleeName == "perror")
                                {
                                    continue;
                                }
                                for (unsigned argIdx = 0; argIdx < callInst->getNumOperands() - 1; ++argIdx) // get all arguments
                                {
                                    std::set<std::pair<Value*, std::string>> rootVarsArg = std::set<std::pair<Value*, std::string>>();
                                    auto *arg = callInst->getArgOperand(argIdx);
                                    getRootVars(arg, rootVarsArg, "0");
                                    for (auto var : inSets[&I]) {
                                        for (auto rootVar : rootVarsArg) {
                                            if (var.val == rootVar.first) {
                                                if (blobDependentCalls.find(callInst) == blobDependentCalls.end()) {
                                                    blobDependentCalls[callInst] = std::set<std::string>();
                                                }
                                                std::string print = "NAME = " + cleanVarName(var.name) + " , SIZE = " + cleanVarName(var.size) + " , OFFSET = " + cleanOffset(var.offset);
                                                
                                                auto it = blobDependentCalls[callInst].find(print);
                                                if (it == blobDependentCalls[callInst].end()) {
                                                    fieldList.emplace_back(cleanVarName(var.name), cleanVarName(var.size), cleanOffset(var.offset));
                                                }
                                                
                                                blobDependentCalls[callInst].insert(print);
                                                // errs() << "Found blob dependent CallInst: " << *callInst << "\n\n";
                                                // errs() << "Depends on: " << var.name << "\n";
                                                // errs() << "Size: " << var.size << "\n";
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
                std::sort(fieldList.begin(), fieldList.end(), sortByOffset);

                for (auto it = blobDependentCalls.begin(); it != blobDependentCalls.end(); ++it) {
                    errs() << "\tSyscall `" << it->first->getCalledFunction()->getName() << "` is dependent on:\n";
                    
                    for (auto print : it->second) {
                        errs() << "\t\t" << print << "\n";
                    }
                    
                }

                // construct protobuf message
                protoContent += "message Package_" + std::to_string(commandId) + " {\n";
                int fieldId=1;
                for (auto field: fieldList){
                    protoContent += "    required ";
                    
                    if (isInteger(field.size)) {
                        int size = std::stoi(field.size);
                        protoContent += "uint"+std::to_string(size*8); // need to fix this later
                    } else {
                        protoContent += "bytes";
                    }
                    protoContent += " " + field.name +" = "+ std::to_string(fieldId++) + ";\n";
                }
                protoContent += "}\n\n";

                errs() << "\n";
                commandId++;
            }
            
            // Construct protobuf higher-level switch-case structure
            protoContent += "message Command {\n";
            protoContent += "    oneof cmd {\n";
            commandId = 0;
            for (const auto& blockSet : switchBlockSets) {
                protoContent += "        Package_" + std::to_string(commandId) + 
                                " package_" + std::to_string(commandId) + 
                                " = " + std::to_string(++commandId) + ";\n";

            }
            protoContent += "    }\n";
            protoContent += "}\n\n";

            // Construct protobuf higher-level for loop structure
            protoContent += "message FuzzInput {\n";
            int commandCountSize;
            Loop* commandLoop = loopInfo->getLoopFor(switchCommand->getParent());
            if (commandLoop) {
                BasicBlock* loopHeader = commandLoop->getHeader();
                for (Instruction& I : *loopHeader) {
                    if (auto LI = dyn_cast<LoadInst>(&I)) {
                        std::set<std::pair<Value*, std::string>> rootVars = std::set<std::pair<Value*, std::string>>();
                        getRootVars(LI->getOperand(0), rootVars, "0");
                        for (auto rootVar : rootVars) {
                            for (auto var : inSets[&I]) {
                                // Only care about Loops that ends on a blob dependent variable
                                if (rootVar.first == var.val) {
                                    commandCountSize = std::stoi(var.size);
                                    break;
                                }
                            }
                        }
                    }
                }
                protoContent += "    required uint" + std::to_string(commandCountSize*8) + " command_count = 1;\n";
                protoContent += "    repeated Command commands = 2;\n";
            }
            protoContent += "}\n\n";

            std::ofstream out("template.proto");
            out << protoContent;

            return false;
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
                else if (ins->getOpcode() == Instruction::SExt) // SExt instruction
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
                else if (ins->getOpcode() == Instruction::GetElementPtr){
                    auto name = getValueName(ins->getOperand(0));
                    std::string offsetVal;
                    if (auto *constOffset = dyn_cast<ConstantInt>(ins->getOperand(1)))
                    {
                        offsetVal = std::to_string(constOffset->getZExtValue());
                    }
                    else
                    {
                        offsetVal = getValueName(ins->getOperand(1));
                    }
                    return name;// + "+" + offsetVal;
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

        void getAnalysisUsage(AnalysisUsage &AU) const override
        {
            AU.addRequired<LoopInfoWrapperPass>();
            AU.setPreservesAll();
        }
    };

    char BlobAnalyzerPass::ID = 0;
    RegisterPass<BlobAnalyzerPass> X("blob_analyzer", "blob_analyzer");
}