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
#include <sstream>
#include "llvm/IR/BasicBlock.h"
#include "llvm/IR/GetElementPtrTypeIterator.h"
#include "llvm/Support/raw_ostream.h"
#include "llvm/IR/InstrTypes.h"
#include <z3++.h>
#include <stdlib.h>
#include <unistd.h>
#include <fcntl.h>
#include <pthread.h>
#include <sys/types.h>
#include <sys/mman.h>
#include <unordered_set>
#include <sys/wait.h>
#include "llvm/IR/Dominators.h"
#include <llvm/Support/FileSystem.h>
#include "llvm/IR/IRBuilder.h"
#include <csignal>
#include "json.hpp"

#include "syz-analyzer.h"

using json = nlohmann::json;

using namespace llvm;
using namespace z3;

#define OFFSET_MAGIC 1337

#define MAX_PROCESSES 16
#define UNROLL_LIMIT 4
#define SHM_NAME "/my_shm"

pthread_mutex_t *mutex;
pthread_cond_t *cond_var;
int *active_process_count;

std::unordered_set<std::string> syscallDic = {
    "syscall",
    "fcntl", "accept", "close", "getsockabname", "lsetxattr",
    "setsockopt", "ioprio_get", "ioprio_set", "msgctl", "connect",
    "read", "ioctl", "semctl", "unlinkat", "quotactl_fd", "waitid",
    "write", "io_uring_register", "fsconfig", "recvmmsg", "mkdirat",
    "setxattr", "sysfs", "recvfrom", "pipe2", "landlock_add_rule",
    "mknod", "mknodat", "mmap", "modify_ldt", "ptrace", "sendto",
    "shmctl", "keyctl", "bind", "bpf", "getsockopt", "shmget",
    "sendmmsg", "kcmp", "fsetxattr", "add_key", "semget", "seccomp",
    "accept4", "getpeername", "epoll_ctl", "arch_prctl", "msgget",
    "perf_event_open", "quotactl", "recvmsg", "sendmsg", "prctl", "open", "socket"
};

void signalHandler(int signum) {
    std::cout << "crash handling ...\n";
    pthread_mutex_lock(mutex);
    (*active_process_count)--;
    pthread_cond_signal(cond_var);
    pthread_mutex_unlock(mutex);
    exit(-1);
}

#if DEBUG
    #define TRAVERSE(targetBlock, prevBlock, context, solver, symbolicVars, symbolicMem, currentPath, loopUnrollCount) \
        prevBlock_ = prevBlock; \
        pid_t pid = fork(); \
        if (pid == 0) { \
            std::vector<BasicBlock*> newPath(currentPath);\
            std::map<Loop*, int> newLoopUnrollCount(loopUnrollCount);\
            traverse(targetBlock, context, solver, symbolicVars, symbolicMem, newPath, newLoopUnrollCount); \
            exit(0); \
        } else { \
            int status; \
            wait(&status); \
        }
#else 
    #define TRAVERSE(targetBlock, prevBlock, context, solver, symbolicVars, symbolicMem, currentPath, loopUnrollCount) \
        prevBlock_ = prevBlock; \
        pid_t pid = fork(); \
        if (pid == 0) { \
            pthread_mutex_lock(mutex); \
            while (*active_process_count >= MAX_PROCESSES) { \
                pthread_cond_wait(cond_var, mutex); \
            } \
            (*active_process_count)++; \
            pthread_mutex_unlock(mutex); \
            std::vector<BasicBlock*> newPath(currentPath);\
            std::map<Loop*, int> newLoopUnrollCount(loopUnrollCount);\
            traverse(targetBlock, context, solver, symbolicVars, symbolicMem, newPath, newLoopUnrollCount); \
            pthread_mutex_lock(mutex); \
            (*active_process_count)--; \
            pthread_cond_signal(cond_var); \
            pthread_mutex_unlock(mutex); \
            exit(0); \
        }
#endif

namespace
{
    struct TraceGeneratorPass : public FunctionPass
    {
        static char ID;
        static int g_ptr_cnt;
        static int g_unnamed_cnt;

        Module *M_;
        LoopInfo *LI_;
        uint64_t PTR_BIT_;
        uint64_t VALUE_BIT_;

        SyscallMatcher matcher_;
        BasicBlock *prevBlock_ = nullptr;
        std::set<Loop*> inputRelatedLoops_;
        std::set<Value *> inputRelatedValues_;

        TraceGeneratorPass() : FunctionPass(ID) {}

        // get loop info
        void getAnalysisUsage(AnalysisUsage &AU) const override {
            AU.addRequired<LoopInfoWrapperPass>();
        }

        void dumpTraces(std::map<Value *, expr> symbolicVars, expr symbolicMem, std::vector<BasicBlock*> currentPath) {
            pid_t pid = getpid();
            std::string fileName = std::string(OUTPUT_DIR)+ "trace_debug_" + std::to_string(pid) + ".txt";
            std::error_code EC;
            raw_fd_ostream file(fileName, EC, sys::fs::OF_Text);
            if (EC) {
                errs() << "Could not open file: " << EC.message() << "\n";
                return;
            }
            
            for (const BasicBlock* BB : currentPath) {
                file << *BB << "\n";
            }
            file << "\nSymbolic vars:\n";
            for (auto &kv : symbolicVars) {
                expr valExpr = kv.second;
                file << "inst:\n" << *kv.first << "\nexpr:\n" << kv.second.to_string() << "\n\n";
            }
            file << "\nSymbolic mem:\n" << symbolicMem.to_string() << "\n";

            file << "\nStructs:\n";
            for (auto &kv : memStructs) {
                file << "Name: " << kv.first << "\n";
                for (auto &kv2 : kv.second) {
                    file << "\tOffset: " << kv2.first << "\n";
                    file << "\tValue: ";
                    //dumpValue(file, kv2.second);
                    file << "\n";
                }
                file << "\n";
            }
            

            file << "\nSyscalls:\n";
            for (auto x : syscalls) {
                dumpCall(file, x);
                file << "\n";
            }
            file.close();
        }

        // Print a string to file in forms of:
        // - Constant number -> output as 1, 2, 3, ...
        // - The return of another call -> recursively output as another func_name(arg0, arg1, ...)
        // - A struct ptr -> output as struct{offset0 : value0, offset1 : value1, ...}
        //                   offsets are integers
        //                   values can recursively be any of the listed types
        // - An unknown value -> output as *
        void dumpValue(raw_fd_ostream &file, MyValue myvalue) {
            if (myvalue.type == "const") {
                file << std::to_string(myvalue.value);
            } else if (myvalue.type == "var") {
                file << "field_" << std::to_string(myvalue.blobOffset);
            } else if (myvalue.type == "sizeof") {
                file << "field_" << std::to_string(myvalue.blobOffset) << "[sizeof = field_" << std::to_string(myvalue.value) << "]";
            } else if (myvalue.type == "resource") {
                dumpCall(file, myvalue.fcs[0]);
            } else if (myvalue.type == "ptr") {
                file << "ptr{";
                for (auto &kv : myvalue.valueMap) {
                    if (kv.first != myvalue.valueMap.begin()->first) {
                        file << ", ";
                    }
                    file << std::to_string(kv.first) << " : ";
                    dumpValue(file, kv.second);
                }
                file << "}";
            } else if (myvalue.type == "unknown") {
                file << "*";
            } else {
                file << "unhandled type: " << myvalue.type;
            }
            
            if (myvalue.size != -1) {
                file << " <size = " << myvalue.size << ">";
            }
            if (myvalue.blobOffset != -1) {
                file << " <blobOffset = " << myvalue.blobOffset << ">";
            }
        }

        // Print a string to file in the form of func_name(arg0, arg1, arg2, ...)
        void dumpCall(raw_fd_ostream &file, MyFunctionCall myfc) {
            file << myfc.functionName << "(";
            for (int i = 0; i < myfc.arguments.size(); i++) {
                if (i != 0) {
                    file << ", ";
                }
                dumpValue(file, myfc.arguments[i]);
            }
            file << ")";
        }

        expr stripExtensionFromExpr(expr srcExpr) {
            if (!srcExpr.is_app()) {
                return srcExpr;
            }
            // Do we need to distinguish these 2 for our purpose?
            while ((srcExpr.decl().decl_kind() == Z3_OP_ZERO_EXT) || 
                   (srcExpr.decl().decl_kind() == Z3_OP_SIGN_EXT) ||
                   (srcExpr.decl().decl_kind() == Z3_OP_EXTRACT)) {
                srcExpr = srcExpr.arg(0);
            }
            return srcExpr;
        }

        std::pair<int64_t, int64_t> parseConcat(expr concatExpr, std::string target, std::vector<int64_t> &indices) {
            // First argument of a CONCAT must be a SELECT
            if (concatExpr.arg(0).decl().decl_kind() == Z3_OP_SELECT) {
                expr selectExpr = stripExtensionFromExpr(concatExpr.arg(0));
                int64_t src = parseSelect(selectExpr, target);
                if (src != -1) {
                    indices.push_back(src);
                } else {
                    return std::make_pair(-1, -1);
                }
            } else {
                return std::make_pair(-1, -1);
            }
            // Second argument of a CONCAT can be a SELECT or another CONCAT
            if (concatExpr.arg(1).decl().decl_kind() == Z3_OP_SELECT) {
                expr selectExpr = stripExtensionFromExpr(concatExpr.arg(1));
                int64_t src = parseSelect(selectExpr, target);
                if (src != -1) {
                    indices.push_back(src);
                } else {
                    return std::make_pair(-1, -1);
                }
            } else if (concatExpr.arg(1).decl().decl_kind() == Z3_OP_CONCAT) {
                std::pair<int64_t, int64_t> tmp = parseConcat(stripExtensionFromExpr(concatExpr.arg(1)), target, indices);
                if (tmp.first == -1) {
                    return std::make_pair(-1, -1);
                }
            } else {
                return std::make_pair(-1, -1);
            }
            // Return <offset, size> pair
            return std::make_pair(indices[0], indices.back() - indices[0] + 1);
        }

        int64_t parseSelect(expr selectExpr, std::string target) {
            // Ignore the 1st argument of SELECT, it will always be our memory
            // If the 2nd argument is just a const symbol, it means offset is 0
            if ((target != "" ) && (selectExpr.arg(1).to_string() == target)) {
                return 0;
            // Otherwise, it must be a BVADD of some offsets and a symbol
            } else if (selectExpr.arg(1).decl().decl_kind() == Z3_OP_BADD) {
                expr addExpr = stripExtensionFromExpr(selectExpr.arg(1));
                return parseBVArith(addExpr, target, Z3_OP_BADD);
            } else {
                return -1;
            }
        }

        bool isExprArith(expr inpExpr) {
            return (inpExpr.decl().decl_kind() == Z3_OP_BADD)  ||
                   (inpExpr.decl().decl_kind() == Z3_OP_BSUB)  ||
                   (inpExpr.decl().decl_kind() == Z3_OP_BMUL)  ||
                   (inpExpr.decl().decl_kind() == Z3_OP_BSDIV) ||
                   (inpExpr.decl().decl_kind() == Z3_OP_BUDIV) ||
                   (inpExpr.decl().decl_kind() == Z3_OP_BSREM) ||
                   (inpExpr.decl().decl_kind() == Z3_OP_BUREM) ||
                   (inpExpr.decl().decl_kind() == Z3_OP_BAND)  ||
                   (inpExpr.decl().decl_kind() == Z3_OP_BOR)   ||
                   (inpExpr.decl().decl_kind() == Z3_OP_BXOR)  ||
                   (inpExpr.decl().decl_kind() == Z3_OP_BSHL)  ||
                   (inpExpr.decl().decl_kind() == Z3_OP_BLSHR) ||
                   (inpExpr.decl().decl_kind() == Z3_OP_BASHR);
        }

        int64_t parseBVArith(expr arithExpr, std::string target, int op) {
            int64_t result = 0;
            std::vector<int64_t> operands;
            // Iterate through all args of a BV arithmetic expr (BVADD, BVMUL, ...)
            // There should only be 2 args if the expr is not simplified
            // Each arg can be a:
            // - constant numeral
            // - a BV arithmetic
            // - a CONCAT -> this should mean a multi-byte blob variable is a summand -> add OFFSET_MAGIC to the result
            // - a SELECT -> this should mean a 1-byte blob variable is a summand -> add OFFSET_MAGIC to the result
            if (arithExpr.num_args() != 2) {
                errorExit("Arithmetic expr with more than 2 args");
            }
            for (int i = 0; i < arithExpr.num_args(); i++) {
                expr arithExprArg = stripExtensionFromExpr(arithExpr.arg(i));
                if ((arithExprArg.is_const()) && (!arithExprArg.is_numeral())) {
                    if ((target != "") && (arithExprArg.to_string() != target)) {
                        return -1;
                    }
                }
                if (arithExprArg.is_numeral()) {
                    operands.push_back(arithExprArg.as_int64());
                } else if (arithExprArg.decl().decl_kind() == Z3_OP_CONCAT) {
                    std::vector<int64_t> indices = std::vector<int64_t>();
                    std::pair<int64_t, int64_t> value = parseConcat(arithExprArg, target, indices);
                    if ((value.first != -1) && (value.second != -1)) {
                        operands.push_back(OFFSET_MAGIC);
                    } else {
                        return -1;
                    }
                    // ASSUMPTION (DEPRECATED):
                    // If the harness is well-formed, and the symbolic execution is done right
                    // Then we don't need to do parseConcat here to check if it's a valid CONCAT expr or not
                    // Simply treat it as OFFSET_MAGIC
                    // This can improve performance DRASTICALLY
                    //operands.push_back(OFFSET_MAGIC);
                } else if (arithExprArg.decl().decl_kind() == Z3_OP_SELECT) {
                    int64_t offset = parseSelect(arithExprArg, target);
                    if (offset != -1) {
                        operands.push_back(OFFSET_MAGIC);
                    } else {
                        return -1;
                    }
                    // ASSUMPTION (DEPRECATED):
                    // If the harness is well-formed, and the symbolic execution is done right
                    // Then we don't need to do parseSelect here to check if it's a valid SELECT expr or not
                    // Simply treat it as OFFSET_MAGIC
                    // This can improve performance DRASTICALLY
                    //operands.push_back(OFFSET_MAGIC);
                } else if (isExprArith(arithExprArg)) {
                    operands.push_back(parseBVArith(arithExprArg, target, arithExprArg.decl().decl_kind()));
                }
            }
            switch (op) {
                case Z3_OP_BADD:
                    return operands[0] + operands[1];
                case Z3_OP_BSUB:
                    return operands[0] - operands[1];
                case Z3_OP_BMUL:
                    return operands[0] * operands[1];
                case Z3_OP_BSDIV:
                    return operands[0] / operands[1];
                case Z3_OP_BUDIV:
                    return operands[0] / operands[1];
                case Z3_OP_BSREM:
                    return operands[0] % operands[1];
                case Z3_OP_BUREM:
                    return operands[0] % operands[1];
                case Z3_OP_BAND:
                    return operands[0] & operands[1];
                case Z3_OP_BOR:
                    return operands[0] | operands[1];
                case Z3_OP_BXOR:
                    return operands[0] ^ operands[1];
                case Z3_OP_BSHL:
                    return operands[0] << operands[1];
                case Z3_OP_BLSHR:
                    return operands[0] >> operands[1];
                case Z3_OP_BASHR:
                    return operands[0] >> operands[1];
                default:
                    errorExit("Unhandled arithmetic expr");
                    return -1;
            }
        }

        std::pair<int64_t, int64_t> getOffsetSizeFromExpr(expr srcExpr, std::string target) {
            expr strippedSrcExpr = stripExtensionFromExpr(srcExpr);
            // Call this function when it is needed to get the offset and size of a blob field
            // If it's a CONCAT, it's a multi-byte field (usually 2, 4, or 8)
            // If it's a SELECT, it's a 1-byte field
            if (strippedSrcExpr.decl().decl_kind() == Z3_OP_SELECT) {
                int64_t offset = parseSelect(strippedSrcExpr, target);
                if (offset != -1) {
                    return std::make_pair(offset, 1);
                } else {
                    return std::make_pair(-1, -1);
                }
            } else if (strippedSrcExpr.decl().decl_kind() == Z3_OP_CONCAT) {
                std::vector<int64_t> indices = std::vector<int64_t>();
                return parseConcat(strippedSrcExpr, target, indices);
            } else {
                return std::make_pair(-1, -1);
            }
        }

        int64_t getSrcOffsetFromExpr(expr srcExpr, std::string target) {
            expr strippedSrcExpr = stripExtensionFromExpr(srcExpr);
            // Call this function when it is needed to get offset in `target` where the returning pointer is pointing to
            // If it's just a symbolic var, the offset is 0 (the start of `target`)
            // If it's a BADD, it's some non-zero offset
            if ((strippedSrcExpr.is_const()) && (!strippedSrcExpr.is_numeral())) {
                if ((target != "") && (strippedSrcExpr.to_string() == target)) {
                    return 0;
                } else {
                    return -1;
                }
            }
            if (strippedSrcExpr.decl().decl_kind() != Z3_OP_BADD) {
                return -1;
            }
            // `target` has to be one of the operand of BVADD
            // Otherwise, this is not an expr that returns a pointer, but an arithmetic one on a field
            // Do we need to handle such cases?
            if (checkSrcTarget(strippedSrcExpr, target)) {
                return parseBVArith(strippedSrcExpr, target, Z3_OP_BADD);
            } else {
                return -1;
            }
        }

        bool checkSrcTarget(expr srcExpr, std::string target) {
            bool has_target = false;
            for (int i = 0; i < srcExpr.num_args(); i++) {
                expr strippedArg = stripExtensionFromExpr(srcExpr.arg(i));
                if ((strippedArg.is_app()) && (strippedArg.decl().decl_kind() == Z3_OP_BADD)) {
                    has_target |= checkSrcTarget(strippedArg, target);
                    if (has_target) {
                        break;
                    }
                } else {
                    if ((target != "") && (strippedArg.to_string() == target)) {
                        return true;
                    }
                }
            }
            return has_target;
        }

        std::string getSrcNameFromExpr(expr srcExpr) {
            // Call this function when it is needed to get the name of the symbolic var where the returning pointer is pointing to
            expr strippedSrcExpr = stripExtensionFromExpr(srcExpr);
            if ((strippedSrcExpr.is_const()) && (!strippedSrcExpr.is_numeral())) {
                return strippedSrcExpr.to_string();
            }
            if (strippedSrcExpr.decl().decl_kind() != Z3_OP_BADD) {
                return "";
            }
            for (int i = 0; i < strippedSrcExpr.num_args(); i++) {
                if ((strippedSrcExpr.arg(i).is_const()) && (!strippedSrcExpr.arg(i).is_numeral())) {
                    return strippedSrcExpr.arg(i).to_string();
                }
            }
            return "";
        }

        int64_t getSizeFromExpr(expr sizeExpr, std::string target) {
            // Call this function when the expr is a size argument in a syscall, memcpy, memset, etc.
            // The expr can be a constant, BADD, SELECT, CONCAT, literally anything
            expr strippedSizeExpr = stripExtensionFromExpr(sizeExpr);
            if (strippedSizeExpr.is_numeral()) {
                return strippedSizeExpr.as_int64();
            } else if (strippedSizeExpr.decl().decl_kind() == Z3_OP_CONCAT) {
                std::vector<int64_t> indices = std::vector<int64_t>();
                std::pair<int64_t, int64_t> value = parseConcat(strippedSizeExpr, target, indices);
                if ((value.first != -1) && (value.second != -1)) {
                    return OFFSET_MAGIC;
                } else {
                    return -1;
                }
            } else if (strippedSizeExpr.decl().decl_kind() == Z3_OP_SELECT) {
                int64_t offset = parseSelect(strippedSizeExpr, target);
                if (offset != -1) {
                    return OFFSET_MAGIC;
                } else {
                    return -1;
                }
            } else if (isExprArith(strippedSizeExpr)) {
                return parseBVArith(strippedSizeExpr, target, strippedSizeExpr.decl().decl_kind());
            }
            errorExit("unhandled size\n");
            return -1;
        }

        struct memStructField {
            expr valueExpr;
            int64_t size;
            bool isDeref;

            memStructField(context &ctx) : valueExpr(ctx) {}
        };

        std::map<std::string, std::pair<int, int>> syscallBufSizeArgs = {
            {"sendto", {1, 2}},
            {"write", {1, 2}},
            {"pwrite", {1, 2}},
            {"pwrite64", {1, 2}},
            {"setsockopt", {3, 4}},
            {"ioctl", {2, -1}}
        };
        std::vector<std::pair<int64_t, int64_t>> analysisResult;
        std::map<int64_t, int64_t> sizeofRecord; // sizeof = kv of <offset_to_size, offset_to_field_with_size>
        std::map<int64_t, int64_t> offsetConsts;
        std::vector<MyFunctionCall> syscalls;
        std::map<std::string, std::map<int64_t, memStructField>> memStructs;
        std::map<std::string, CallInst*> callInstMap;

        void analyzeInstruction(Instruction* I, context &ctx, std::map<Value *, expr> symbolicVars, expr symbolicMem, std::string target) {
            //errs() << "Analyzing: " << *I << "\n";
            const DataLayout &DL = M_->getDataLayout();
            if (auto LI = dyn_cast<LoadInst>(I)) {
                expr valExpr = getSymVars(symbolicVars, LI);
                std::pair<int64_t, int64_t> blobVar = getOffsetSizeFromExpr(valExpr, target);
                if ((blobVar.first != -1) && (blobVar.second != -1)) {
                    analysisResult.push_back(blobVar);
                }
            } else if (auto CI = dyn_cast<CallInst>(I)) {
                Function *callee = CI->getCalledFunction();
                if (!callee) {
                    return;
                }
                if (callee->isIntrinsic() && callee->getName().startswith("llvm.memcpy")) {
                    // Ignore values that don't have a symbolic value as Src, we can't do anything further
                    if (symbolicVars.find(CI->getArgOperand(1)) == symbolicVars.end()) {
                        return;
                    }
                    expr srcExpr = getSymVars(symbolicVars, CI->getArgOperand(1));
                    expr sizeExpr(ctx);
                    int64_t src = getSrcOffsetFromExpr(srcExpr, target);
                    int64_t size = -1;
                    if (auto constant = dyn_cast<ConstantInt>(CI->getArgOperand(2))) {
                        size = constant->getZExtValue();
                    } else {
                        // Ignore values that don't have a symbolic value as Size, we can't do anything further
                        if (symbolicVars.find(CI->getArgOperand(2)) == symbolicVars.end()) {
                            return;
                        }
                        sizeExpr = getSymVars(symbolicVars, CI->getArgOperand(2));
                        size = getSizeFromExpr(sizeExpr, "");
                    }
                    if ((src != -1) && (size != -1)) {
                        analysisResult.push_back(std::make_pair(src, size));
                        if (size == OFFSET_MAGIC) {
                            sizeofRecord[getOffsetSizeFromExpr(sizeExpr, target).first] = src;
                        }
                    }
                    // Ignore values that don't have a symbolic value as Dest, we can't do anything further
                    if (symbolicVars.find(CI->getArgOperand(0)) == symbolicVars.end()) {
                        return;
                    }
                    expr destExpr = getSymVars(symbolicVars, CI->getArgOperand(0));
                    std::string structName = getSrcNameFromExpr(destExpr);
                    if (structName == "") {
                        return;
                    }
                    if (memStructs.find(structName) == memStructs.end()) {
                        memStructs[structName] = std::map<int64_t, memStructField>();
                    }
                    int64_t structOffset = getSrcOffsetFromExpr(destExpr, structName);
                    // memcpy is a special case, basically we have to "dereference" the MyValue ptr in src
                    // so, isDeref = true
                    memStructField field(ctx);
                    field.valueExpr = srcExpr;
                    field.size = size;
                    field.isDeref = true;
                    memStructs[structName].insert(std::make_pair(structOffset, field));

                } else if ((callee->getName().str() == "syscall") || (syscallBufSizeArgs.find(callee->getName().str()) != syscallBufSizeArgs.end())) {
                    std::string calleeName = callee->getName().str();
                    int isRawSyscall = 0;
                    if (calleeName == "syscall") {
                        calleeName = syscallTableX8664[dyn_cast<ConstantInt>(CI->getArgOperand(0))->getZExtValue()];
                        isRawSyscall = 1;
                    }
                    if (syscallBufSizeArgs.find(calleeName) != syscallBufSizeArgs.end()) {
                        int bufArg = syscallBufSizeArgs[calleeName].first + isRawSyscall;
                        // Ignore values that don't have a symbolic value as Buf, we can't do anything further
                        if (symbolicVars.find(CI->getArgOperand(bufArg)) == symbolicVars.end()) {
                            return;
                        }
                        expr srcExpr = getSymVars(symbolicVars, CI->getArgOperand(bufArg));
                        int64_t src = getSrcOffsetFromExpr(srcExpr, target);
                        int sizeArg = syscallBufSizeArgs[calleeName].second;
                        int64_t size = OFFSET_MAGIC;
                        expr sizeExpr(ctx);
                        if (sizeArg != -1) {
                            sizeArg += isRawSyscall;
                            if (auto constant = dyn_cast<ConstantInt>(CI->getArgOperand(sizeArg))) {
                                size = constant->getZExtValue();
                                sizeArg = -1;
                            } else {
                                // Ignore values that don't have a symbolic value as Size, we can't do anything further
                                if (symbolicVars.find(CI->getArgOperand(sizeArg)) == symbolicVars.end()) {
                                    return;
                                }
                                sizeExpr = getSymVars(symbolicVars, CI->getArgOperand(sizeArg));
                                size = getSizeFromExpr(sizeExpr, "");
                            }
                        }
                        if ((src != -1) && (size != -1)) {
                            analysisResult.push_back(std::make_pair(src, size));
                            if ((size == OFFSET_MAGIC) && (sizeArg != -1)){
                                sizeofRecord[getOffsetSizeFromExpr(sizeExpr, target).first] = src;
                            }
                        }
                    }
                }
            } else if (auto SI = dyn_cast<StoreInst>(I)) {
                Value* storeVal = SI->getOperand(0);
                Value* storeDest = SI->getOperand(1);
                expr storeValExpr(ctx);
                int64_t fieldSize = DL.getTypeAllocSize(storeVal->getType());
                // stored value is a constant or not
                if (auto constant = dyn_cast<ConstantInt>(storeVal)) {
                    storeValExpr = ctx.int_val(constant->getZExtValue());
                } else if (isa<ConstantPointerNull>(storeVal)) {
                    storeValExpr = ctx.int_val(0);
                } else {
                    if (symbolicVars.find(storeVal) == symbolicVars.end()) {
                        return;
                    }
                    storeValExpr = getSymVars(symbolicVars, storeVal);
                }
                // store destination is a GetElementPtrConstantExpr
                if (auto CE = dyn_cast<ConstantExpr>(storeDest)) {
                    Instruction* I = CE->getAsInstruction();
                    if (auto GEP = dyn_cast<GetElementPtrInst>(I)) {
                        Value *basePtr = GEP->getPointerOperand();
                        expr baseExpr = getSymbolicValue(basePtr, ctx, symbolicVars, symbolicMem);

                        //const DataLayout &DL = M_->getDataLayout();
                        int64_t offset = 0;

                        for (auto ii = gep_type_begin(GEP), ie = gep_type_end(GEP); ii != ie; ++ii) {
                            Value *index = ii.getOperand();
                            if (auto structType = ii.getStructTypeOrNull()) {
                                uint64_t memberIdx = cast<ConstantInt>(index)->getZExtValue();
                                uint64_t memberOffset = DL.getStructLayout(structType)->getElementOffset(memberIdx);
                                offset = memberOffset;
                                continue;
                            }
                            // this is for array, pointer ..
                            uint64_t memberIdx = cast<ConstantInt>(index)->getZExtValue();
                            int64_t elementSize = DL.getTypeAllocSize(ii.getIndexedType());
                            uint64_t indexWidth = index->getType()->getIntegerBitWidth();
                            offset = offset + memberIdx * elementSize;
                        }

                        std::string structName = getSrcNameFromExpr(baseExpr);
                        if (structName == "") {
                            I->deleteValue();
                            return;
                        }
                        if (memStructs.find(structName) == memStructs.end()) {
                            memStructs[structName] = std::map<int64_t, memStructField>();
                        }
                        memStructField field(ctx);
                        field.valueExpr = storeValExpr;
                        field.size = fieldSize;
                        field.isDeref = false;
                        memStructs[structName].insert(std::make_pair(offset, field));
                    }
                    I->deleteValue();

                } else {
                    if (symbolicVars.find(storeDest) == symbolicVars.end()) {
                        return;
                    }
                    expr storeDestExpr = getSymVars(symbolicVars, storeDest);
                    std::string structName = getSrcNameFromExpr(storeDestExpr);
                    if (structName == "") {
                        return;
                    }
                    if (memStructs.find(structName) == memStructs.end()) {
                        memStructs[structName] = std::map<int64_t, memStructField>();
                    }
                    int64_t structOffset = getSrcOffsetFromExpr(storeDestExpr, structName);
                    memStructField field(ctx);
                    field.valueExpr = storeValExpr;
                    field.size = fieldSize;
                    field.isDeref = false;
                    memStructs[structName].insert(std::make_pair(structOffset, field));
                }
            }
        }

        MyFunctionCall getCallInstArgs(CallInst* CI, std::map<Value *, expr> symbolicVars, expr symbolicMem) {
            const DataLayout &DL = M_->getDataLayout();
            Function *callee = CI->getCalledFunction();
            MyFunctionCall result;
            if (!callee) {
                outs() << *CI << "\n";
                errorExit("couldn't get a callee function");
            }
            result.functionName = callee->getName().str();
            result.arguments = std::vector<MyValue>();
            for (unsigned argIdx = 0; argIdx < CI->getNumOperands() - 1; ++argIdx) {
                if ((argIdx == 0) && (result.functionName == "syscall")) {
                    if (auto syscallNbr = dyn_cast<ConstantInt>(CI->getArgOperand(argIdx))) {
                        result.functionName = syscallTableX8664[syscallNbr->getZExtValue()];
                        continue;
                    }
                }
                MyValue myArg;
                matcher_.initMyValue(myArg, "error");
                auto *arg = CI->getArgOperand(argIdx);
                myArg.size = DL.getTypeAllocSize(arg->getType());
                // arg is a ConstantExpr
                if (auto CE = dyn_cast<ConstantExpr>(arg)) {
                    arg = CE->getAsInstruction();
                }
                // NULL arg
                if (isa<ConstantPointerNull>(arg)) {
                    myArg.type = "const";
                    myArg.value = 0;
                    result.arguments.push_back(myArg);
                    continue;
                }
                // Constant arg
                if (auto constant = dyn_cast<ConstantInt>(arg)) {
                    myArg.type = "const";
                    myArg.value = constant->getZExtValue();
                    myArg.svalue = constant->getSExtValue();
                    result.arguments.push_back(myArg);
                    continue;
                }

                if (getMyValueFromGlobal(arg, myArg, false, 0, symbolicVars, symbolicMem)) {
                    myArg.size = DL.getTypeAllocSize(arg->getType());
                    result.arguments.push_back(myArg);
                    continue;
                }

                // An unknown value that doesn't have a symbolic var (ideally shouldn't happen)
                if (symbolicVars.find(arg) == symbolicVars.end()) {
                    myArg.type = "unknown";
                    result.arguments.push_back(myArg);
                    continue;
                }

                // Variable arg, uses symbolic vars to track
                expr argExpr = getSymVars(symbolicVars, arg);
                myArg = getMyValueFromExpr(argExpr, symbolicVars, symbolicMem);
                myArg.size = DL.getTypeAllocSize(arg->getType());
                result.arguments.push_back(myArg);
            }
            // open -> openat conversion
            if (result.functionName == "open") {
                MyFunctionCall openF;
                openF.functionName = "openat";
                MyValue argu1;
                matcher_.initMyValue(argu1, "var");
                argu1.size = 8;
                argu1.blobOffset = -1;
                openF.arguments.push_back(argu1);
                openF.arguments.push_back(result.arguments[0]);
                openF.arguments.push_back(result.arguments[1]);
                openF.arguments.push_back(argu1);
                return openF;
            } 
            // openat argument size
            if (result.functionName == "openat") { 
                if (result.arguments.size() == 3) {
                    MyValue argu1;
                    matcher_.initMyValue(argu1, "var");
                    argu1.size = 8;
                    argu1.blobOffset = -1;
                    result.arguments.push_back(argu1);
                }
            }
            return result;
        }

        bool getMyValueFromGlobal(Value* v, MyValue &myval, bool isLoad, int64_t offset, std::map<Value *, expr> symbolicVars, expr symbolicMem) {
            // v is a ConstantExpr -> turn it into an instruction and process it again
            if (auto CE = dyn_cast<ConstantExpr>(v)) {
                return getMyValueFromGlobal(CE->getAsInstruction(), myval, isLoad, offset, symbolicVars, symbolicMem);
            }
            // v is a CastInst -> retrieve the casted inst and process it again
            if (auto CI = dyn_cast<CastInst>(v)) {
                return getMyValueFromGlobal(CI->getOperand(0), myval, isLoad, offset, symbolicVars, symbolicMem);
            }
            // v is a LoadInst -> set isLoad to true and process the loaded memory
            if (auto LI = dyn_cast<LoadInst>(v)) {
                return getMyValueFromGlobal(LI->getOperand(0), myval, true, offset, symbolicVars, symbolicMem);
            }
            // v is a GEP -> get the offset and process the pointer
            if (auto GEP = dyn_cast<GetElementPtrInst>(v)) {
                const DataLayout &DL = M_->getDataLayout();
                int64_t gepOffset = 0;

                for (auto ii = gep_type_begin(GEP), ie = gep_type_end(GEP); ii != ie; ++ii) {
                    Value *index = ii.getOperand();
                    if (auto structType = ii.getStructTypeOrNull()) {
                        uint64_t memberIdx = cast<ConstantInt>(index)->getZExtValue();
                        uint64_t memberOffset = DL.getStructLayout(structType)->getElementOffset(memberIdx);
                        gepOffset = memberOffset;
                        continue;
                    }
                    // this is for array, pointer ..
                    // if index is not a constant, high chance this is not a global var, just return false
                    if (!isa<ConstantInt>(index)) {
                        return false;
                    }
                    uint64_t memberIdx = cast<ConstantInt>(index)->getZExtValue();
                    int64_t elementSize = DL.getTypeAllocSize(ii.getIndexedType());
                    uint64_t indexWidth = index->getType()->getIntegerBitWidth();
                    gepOffset = gepOffset + memberIdx * elementSize;
                }
                return getMyValueFromGlobal(GEP->getOperand(0), myval, isLoad, gepOffset, symbolicVars, symbolicMem);
            }
            // Analyze the underlying global var
            if (auto global = dyn_cast<GlobalVariable>(v)) {
                // If it's a load, "dereference" the global var into MyValue
                // Else, just treat it as a pointer
                if (isLoad) {
                    expr globalExpr = getSymVars(symbolicVars, global);
                    if (memStructs.find(globalExpr.to_string()) != memStructs.end()) {
                        for (auto &kv : memStructs[globalExpr.to_string()]) {
                            if (kv.first == offset) {
                                myval = getMyValueFromExpr(kv.second.valueExpr, symbolicVars, symbolicMem);
                                myval.size = kv.second.size;
                                break;
                            }
                        }
                    } else {
                        myval.type = "unknown";
                    }
                } else {
                    // Special case, a C-style string
                    Constant *init = global->getInitializer();
                    if (ConstantDataArray *CA = dyn_cast<ConstantDataArray>(init)) {
                        std::string stringConst = CA->getAsString().str();
                        myval.type = "ptr";
                        // do we need to care about offset here?
                        for (int i = 0; i < stringConst.size(); i++) {
                            MyValue charVal;
                            matcher_.initMyValue(charVal, "const");
                            charVal.value = stringConst[i];
                            charVal.size = 1;
                            charVal.blobOffset = -1;
                            myval.valueMap[i] = charVal;
                        }
                    } else {
                        expr globalExpr = getSymVars(symbolicVars, global);
                        // do we need to care about offset here?
                        if (memStructs.find(globalExpr.to_string()) != memStructs.end()) {
                            myval.type = "ptr";
                            myval.valueMap = getStructFields(memStructs[globalExpr.to_string()], symbolicVars, symbolicMem);
                        } else {
                            myval.type = "unknown";
                        }
                    }
                }
                return true;
            }
            return false;
        }

        MyValue getMyValueFromExpr(expr argExpr, std::map<Value *, expr> symbolicVars, expr symbolicMem) {
            MyValue myArg;
            matcher_.initMyValue(myArg, "error");
            myArg.size = -1;
            myArg.blobOffset = -1;
            argExpr = stripExtensionFromExpr(argExpr);
            // Constant int expr
            if (argExpr.is_numeral()) {
                myArg.type = "const";
                myArg.value = argExpr.as_int64();
                return myArg;
            }
            // Constant string expr
            if (argExpr.is_string_value()) {
                myArg.type = "ptr";
                std::string stringVal = argExpr.get_string();
                for (int i = 0; i < stringVal.size(); i++) {
                    MyValue charVal;
                    matcher_.initMyValue(charVal, "const");
                    charVal.value = stringVal[i];
                    charVal.size = 1;
                    charVal.blobOffset = -1;
                    myArg.valueMap[i] = charVal;
                }
                return myArg;
            }
            // Arg is a struct in mem
            if (memStructs.find(argExpr.to_string()) != memStructs.end()) {
                myArg.type = "ptr";
                myArg.valueMap = getStructFields(memStructs[argExpr.to_string()], symbolicVars, symbolicMem);
                return myArg;
            }
            // Arg is the return value of another CallInst in form of an expr
            if (callInstMap.find(argExpr.to_string()) != callInstMap.end()) {
                myArg.type = "resource";
                myArg.fcs.push_back(getCallInstArgs(callInstMap[argExpr.to_string()], symbolicVars, symbolicMem));
                return myArg;
            }
            // Arg is a field of blob
            int64_t blobFieldOffset = -1;
            if (argExpr.decl().decl_kind() == Z3_OP_CONCAT) {
                blobFieldOffset = getOffsetSizeFromExpr(argExpr, "blob").first;
                if (blobFieldOffset != -1) {
                    myArg.blobOffset = blobFieldOffset;
                    if (sizeofRecord.find(blobFieldOffset) != sizeofRecord.end()) {
                        myArg.type = "sizeof";
                        myArg.value = sizeofRecord[blobFieldOffset];
                        return myArg;
                    } else {
                        myArg.type = "var";
                        return myArg;
                    }
                }
            } else if (argExpr.decl().decl_kind() == Z3_OP_BADD) {
                blobFieldOffset = getSrcOffsetFromExpr(argExpr, "blob");
                if (blobFieldOffset != -1) {
                    myArg.type = "ptr";
                    myArg.blobOffset = -1;
                    MyValue blobPtr;
                    matcher_.initMyValue(blobPtr, "var");
                    blobPtr.blobOffset = blobFieldOffset;
                    blobPtr.size = OFFSET_MAGIC;
                    myArg.valueMap[0] = blobPtr;
                    return myArg;
                }
            } else if (argExpr.to_string() == "blob") {
                blobFieldOffset = 0;
                myArg.type = "ptr";
                myArg.blobOffset = -1;
                MyValue blobPtr;
                matcher_.initMyValue(blobPtr, "var");
                blobPtr.blobOffset = blobFieldOffset;
                blobPtr.size = OFFSET_MAGIC;
                myArg.valueMap[0] = blobPtr;
                return myArg;
            }
            if (blobFieldOffset != -1) {
                myArg.blobOffset = blobFieldOffset;
                if (sizeofRecord.find(blobFieldOffset) != sizeofRecord.end()) {
                    myArg.type = "sizeof";
                    myArg.value = sizeofRecord[blobFieldOffset];
                    return myArg;
                } else {
                    myArg.type = "var";
                    return myArg;
                }
            } 
            myArg.type = "unknown";
            return myArg;
        }

        std::map<int64_t, MyValue> getStructFields(std::map<int64_t, memStructField> structFields, std::map<Value *, expr> symbolicVars, expr symbolicMem) {
            std::map<int64_t, MyValue> myStruct = std::map<int64_t, MyValue>();
            for (auto &kv : structFields) {
                if (kv.second.isDeref) {
                    MyValue myval = getMyValueFromExpr(kv.second.valueExpr, symbolicVars, symbolicMem);
                    if (myval.type == "ptr") {
                        for (auto &kv2 : myval.valueMap) {
                            if (kv2.first >= kv.second.size) {
                                break;
                            }
                            myStruct[kv.first + kv2.first] = kv2.second;
                        }
                    }
                } else {
                    MyValue myval = getMyValueFromExpr(kv.second.valueExpr, symbolicVars, symbolicMem);
                    myval.size = kv.second.size;
                    myStruct[kv.first] = myval;
                }
            }
            return myStruct;
        }

        std::string getProtoField(std::string name, MyValue &val, int64_t fieldId, std::stringstream &types, bool requiredflag, json &j) {
            std::stringstream res;
            std::string sizeAddOn;
            std::string size;
            if (requiredflag && !((val.type == "union" || val.type == "struct") && val.structName != "" && val.isArray == true)){
                res << "    required ";
                j["required"] = true;
            }else{
                res << "\t";
            }
            if (val.type != "struct" && val.type != "union") {
                if (val.size == 4 || val.size == 8){
                    size = "uint" + std::to_string(val.size * 8);
                }else if (val.size == OFFSET_MAGIC || val.size == -1){
                    size ="bytes";
                }else if(val.size > 8 ){
                    size ="bytes";
                    sizeAddOn += "(data_size) = "+ std::to_string(val.size);
                    sizeAddOn = " [" + sizeAddOn + "]";
                    j["size"] = val.size;
                }else{
                    size = "uint64";
                    sizeAddOn += "(data_size) = "+ std::to_string(val.size);
                    sizeAddOn = " [" + sizeAddOn + "]";
                    j["size"] = val.size;
                }
                if (val.type == "const"){
                    sizeAddOn=" [(data_size) = "+ std::to_string(val.size) +"]";
                    j["size"] = val.size;
                }
            }
            if (val.type == "var") {
                res << size << " field_" << fieldId;
                res << " = " << fieldId << sizeAddOn;
                j["type"] = size;
            } else if (val.type == "const") {
                std::string constName ="CONST_"+ name + "_field_" + std::to_string(fieldId);
                res << constName << " field_" << fieldId;
                res << " = " << fieldId << sizeAddOn;
                addConstValue(constName, val.value, types);
                j["type"] = "const";
                j["value"] = val.value;
            } else if (val.type == "sizeof") {
                res << size << " field_" << fieldId;
                res << " = " << fieldId << sizeAddOn;
                j["type"] = size;
            } else if (val.type == "resource") {
                res << size  << " field_" << fieldId;
                res << " = " << fieldId << sizeAddOn;
                j["type"] = size;
            } else if (val.type == "union") {
                if (val.structName != "") {
                    if (val.isArray) {
                        j["repeated"] = true;
                        res << "repeated ";
                    }
                    j["type"] = "syzkallerType";
                    j["typename"] = val.structName;
                    res << val.structName << " field_" << fieldId;
                    res << " = " << fieldId;
                } else {
                    std::string newname = name + "_" + std::to_string(fieldId);
                    res << newname << " field_" << fieldId;
                    res << " = " << fieldId;
                    addProtoValue(newname, val, types, j);
                }
            } else if (val.type == "ptr") {
                std::string constName = "CONST_" + name + "_field_" + std::to_string(fieldId);
                res << constName << " field_" << fieldId;
                res << " = " << fieldId << " [(data_size) = "<< PTR_BIT_/8 << "]"; 
                addConstValue(constName, 0, types);
                j["type"] = "const";
                j["size"] = PTR_BIT_/8;
                j["value"] = 0;

                //std::string newname = name + "_" + std::to_string(fieldId);
                //res << newname << " field_" << fieldId;
                //res << " = " << fieldId;
                //addProtoValue(newname, val, types);
            } else if (val.type == "struct") {
                if (val.structName != "") {
                    if (val.isArray) {
                        j["repeated"] = true;
                        res << "repeated ";
                    }
                    j["type"] = "syzkallerType";
                    j["typename"] = val.structName;
                    res << val.structName << " field_" << fieldId;
                    res << " = " << fieldId;
                } else {
                    std::string newname = name + "_" + std::to_string(fieldId);
                    res << newname << " field_" << fieldId;
                    res << " = " << fieldId;
                    addProtoValue(newname, val, types, j);
                }
            } else {
                errorExit("handling failed in addProtoValue");
            }
            res << ";\n";
            return res.str();
        }

        void addConstValue(std::string constName, int64_t value, std::stringstream &types){
            std::stringstream res;
            res << "enum " << constName << " {\n";
            res << "\tVAL_" << constName <<" = 1";
            res << " [(const_int) = " << value << "];\n";
            res << "}\n";
            types << res.str();
        }

        void addProtoValue(std::string name, MyValue &v1, std::stringstream &types, json &j) {
            std::stringstream res;
            if (v1.type == "union") {
                if (v1.valueCandidates.size() == 0) {
                    if (v1.structName != "") {
                        addProtoValue(name, matcher_.valueMap_[v1.structName], types, j);
                        return;
                    } else {
                        errorExit("error in addProtoValue (union)");
                    }
                }
                j["fields"] = json::array();
                j["type"] = "union";
                res << "message " << name << " {\n";
                res << "\toneof cmd{\n";
                for (int fieldId = 1; fieldId < v1.valueCandidates.size()+1; fieldId++) {
                    MyValue &val = v1.valueCandidates[fieldId-1];
                    json field;
                    res << "\t" << getProtoField(name, val, fieldId, types, false, field);
                    j["fields"].push_back(field);
                }
                res << "\t}\n";
                res << "}\n";
            } else if (v1.type == "struct") {
                if (v1.valueMap.size() == 0) {
                    if (v1.elem.size() == 1) {
                        addProtoValue(name, v1.elem[0], types, j);
                        return;
                    } else {
                        if (v1.type == "struct" && v1.structName != "") {
                            addProtoValue(name, matcher_.valueMap_[v1.structName], types, j);
                            return;
                        } else {
                            errorExit("error in addProtoValue (ptr, struct)");
                        }
                    }
                }
                j["fields"] = json::array();
                j["type"] = "struct";
                res << "message " << name << " {\n";
                int fieldId = 1;
                for (auto it = v1.valueMap.begin(); it != v1.valueMap.end(); ++it, ++fieldId) {
                    MyValue &val = it->second;
                    json field;
                    res << getProtoField(name, val, fieldId, types, true, field);
                    j["fields"].push_back(field);
                }
                res << "}\n";
            } else {
                std::cout << v1.type << "\n";
                errorExit("error in addProtoValue");
            }
            types << res.str();
        }

        void genDefaultProtobuf() {
            std::stringstream protoContent;
            protoContent << "syntax = \"proto2\";\n";
            protoContent << "import \"syzkaller.proto\";\n";
            protoContent << "message FuzzInput {\n";
            protoContent << "    required bytes field_1 = 1;\n";
            protoContent << "}\n\n";

            pid_t pid = getpid();
            std::string fileName = std::string(OUTPUT_DIR) + "proto_" + std::to_string(pid) + ".proto";
            std::error_code EC;
            raw_fd_ostream file(fileName, EC, sys::fs::OF_Text);
            if (EC) {
                errs() << "Could not open file: " << EC.message() << "\n";
                return;
            }
            file << protoContent.str();
        }

        void addContent(const std::string& in) {
            std::string content;
            std::ifstream inputFile("hash.txt");

            if (inputFile.is_open()) {
                std::string line;
                while (std::getline(inputFile, line)) {
                    content += line + "\n";
                }
                inputFile.close();
            } else {
                std::cerr << "Unable to open file for reading" << std::endl;
            }

            content += in + "\n";
            std::ofstream outputFile("hash.txt");

            if (outputFile.is_open()) {
                outputFile << content;
                outputFile.close();
            } else {
                std::cerr << "Unable to open file for writing" << std::endl;
            }
        }

		void genProtobuf(solver &s, context &ctx, expr &symbolicMem, std::vector<std::pair<int64_t, int64_t>> fields, std::vector<MyFunctionCall> syscalls) {
            std::stringstream protoContent;
            protoContent << "syntax = \"proto2\";\n";
            protoContent << "import \"syzkaller.proto\";\n";
            int fieldId = 1;

            std::string messageContent="";
            std::vector<int64_t> groupedOffset;
            std::stringstream protoAddOn;
            std::unordered_set<std::string> definedTypes;

            // blobOffset / All Candidates
            std::map<int64_t, std::vector<MyValue>> extraInfoBasedOnSyscallMatches;

            json typeMap;
            for (auto syscall: syscalls) {
                std::vector<MyFunctionCall> matched = matcher_.matchFuncCallWithDB(syscall);

                if (matched.size()<1){
                    continue;
                } else {
#if DEBUG
                    std::cout << "matched!! " << syscall.functionName  << " " << matched.size() << " \n";
                    for (auto m : matched) {
                        addContent(m.functionName);
                        std::cout << m.functionName << "\n";
                    }
#endif
                }

                for (auto &m : matched) {
                    matcher_.matchFuncCall(syscall, m, extraInfoBasedOnSyscallMatches, true);
                }

                std::map<int,int> fieldMap;
                for (auto &v : fields) {
                    fieldMap[v.first] = v.second;
                }
                for (auto &pair : extraInfoBasedOnSyscallMatches) {
                    MyValue val;
                    matcher_.initMyValue(val, "union");
                    for (auto &v : pair.second) {
                        uint32_t loadedSize = fieldMap[pair.first];
                        if (loadedSize != 1337) {
                            if (v.type == "union") {
                                //errorExit("error in forced size adjustment.");
                            }
                            if (v.type == "struct") {
                                if (v.size < loadedSize) {
                                    MyValue added;
                                    matcher_.initMyValue(added, "var");
                                    added.size = loadedSize - v.size;
                                    v.valueMap[v.size] = added;
                                } else {
                                    // what if the size is greater..?
                                }
                            }
                            v.size = loadedSize;
                        }
                        val.valueCandidates.push_back(v);
                    }
                    std::string name = "type_" + std::to_string(pair.first);
                    if (definedTypes.find(name) != definedTypes.end()) {
                        continue;
                    }
                    definedTypes.insert(name);
                    addProtoValue(name, val, protoAddOn, typeMap[pair.first]);
                }
            }
#if DEBUG
            std::cout << "matching done \n";
            matcher_.log();
#endif
            json jsonResult;
            std::map<int,int> offsetToField;
            jsonResult["type"] = "struct";
            jsonResult["fields"] = json::array();
            std::sort(fields.begin(), fields.end());
            protoContent << "message FuzzInput {\n";
            int tmpid = 1;
            for (auto field : fields) {
                offsetToField[field.first] = tmpid++;
            }
            for (auto field : fields) {
                int64_t offset = field.first;
                int64_t size = field.second;

                protoContent << "    required ";
                if (extraInfoBasedOnSyscallMatches.count(offset) != 0 &&
                    sizeofRecord.count(offset) == 0 &&
                    offsetConsts.count(offset) == 0 
                ) {
                    protoContent << "type_" << offset;
                    protoContent << " field_" << offset << " = " << fieldId++;
                    json newType = typeMap[offset];
                    newType["required"] = true;
                    jsonResult["fields"].push_back(newType);
                } else {
                    json newType;
                    std::string type;
                    std::string sizeAddOn;
                    if (size==4 || size ==8){
                        type= "uint" + std::to_string(size*8);
                    }else if (size == OFFSET_MAGIC){
                        type= "bytes";
                    }else if(size > 8){
                        type= "bytes";
                        sizeAddOn+="(data_size) = "+ std::to_string(size);
                        newType["size"] = size;
                    }else{
                        type= "uint64";
                        sizeAddOn+="(data_size) = "+ std::to_string(size);
                        newType["size"] = size;
                    }
                    if (offsetConsts.find(offset) != offsetConsts.end()) {
                        std::string constName = "CONST_field_" + std::to_string(offset);
                        type = constName;
                        addConstValue(constName, offsetConsts[offset] ,protoAddOn);
                        sizeAddOn="(data_size) = "+ std::to_string(size);
                        newType["type"] = "const";
                        newType["size"] = size;
                        newType["value"] = offsetConsts[offset];
                    } else {
                        newType["type"] = type;
                    }
                    protoContent << type << " field_" << offset << " = " << fieldId++;
                    if (sizeofRecord.find(offset) != sizeofRecord.end()) {
                        if (!sizeAddOn.empty())
                            sizeAddOn=", "+sizeAddOn;
                        protoContent << " [(size_of) = \"field_" << sizeofRecord[offset] << sizeAddOn << "\"]";
                        newType["sizeof"] = offsetToField[sizeofRecord[offset]];
                    }else if (!sizeAddOn.empty()){
                        protoContent << " [" << sizeAddOn << "]";
                    }
                    newType["required"] = true;
                    jsonResult["fields"].push_back(newType);
                }
                protoContent << ";\n";
            }
            protoContent << "}\n\n";


            pid_t pid = getpid();
            std::string fileName = std::string(OUTPUT_DIR) + "proto_" + std::to_string(pid) + ".proto";
            std::error_code EC;
            raw_fd_ostream file(fileName, EC, sys::fs::OF_Text);
            if (EC) {
                errs() << "Could not open file: " << EC.message() << "\n";
                return;
            }
            file << protoContent.str();
            file << protoAddOn.str();
            file.close();

            std::string jsonfileName = std::string(OUTPUT_DIR) + "proto_" + std::to_string(pid) + ".json";
            raw_fd_ostream jsonfile(jsonfileName, EC, sys::fs::OF_Text);
            if (EC) {
                errs() << "Could not open file: " << EC.message() << "\n";
                return;
            }
            jsonfile << jsonResult.dump(4) << "\n";
            jsonfile.close();
        }

        bool isInputRelated(Value *v) {
            return inputRelatedValues_.find(v) != inputRelatedValues_.end();
        }

        bool isLoopInputRelated(Loop *L, context &ctx, std::map<Value *, expr> &symbolicVars, expr &symbolicMem) {
            BasicBlock *header = L->getHeader();
            for (auto &I : *header) {
                if (auto *branch = dyn_cast<BranchInst>(&I)) {
                    if (branch->isConditional()) {
                        Value *condValue = branch->getCondition();
                        if (isInputRelated(condValue)) {
                            return true;
                        }
                    }
                }
            }
            for (auto *BB : L->blocks()) {
                for (auto &I : *BB) {
                    for (unsigned i = 0; i < I.getNumOperands(); ++i) {
                        Value *operand = I.getOperand(i);
                        if (isInputRelated(operand)) {
                            return true;
                        }
                    }
                }
            }
            return false;
        }

        void errorExit(std::string err) {
            errs() << "error : " << err << "\n";
            genDefaultProtobuf();
            pthread_mutex_lock(mutex);
            (*active_process_count)--;
            pthread_cond_signal(cond_var);
            pthread_mutex_unlock(mutex);
            exit(-1);
        }

        void pushSymVars(std::map<Value *, expr> &symbolicVars, Value* key, expr &expr) {
            auto it = symbolicVars.find(key);
            if (it != symbolicVars.end()) {
                it->second = expr;
            } else {
                symbolicVars.insert(std::make_pair(key, expr));
            }
            // Track input-related values
            if (auto *arg = dyn_cast<Argument>(key)) {
                inputRelatedValues_.insert(key);
            }
            // Propagate input-related status
            if (inputRelatedValues_.find(key) == inputRelatedValues_.end()) {
                if (auto *inst = dyn_cast<Instruction>(key)) {
                    for (unsigned i = 0; i < inst->getNumOperands(); ++i) {
                        Value *operand = inst->getOperand(i);
                        if (inputRelatedValues_.find(operand) != inputRelatedValues_.end()) {
                            inputRelatedValues_.insert(key);
                            break;
                        }
                    }
                }
            }
        }

        expr getSymVars(std::map<Value *, expr> &symbolicVars, Value* key) {
            auto it = symbolicVars.find(key);
            if (it == symbolicVars.end()) {
                errs() << *key << " : ";
                errorExit("key not found");
                return it->second;
            }
            return it->second;
        }

        bool checkSymVars(std::map<Value *, expr> &symbolicVars, Value *key) {
            auto it = symbolicVars.find(key);
            if (it == symbolicVars.end()) {
                return false;
            }
            return true;
        }

        void write(expr &memory, z3::expr address, z3::expr value, unsigned bitwidth, context &ctx) {
            unsigned num_bytes = bitwidth / VALUE_BIT_;
            for (unsigned i = 0; i < num_bytes; ++i) {
                z3::expr byte = value.extract((i + 1) * VALUE_BIT_ - 1, i * VALUE_BIT_);
                memory = z3::store(memory, address + ctx.bv_val(i, PTR_BIT_), byte);
            }
        }

        expr read(expr &memory, z3::expr address, unsigned bitwidth, context &ctx) {
            unsigned num_bytes = bitwidth / VALUE_BIT_;
            z3::expr value = z3::select(memory, address + ctx.bv_val(num_bytes - 1, PTR_BIT_));
            for (int i = num_bytes - 2; i >= 0; --i) {
                value = z3::concat(z3::select(memory, address + ctx.bv_val(i, PTR_BIT_)), value);
            }
            return value;
        }

        void addCondition(context &ctx, solver &s, expr cond, bool flag) {
            if (cond.is_bool()) {
                if (flag) 
                    s.add(cond);
                else
                    s.add(!cond);
            }
            else if (cond.is_bv()) {
                unsigned size = cond.get_sort().bv_size();
                expr null = ctx.bv_val(0, size);
                if (flag) 
                    s.add(cond != null);
                else
                    s.add(cond == null);
            } else {
                errorExit("error in addCondition");
            }
        }

        void traverse(BasicBlock &BB, context &ctx, solver &s, std::map<Value *, expr> &symbolicVars, expr &symbolicMem, std::vector<BasicBlock*> &currentPath, std::map<Loop*, int> &loopUnrollCount) {
            // unroll loop
            if (LI_->isLoopHeader(&BB)) {
                Loop *L = LI_->getLoopFor(&BB);
                if (loopUnrollCount[L] >= UNROLL_LIMIT) {
                    // Exceeded loop unroll limit
                    return;
                }
                // skip not input-related loop
                else if(loopUnrollCount[L]== 1){
                    if (inputRelatedLoops_.find(L) == inputRelatedLoops_.end()) {
                        if (isLoopInputRelated(L, ctx, symbolicVars, symbolicMem)) {
                            inputRelatedLoops_.insert(L);
                        } else {
                            // Unrelated loop, stop unrolling
                            loopUnrollCount[L] = UNROLL_LIMIT;
                            return;
                        }
                    }
                }
                loopUnrollCount[L]++;
            }

            currentPath.push_back(&BB);
            
            for (auto &I : BB) {
                if (auto *ret = dyn_cast<ReturnInst>(&I)) {
#if DEBUG
                        outs() << "return here\n\n";
                        dumpTraces(symbolicVars, symbolicMem, currentPath);
#endif

                    if (analysisResult.size() == 0) {
                        return;
                    }

                    std::sort(analysisResult.begin(), analysisResult.end());
                    analysisResult.erase(std::unique(analysisResult.begin(), analysisResult.end()), analysisResult.end());
                    
                    genProtobuf(s, ctx, symbolicMem, analysisResult, syscalls);
                    return;
                } else if (auto *si = dyn_cast<SwitchInst>(&I)) {
                    Value *Condition = si->getCondition();
                    expr condVar(ctx);
                    if (auto *cond = dyn_cast<Instruction>(Condition)) {
                        condVar = getSymbolicValue(Condition, ctx, symbolicVars, symbolicMem);
                    } else {
                        errorExit("unknown condition in switch");
                    }

                    BasicBlock *DefaultDest = si->getDefaultDest();
                    for (auto Case : si->cases()) {
                        ConstantInt *CaseValue = Case.getCaseValue();
                        BasicBlock *CaseDest = Case.getCaseSuccessor();
                        s.push();
                        s.add(condVar == getSymbolicValue(CaseValue, ctx, symbolicVars, symbolicMem));
                        if (s.check() == sat) {
                            if (getOffsetSizeFromExpr(condVar, "blob").first != -1) {
                                offsetConsts[getOffsetSizeFromExpr(condVar, "blob").first] = CaseValue->getZExtValue();
                            }
                            TRAVERSE(*CaseDest, &BB, ctx, s, symbolicVars, symbolicMem, currentPath, loopUnrollCount);
                        }
                        s.pop();
                    }

                    for (auto Case : si->cases()) {
                        s.push();
                        ConstantInt *CaseValue = Case.getCaseValue();
                        s.add(condVar != getSymbolicValue(CaseValue, ctx, symbolicVars, symbolicMem));
                    }
                    if (s.check() == sat) {
                        TRAVERSE(*DefaultDest, &BB, ctx, s, symbolicVars, symbolicMem, currentPath, loopUnrollCount);
                    }
                    for (auto Case : si->cases()) {
                        s.pop();
                    }
                } else if (auto *branch = dyn_cast<BranchInst>(&I)) {
                    if (branch->isConditional()) {
                        Value *condValue = branch->getCondition();
                        expr cond = getSymVars(symbolicVars, condValue);
                        s.push();
                        addCondition(ctx, s, cond, true);
                        /*
                        for (unsigned i = 0; i < s.assertions().size(); ++i) {
                            std::cout << "conditions : " << s.assertions()[i] << "\n";
                        }
                        */
                        if (s.check() == sat) {
                            TRAVERSE(*branch->getSuccessor(0), &BB, ctx, s, symbolicVars, symbolicMem, currentPath, loopUnrollCount);
                        }
                        s.pop();

                        s.push();
                        addCondition(ctx, s, cond, false);
                        if (s.check() == sat) {
                            TRAVERSE(*branch->getSuccessor(1), &BB, ctx, s, symbolicVars, symbolicMem, currentPath, loopUnrollCount);
                        }
                        s.pop();
                    } else {
                        TRAVERSE(*branch->getSuccessor(0), &BB, ctx, s, symbolicVars, symbolicMem, currentPath, loopUnrollCount);
                    }
                } else {
                    updateSymbolicValue(&I, ctx, symbolicVars, symbolicMem);
                }

                // Doing analysis during symbolic execution to improve performance
                analyzeInstruction(&I, ctx, symbolicVars, symbolicMem, "blob");
                if (auto CI = dyn_cast<CallInst>(&I)) {
                    Function *callee = CI->getCalledFunction();
                    MyFunctionCall result;
                    if (!callee) {
                        outs() << *CI << "\n";
                        errorExit("couldn't get a callee function");
                    }
                    if (syscallDic.find(callee->getName().str()) != syscallDic.end()) {
                        MyFunctionCall fc = getCallInstArgs(CI, symbolicVars, symbolicMem);
                        syscalls.push_back(fc);
                    }
                }
            }
            currentPath.pop_back();
        }

        expr getSymbolicValue(Value *v, context &ctx, std::map<Value *, expr> &symbolicVars, expr &symbolicMem) {
            if (checkSymVars(symbolicVars, v)) {
                return getSymVars(symbolicVars, v);
            }
            if (auto *arg = dyn_cast<Argument>(v)) {
                updateSymbolicValue(v, ctx, symbolicVars, symbolicMem);
                return getSymVars(symbolicVars, v);
            } else if (isa<PHINode>(v)) {
                updateSymbolicValue(v, ctx, symbolicVars, symbolicMem);
                return getSymVars(symbolicVars, v);
            } else if (isa<GlobalVariable>(v)) {
                updateSymbolicValue(v, ctx, symbolicVars, symbolicMem);
                return getSymVars(symbolicVars, v);
            } else if (auto *constPtr = dyn_cast<ConstantPointerNull>(v)) {
                return ctx.bv_val(0, PTR_BIT_); 
            } else if (auto *constExpr = dyn_cast<llvm::ConstantExpr>(v)) {
                Instruction *i = constExpr->getAsInstruction();
                if (GetElementPtrInst *gep = dyn_cast<GetElementPtrInst>(i)) {
                    expr res = handleGetElementPtr(gep, ctx, symbolicVars, symbolicMem);
                    gep->deleteValue();
                    return res;
                }
                return getSymbolicValue(i, ctx, symbolicVars, symbolicMem);
            } else if (auto *constInt = dyn_cast<ConstantInt>(v)) {
                if (auto *integerType = dyn_cast<IntegerType>(constInt->getType())) {
                    return ctx.bv_val(constInt->getZExtValue(), integerType->getBitWidth());
                } else {
                    errorExit("ConstantInt is not IntegerType");
                }
            } else if (auto *inst = dyn_cast<Instruction>(v)) {
                updateSymbolicValue(v, ctx, symbolicVars, symbolicMem);
                return getSymVars(symbolicVars, v);
            } else if (auto *constVector = dyn_cast<ConstantDataVector>(v)) {
                expr result(ctx);
                for (unsigned i = 0; i < constVector->getNumElements(); ++i) {
                    Value *element = constVector->getElementAsConstant(i);
                    expr elemExpr = getSymbolicValue(element, ctx, symbolicVars, symbolicMem);
                    if (i == 0) {
                        result = elemExpr;
                    } else {
                        result = concat(elemExpr, result); 
                    }
                }
                return result;
            } else if (auto *vecType = dyn_cast<FixedVectorType>(v->getType())) {
                unsigned numElements = vecType->getNumElements();
                unsigned elemBitWidth = getBitWidth(vecType->getElementType());
                z3::expr_vector vec(ctx);
                if (isa<PoisonValue>(v)) {
                    for (int i = 0; i < numElements; i++) {
                        vec.push_back(ctx.bv_val(0,elemBitWidth));
                    }
                } else {
                    errorExit("unhandled vector handling in getSymbolicValue");
                }
                return concat(vec);
            } else {
                outs() << *v << "\n";
                if (dyn_cast<ConstantData>(v)) {
                    outs() << "true\n";
                }
                errorExit("unknown Value type in getSymbolicValue");
            }
            return expr(ctx);
        }

        std::string getName(Value *v) {
            std::stringstream ss;
            if (v->hasName())
                return v->getName().str();
            ss << "unnamed" << g_unnamed_cnt++;
            return ss.str();
        }

        expr createSymbolicVar(context &ctx, std::string name, Type* type) {
            expr result(ctx);
            if (type->isIntegerTy())
                result = ctx.bv_const(name.c_str(), type->getIntegerBitWidth());
            else if (type->isPointerTy())
                result = ctx.bv_const(name.c_str(), PTR_BIT_);
            else if (type->isVoidTy())
                result = ctx.bv_const(name.c_str(), PTR_BIT_);
            else {
                errorExit("unknown type in creating symbolic var");
            }
            return result;
        }

        expr handleGetElementPtr(GetElementPtrInst *GEP, context &ctx, std::map<Value *, expr> &symbolicVars, expr &symbolicMem ) {
            Value *basePtr = GEP->getPointerOperand();
            expr baseExpr = getSymbolicValue(basePtr, ctx, symbolicVars, symbolicMem);

            const DataLayout &DL = M_->getDataLayout();
            expr offset = ctx.bv_val(0, PTR_BIT_);

            for (auto ii = gep_type_begin(GEP), ie = gep_type_end(GEP); ii != ie; ++ii) {
                Value *index = ii.getOperand();
                if (auto structType = ii.getStructTypeOrNull()) {
                    uint64_t memberIdx = cast<ConstantInt>(index)->getZExtValue();
                    uint64_t memberOffset = DL.getStructLayout(structType)->getElementOffset(memberIdx);
                    offset = offset + ctx.bv_val(memberOffset, PTR_BIT_);
                    continue;
                }

                // this is for array, pointer ..
                expr index_bv = getSymbolicValue(index, ctx, symbolicVars, symbolicMem);
                uint64_t elementSize = DL.getTypeAllocSize(ii.getIndexedType());
                uint64_t indexWidth = index->getType()->getIntegerBitWidth();
                if (indexWidth != PTR_BIT_) {
                    offset = offset + z3::zext(index_bv, PTR_BIT_ - indexWidth) * ctx.bv_val(elementSize, PTR_BIT_);
                } else {
                    offset = offset + index_bv * ctx.bv_val(elementSize, PTR_BIT_);
                }
            }
            return baseExpr + offset;
        }

        unsigned getBitWidth(Type *type) {
            if (type->isIntegerTy()) {
                return type->getIntegerBitWidth();
            } else if (type->isPointerTy()) {
                return PTR_BIT_;
            } else if (type->isVectorTy()) {
                VectorType *vectorType = dyn_cast<VectorType>(type);
                unsigned elementBitWidth = getBitWidth(vectorType->getElementType());
                return elementBitWidth * vectorType->getElementCount().getFixedValue();
            } else {
                outs() << *type << "\n";
                errorExit("invalid pointer operand type");
                return 0;
            }
        }

        void updateSymbolicValue(Value *v, context &ctx, std::map<Value *, expr> &symbolicVars, expr &symbolicMem) {
            expr result(ctx);
            if (auto *arg = dyn_cast<Argument>(v)) {
                result = createSymbolicVar(ctx, getName(v), arg->getType());
            } else if (auto *phi = dyn_cast<PHINode>(v)) {
                bool flag = true;
                for (unsigned i = 0; i < phi->getNumIncomingValues(); ++i) {
                    BasicBlock *incomingBlock = phi->getIncomingBlock(i);
                    if (prevBlock_ == incomingBlock) {
                        Value *incomingValue = phi->getIncomingValue(i);
                        result = getSymbolicValue(incomingValue, ctx, symbolicVars, symbolicMem);
                        flag = false;
                        break;
                    }
                }
                if (flag)
                    errorExit("previous block was not found");
            } else if (auto *globalVar = dyn_cast<GlobalVariable>(v)) {
                result = createSymbolicVar(ctx, getName(v), globalVar->getType());
            } else if (auto *inst = dyn_cast<Instruction>(v)) {
                if (auto *loadInst = dyn_cast<LoadInst>(inst)) {
                    Value *ptr = loadInst->getPointerOperand();
                    Type *ptrType = loadInst->getPointerOperandType();
                    if (!ptrType->isPointerTy()) 
                        errorExit("load ptr is not ptr");
                    Type *elemType = ptrType->getPointerElementType();
                    unsigned bitWidth = getBitWidth(elemType);
                    expr ptrExpr = getSymbolicValue(ptr, ctx, symbolicVars, symbolicMem);
                    result = read(symbolicMem, ptrExpr, bitWidth, ctx);
                } else if (inst->getOpcode() == Instruction::Alloca) {
                    result = createSymbolicVar(ctx, getName(v), inst->getType());
                } else if (inst->getOpcode() == Instruction::BitCast) {
                    Value *operand = inst->getOperand(0);
                    result = getSymbolicValue(operand, ctx, symbolicVars, symbolicMem);
                } else if (auto *zext = llvm::dyn_cast<llvm::ZExtInst>(inst)) {
                    Value *operand = zext->getOperand(0);
                    expr val = getSymbolicValue(operand, ctx, symbolicVars, symbolicMem);
                    uint64_t srcBitWidth = operand->getType()->getIntegerBitWidth();
                    uint64_t dstBitWidth = zext->getType()->getIntegerBitWidth();
                    result = z3::zext(val, dstBitWidth - srcBitWidth);
                } else if (auto *sext = llvm::dyn_cast<llvm::SExtInst>(inst)) {
                    Value *operand = sext->getOperand(0);
                    expr val = getSymbolicValue(operand, ctx, symbolicVars, symbolicMem);
                    uint64_t srcBitWidth = operand->getType()->getIntegerBitWidth();
                    uint64_t dstBitWidth = sext->getType()->getIntegerBitWidth();
                    result = z3::sext(val, dstBitWidth - srcBitWidth);
                } else if (auto *trunc = llvm::dyn_cast<llvm::TruncInst>(inst)) {
                    Value *operand = trunc->getOperand(0);
                    expr val = getSymbolicValue(operand, ctx, symbolicVars, symbolicMem);
                    uint64_t dstBitWidth = trunc->getType()->getIntegerBitWidth();
                    result = val.extract(dstBitWidth - 1, 0);
                } else if (auto *inttoptr = llvm::dyn_cast<llvm::IntToPtrInst>(inst)) {
                    Value *operand = inst->getOperand(0);
                    result = getSymbolicValue(operand, ctx, symbolicVars, symbolicMem);
                } else if (auto *inttoptr = llvm::dyn_cast<llvm::PtrToIntInst>(inst)) {
                    Value *operand = inst->getOperand(0);
                    result = getSymbolicValue(operand, ctx, symbolicVars, symbolicMem);
                } else if (auto *store = llvm::dyn_cast<llvm::StoreInst>(inst)) {
                    Value *ptrOperand = store->getPointerOperand();
                    Value *valOperand = store->getValueOperand();
                    Type *valType = valOperand->getType();
                    expr ptrExpr = getSymbolicValue(ptrOperand, ctx, symbolicVars, symbolicMem);
                    expr valueExpr = getSymbolicValue(valOperand, ctx, symbolicVars, symbolicMem);
                    unsigned bitWidth = getBitWidth(valType);
                    write(symbolicMem, ptrExpr, valueExpr, bitWidth, ctx);
                    return; // store doesn't have a lvalue
                } else if (auto *icmp = dyn_cast<ICmpInst>(inst)) {
                    Value *lhs = icmp->getOperand(0);
                    Value *rhs = icmp->getOperand(1);
                    expr lhs_expr = getSymbolicValue(lhs, ctx, symbolicVars, symbolicMem);
                    expr rhs_expr = getSymbolicValue(rhs, ctx, symbolicVars, symbolicMem);
                    expr lhs_int(ctx), rhs_int(ctx);
                    bool is_signed = false;

                    if (icmp->isSigned())
                        is_signed = true;

                    if (lhs_expr.is_bv())
                        lhs_int = bv2int(lhs_expr, is_signed);
                    else
                        lhs_int = lhs_expr;

                    if (rhs_expr.is_bv())
                        rhs_int = bv2int(rhs_expr, is_signed);
                    else
                        rhs_int = rhs_expr;

                    if (!lhs_int.is_int() || !rhs_int.is_int()) {
                        errorExit("error in handling cmp");
                    }

                    expr test(ctx);
                    switch (icmp->getPredicate()) {
                        case CmpInst::ICMP_EQ:
                            //std::cout << "icmp eq : " << lhs_int.simplify() << " -- vs --" << rhs_int.simplify() << "\n";
                            result = (lhs_int == rhs_int);
                            //test = result == true;
                            //std::cout << "icmp eq : " << test << "\n";
                            break;
                        case CmpInst::ICMP_NE:
                            result = lhs_int != rhs_int;
                            break;
                        case CmpInst::ICMP_UGT:
                        case CmpInst::ICMP_SGT:
                            result = lhs_int > rhs_int;
                            break;
                        case CmpInst::ICMP_UGE:
                        case CmpInst::ICMP_SGE:
                            result = lhs_int >= rhs_int;
                            break;
                        case CmpInst::ICMP_ULT:
                        case CmpInst::ICMP_SLT:
                            result = lhs_int < rhs_int;
                            break;
                        case CmpInst::ICMP_ULE:
                        case CmpInst::ICMP_SLE:
                            result = lhs_int <= rhs_int;
                            break;
                        default:
                            errs() << "exceptional case in icmp instruction\n";
                            result = ctx.bool_val(true); 
                            break;
                    }
                } else if (auto *GEP = dyn_cast<GetElementPtrInst>(inst)) {
                    Value *basePtr = GEP->getPointerOperand();
                    expr baseExpr = getSymbolicValue(basePtr, ctx, symbolicVars, symbolicMem);

                    const DataLayout &DL = M_->getDataLayout();
                    expr offset = ctx.bv_val(0, PTR_BIT_);

                    for (auto ii = gep_type_begin(GEP), ie = gep_type_end(GEP); ii != ie; ++ii) {
                        Value *index = ii.getOperand();
                        if (auto structType = ii.getStructTypeOrNull()) {
                            uint64_t memberIdx = cast<ConstantInt>(index)->getZExtValue();
                            uint64_t memberOffset = DL.getStructLayout(structType)->getElementOffset(memberIdx);
                            offset = offset + ctx.bv_val(memberOffset, PTR_BIT_);
                            continue;
                        }

                        // this is for array, pointer ..
                        expr index_bv = getSymbolicValue(index, ctx, symbolicVars, symbolicMem);
                        uint64_t elementSize = DL.getTypeAllocSize(ii.getIndexedType());
                        uint64_t indexWidth = index->getType()->getIntegerBitWidth();
                        if (indexWidth != PTR_BIT_) {
                            offset = offset + z3::zext(index_bv, PTR_BIT_ - indexWidth) * ctx.bv_val(elementSize, PTR_BIT_);
                        } else {
                            offset = offset + index_bv * ctx.bv_val(elementSize, PTR_BIT_);
                        }
                    }
                    result = baseExpr + offset;
                } else if (auto *binop = dyn_cast<BinaryOperator>(inst)) {
                    expr lhs = getSymbolicValue(inst->getOperand(0), ctx, symbolicVars, symbolicMem);
                    expr rhs = getSymbolicValue(inst->getOperand(1), ctx, symbolicVars, symbolicMem);

                    switch (inst->getOpcode()) {
                        case Instruction::Add:
                            result = lhs + rhs;
                            break;
                        case Instruction::Sub:
                            result = lhs - rhs;
                            break;
                        case Instruction::Mul:
                            result = lhs * rhs;
                            break;
                        case Instruction::SDiv:
                            result = lhs / rhs;
                            break;
                        case Instruction::UDiv:
                            result = lhs / rhs; 
                            break;
                        case Instruction::SRem:
                            result = mod(lhs, rhs);
                            break;
                        case Instruction::URem:
                            result = mod(lhs, rhs); 
                            break;
                        case Instruction::And:
                            result = lhs & rhs;
                            break;
                        case Instruction::Or:
                            result = lhs | rhs;
                            break;
                        case Instruction::Xor:
                            result = lhs ^ rhs;
                            break;
                        case Instruction::Shl:
                            result = shl(lhs, rhs);
                            break;
                        case Instruction::LShr:
                            result = lshr(lhs, rhs); 
                            break;
                        case Instruction::AShr:
                            result = ashr(lhs, rhs); 
                            break;
                        default:
                            errorExit("unhandled opcode in binop");
                    }
                } else if (auto *atomicrmw = dyn_cast<AtomicRMWInst>(inst)) {
                    // Handle atomicrmw instruction
                    Value *ptrOperand = atomicrmw->getPointerOperand();
                    Value *valOperand = atomicrmw->getValOperand();
                    expr ptrExpr = getSymbolicValue(ptrOperand, ctx, symbolicVars, symbolicMem);
                    expr valueExpr = getSymbolicValue(valOperand, ctx, symbolicVars, symbolicMem);
                    unsigned bitWidth = getBitWidth(valOperand->getType());

                    // Perform the atomic operation
                    expr oldValue = read(symbolicMem, ptrExpr, bitWidth, ctx);
                    expr newValue(ctx);
                    switch (atomicrmw->getOperation()) {
                        case AtomicRMWInst::Add:
                            newValue = oldValue + valueExpr;
                            break;
                        case AtomicRMWInst::Sub:
                            newValue = oldValue - valueExpr;
                            break;
                        case AtomicRMWInst::And:
                            newValue = oldValue & valueExpr;
                            break;
                        case AtomicRMWInst::Nand:
                            newValue = ~(oldValue & valueExpr);
                            break;
                        case AtomicRMWInst::Or:
                            newValue = oldValue | valueExpr;
                            break;
                        case AtomicRMWInst::Xor:
                            newValue = oldValue ^ valueExpr;
                            break;
                        case AtomicRMWInst::Max:
                            newValue = ite(oldValue > valueExpr, oldValue, valueExpr);
                            break;
                        case AtomicRMWInst::Min:
                            newValue = ite(oldValue < valueExpr, oldValue, valueExpr);
                            break;
                        case AtomicRMWInst::UMax:
                            newValue = ite(z3::ugt(oldValue, valueExpr), oldValue, valueExpr);
                            break;
                        case AtomicRMWInst::UMin:
                            newValue = ite(z3::ult(oldValue, valueExpr), oldValue, valueExpr);
                            break;
                        case AtomicRMWInst::Xchg:
                            newValue = valueExpr;
                            break;
                        default:
                            errorExit("unhandled atomicrmw operation");
                    }
                    write(symbolicMem, ptrExpr, newValue, bitWidth, ctx);
                    result = oldValue; // atomicrmw returns the old value
                } else if (auto *callInst = dyn_cast<CallInst>(inst)) {
                    Function *f = callInst->getCalledFunction();
                    if (f) {
                        // handling memcpy and memset
                        if (f->getName().startswith("llvm.memcpy") || f->getName().str() == "memcpy") {
                            auto memcpy = [&](expr dst, expr src, expr size, expr m) {
                                std::stringstream ss;
                                ss << "ptr" << g_ptr_cnt++;
                                expr ptr = ctx.bv_const(ss.str().c_str(), PTR_BIT_);
                                return lambda(ptr, ite(dst <= ptr && ptr < dst + size, select(m, src + (ptr - dst)), select(m, ptr)));
                            };
                            expr dst = getSymbolicValue(callInst->getArgOperand(0), ctx, symbolicVars, symbolicMem);
                            expr src = getSymbolicValue(callInst->getArgOperand(1), ctx, symbolicVars, symbolicMem);
                            expr size = getSymbolicValue(callInst->getArgOperand(2), ctx, symbolicVars, symbolicMem);
                            symbolicMem = memcpy(dst, src, size, symbolicMem);
                        } else if (f->getName().startswith("llvm.memset") || f->getName().str() == "memset") {
                            auto memset = [&](expr str, expr c, expr n, expr m) {
                                std::stringstream ss;
                                ss << "ptr" << g_ptr_cnt++;
                                expr ptr = ctx.bv_const(ss.str().c_str(), PTR_BIT_);
                                return lambda(ptr, ite(str <= ptr && ptr < str + n, c, select(m, ptr)));
                            };
                            expr mem = getSymbolicValue(callInst->getArgOperand(0), ctx, symbolicVars, symbolicMem);
                            expr c = getSymbolicValue(callInst->getArgOperand(1), ctx, symbolicVars, symbolicMem);
                            expr n = getSymbolicValue(callInst->getArgOperand(2), ctx, symbolicVars, symbolicMem);
                            symbolicMem = memset(mem, c, n, symbolicMem);
                        }
                    }
                    if (!f->getName().startswith("calloc") && !f->getName().startswith("malloc")) {
                        callInstMap[getName(inst)] = callInst;
                    }
                    result = createSymbolicVar(ctx, getName(inst), callInst->getType());
                } else if (auto *selectInst = dyn_cast<SelectInst>(inst)) {
                    // Get the three operands of the select instruction
                    Value *cond = selectInst->getCondition();
                    Value *trueValue = selectInst->getTrueValue();
                    Value *falseValue = selectInst->getFalseValue();

                    // Get the symbolic expressions for the condition and the true/false values
                    expr condExpr = getSymbolicValue(cond, ctx, symbolicVars, symbolicMem);
                    expr trueExpr = getSymbolicValue(trueValue, ctx, symbolicVars, symbolicMem);
                    expr falseExpr = getSymbolicValue(falseValue, ctx, symbolicVars, symbolicMem);

                    if (trueExpr.is_bv() && falseExpr.is_bool()) {
                        expr newExpr(ctx);
                        if (trueExpr.is_bv()) {
                            unsigned bvsize = trueExpr.get_sort().bv_size();
                            if (bvsize == 1) {
                                newExpr = (trueExpr == ctx.bv_val(1,1));
                            } else {
                                errorExit("error in handling SelectInst");
                            }
                        } else {
                            errorExit("error in handling SelectInst");
                        }
                        result = ite(condExpr, newExpr, falseExpr);
                    } else {
                        if (trueExpr.get_sort().sort_kind() != falseExpr.get_sort().sort_kind()) {
                            errorExit("error in handling SelectInst (type mismatch)");
                        }
                        // Create the symbolic expression for the select instruction
                        result = ite(condExpr, trueExpr, falseExpr);
                    }
                } else if (auto *insertElement = dyn_cast<InsertElementInst>(inst)) {
                    Value *vecOperand = insertElement->getOperand(0);
                    Value *elemOperand = insertElement->getOperand(1);
                    Value *idxOperand = insertElement->getOperand(2);

                    unsigned index = 0;
                    if (auto *constIdx = dyn_cast<ConstantInt>(idxOperand)) {
                        index = constIdx->getZExtValue();
                    } else {
                        errorExit("Index in insertelement is not a constant integer");
                    }

                    auto *vecType = cast<FixedVectorType>(vecOperand->getType());
                    unsigned numElements = vecType->getNumElements();
                    unsigned elemBitWidth = getBitWidth(vecType->getElementType());

                    expr vecExpr = getSymbolicValue(vecOperand, ctx, symbolicVars, symbolicMem);
                    expr elemExpr = getSymbolicValue(elemOperand, ctx, symbolicVars, symbolicMem);

                    z3::expr_vector newVec(ctx);
                    for (int i = 0; i < numElements; i++) {
                        if (i == index) {
                            newVec.push_back(elemExpr);
                        } else {
                            unsigned high = (i + 1) * elemBitWidth - 1;
                            unsigned low = i * elemBitWidth;
                            newVec.push_back(vecExpr.extract(high,low));
                        }
                    }
                    result = concat(newVec);
                } else {
                    outs() << *inst << "\n";
                    errorExit("unhandled opcode");
                }
            } else {
                errs() << "unhandled!! " << *v  << " type : " << *v->getType() << "\n" ;
            }

            pushSymVars(symbolicVars, v, result);
            return;
        }

        int z3_test() {
            context c;
            expr m1 = c.constant("m1", c.array_sort(c.int_sort(), c.int_sort()));

            auto memcpy = [&](expr dst, expr src, expr size, expr m) {
                expr ptr = c.int_const("ind3x");
                return lambda(ptr, ite(dst <= ptr && ptr < dst + size, select(m, src + (ptr - dst)), select(m, ptr)));
            };

            solver s(c);
            m1 = store(m1, c.int_val(101), c.int_val(0x1234));
            m1 = store(m1, c.int_val(201), c.int_val(0x5678));
            m1 = memcpy(c.int_val(100), c.int_val(200), c.int_val(2), m1);
            s.add(select(m1, c.int_val(101)) == select(m1, c.int_val(201)));

            std::cout << s.check() << std::endl;
            return 0;
        }

        bool runOnFunction(Function &F) override {
            if (F.getName().str() != "harness")
                return false;

            signal(SIGINT, signalHandler);
            signal(SIGSEGV, signalHandler);

            int shm_fd = shm_open(SHM_NAME, O_CREAT | O_RDWR, 0666);
            if (shm_fd == -1) {
                perror("shm_open");
                exit(-1);
            }
            ftruncate(shm_fd, sizeof(int) + sizeof(pthread_mutex_t) + sizeof(pthread_cond_t));

            void *shm_ptr = mmap(0, sizeof(int) + sizeof(pthread_mutex_t) + sizeof(pthread_cond_t), PROT_READ | PROT_WRITE, MAP_SHARED, shm_fd, 0);
            if (shm_ptr == MAP_FAILED) {
                perror("mmap");
                exit(-1);
            }

            active_process_count = (int *)shm_ptr;
            mutex = (pthread_mutex_t *)((uint64_t)shm_ptr + sizeof(int));
            cond_var = (pthread_cond_t *)((uint64_t)shm_ptr + sizeof(int) + sizeof(pthread_mutex_t));

            *active_process_count = 1;

            pthread_mutexattr_t mutex_attr;
            pthread_condattr_t cond_attr;

            pthread_mutexattr_init(&mutex_attr);
            pthread_mutexattr_setpshared(&mutex_attr, PTHREAD_PROCESS_SHARED);
            pthread_mutex_init(mutex, &mutex_attr);

            pthread_condattr_init(&cond_attr);
            pthread_condattr_setpshared(&cond_attr, PTHREAD_PROCESS_SHARED);
            pthread_cond_init(cond_var, &cond_attr);

            M_ = F.getParent();
            LI_ = &getAnalysis<LoopInfoWrapperPass>().getLoopInfo();
            std::string targetTriple = M_->getTargetTriple();
            if (targetTriple.find("x86_64") != std::string::npos) {
                PTR_BIT_ = 64;
                VALUE_BIT_ = 8;
            } else if (targetTriple.find("x86") != std::string::npos) {
                PTR_BIT_ = 32;
                VALUE_BIT_ = 4;
            } else {
                errorExit("unknown architecture");
            }
            context ctx;
            solver s(ctx);

            BasicBlock &entryBlock = F.getEntryBlock();
            z3::sort address_sort = ctx.bv_sort(PTR_BIT_);
            z3::sort value_sort = ctx.bv_sort(VALUE_BIT_);
            z3::expr symbolicMem = ctx.constant("symMem", ctx.array_sort(ctx.bv_sort(PTR_BIT_), ctx.bv_sort(VALUE_BIT_)));

            std::map<Value*, expr> symbolicVars;
            std::vector<BasicBlock*> currentPath;
            std::map<Loop*, int> loopUnrollCount;
            matcher_.load();

            traverse(entryBlock, ctx, s, symbolicVars, symbolicMem, currentPath, loopUnrollCount);

            // int status;
            // while ((waitpid(-1, &status, 0)) > 0);

            while (*active_process_count > 1);

            munmap(shm_ptr, sizeof(int) + sizeof(pthread_mutex_t) + sizeof(pthread_cond_t));
            shm_unlink(SHM_NAME);

            return true;
        }
    };
    char TraceGeneratorPass::ID = 0;
    int TraceGeneratorPass::g_ptr_cnt = 0;
    int TraceGeneratorPass::g_unnamed_cnt = 0;
    RegisterPass<TraceGeneratorPass> X("trace_generator", "trace_generator");
}
