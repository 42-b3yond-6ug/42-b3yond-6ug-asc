//  BandFuzz - collaborative fuzzing framework
//  Developed by Wenxuan Shi <wenxuan.shi@northwestern.edu>
//  Copyright 2024 Northwestern University. All rights reserved.

// This LLVM Pass is used to replace -fsanitize-coverage=trace-pc-guard. It supports the following features:
// 1. Compile-time or run-time selective instrumentation.
// 2. Compile-time or run-time early termination.
// 3. Mapping between source code location and instrumentation.

// LLVM Header Files
#include "llvm/ADT/ArrayRef.h"
#include "llvm/ADT/DenseSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/ADT/Triple.h"
#include "llvm/Analysis/EHPersonalities.h"
#include "llvm/Analysis/PostDominators.h"
#include "llvm/IR/Constant.h"
#include "llvm/IR/DataLayout.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/DerivedTypes.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/Function.h"
#include "llvm/IR/GlobalVariable.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Intrinsics.h"
#include "llvm/IR/LLVMContext.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/PassManager.h"
#include "llvm/IR/Type.h"
#include "llvm/InitializePasses.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/Casting.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/Debug.h"
#include "llvm/Support/SpecialCaseList.h"
#include "llvm/Support/VirtualFileSystem.h"
#include "llvm/Transforms/Instrumentation.h"
#include "llvm/Transforms/Instrumentation/SanitizerCoverage.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"

// STL Header Files
#include <fnmatch.h>
#include <fstream>
#include <list>
#include <string>
#include <unordered_set>

// Environment Variables used in this pass:
const char* IS_EARLYTERMINATION = "BANDFUZZ_EARLYTERMINATION";
const char* IS_SLICE = "BANDFUZZ_SLICE";
const char* SLICE_RESULT = "SLICE_RESULT";

using namespace llvm;

static std::list<std::string> allowListFiles;
static std::list<std::string> allowListFunctions;
static std::list<std::string> denyListFiles;
static std::list<std::string> denyListFunctions;

static std::list<std::string> allowSliceFunctions;
static std::list<std::string> allowSliceBlocks;

static std::string getSourceName(llvm::Function* F)
{
    auto entry = &F->getEntryBlock();
    BasicBlock::iterator IP = entry->getFirstInsertionPt();
    IRBuilder<> IRB(&(*IP));
    DebugLoc Loc = IP->getDebugLoc();

    if (Loc) {
        StringRef instFilename;
        DILocation* cDILoc = dyn_cast<DILocation>(Loc.getAsMDNode());
        if (cDILoc) {
            instFilename = cDILoc->getFilename();
        }

        // If the original location is empty, try using the inlined location
        if (instFilename.str().empty() && cDILoc) {
            DILocation* oDILoc = cDILoc->getInlinedAt();
            if (oDILoc) {
                instFilename = oDILoc->getFilename();
            }
        }
        return instFilename.str();
    }
    return F->getParent()->getSourceFileName();
}

bool isIgnoreFunction(const llvm::Function* F)
{
    static constexpr const char* ignoreList[] = {
        "asan.",
        "llvm.",
        "sancov.",
        "__ubsan",
        "ign.",
        "__afl",
        "_fini",
        "__libc_",
        "__asan",
        "__msan",
        "__cmplog",
        "__sancov",
        "__san",
        "__cxx_",
        "__decide_deferred",
        "_GLOBAL",
        "_ZZN6__asan",
        "_ZZN6__lsan",
        "msan.",
        "LLVMFuzzerM",
        "LLVMFuzzerC",
        "LLVMFuzzerI",
        "maybe_duplicate_stderr",
        "discard_output",
        "close_stdout",
        "dup_and_close_stderr",
        "maybe_close_fd_mask",
        "ExecuteFilesOnyByOne"
    };

    for (auto const& ignoreListFunc : ignoreList) {
        if (F->getName().startswith(ignoreListFunc)) {
            return true;
        }
    }

    static constexpr const char* ignoreSubstringList[] = {
        "__asan", "__msan", "__ubsan", "__lsan", "__san",
        "__sanitize", "DebugCounter", "DwarfDebug", "DebugLoc"
    };

    for (auto const& ignoreListFunc : ignoreSubstringList) {
        if (StringRef::npos != F->getName().find(ignoreListFunc)) {
            return true;
        }
    }
    return false;
}

void scanForDangerousFunctions(llvm::Module* M)
{
    if (!M)
        return;

    // ignore functions that are used as resolver (ifuncs)
    for (GlobalIFunc& IF : M->ifuncs()) {
        StringRef ifunc_name = IF.getName();
        Constant* r = IF.getResolver();
        if (r->getNumOperands() == 0)
            continue;

        StringRef r_name = cast<Function>(r->getOperand(0))->getName();
        denyListFunctions.push_back(r_name.str());
    }

    // ignore global constructors
    GlobalVariable* GV = M->getNamedGlobal("llvm.global_ctors");
    if (!GV || GV->isDeclaration() || GV->hasLocalLinkage())
        return;

    ConstantArray* InitList = dyn_cast<ConstantArray>(GV->getInitializer());
    if (!InitList)
        return;

    for (unsigned i = 0, e = InitList->getNumOperands(); i != e; ++i) {
        ConstantStruct* CS = dyn_cast<ConstantStruct>(InitList->getOperand(i));
        if (!CS || CS->getNumOperands() < 2)
            return;

        if (CS->getOperand(1)->isNullValue())
            break; // Found a null terminator, stop here.

        ConstantInt* CI = dyn_cast<ConstantInt>(CS->getOperand(0));
        int Priority = CI ? CI->getSExtValue() : 0;

        Constant* FP = CS->getOperand(1);
        if (ConstantExpr* CE = dyn_cast<ConstantExpr>(FP))
            if (CE->isCast())
                FP = CE->getOperand(0);

        Function* F = dyn_cast<Function>(FP);
        if (F && !F->isDeclaration() && strncmp(F->getName().str().c_str(), "__afl", 5) != 0) {
            fprintf(stderr,
                "Note: Found constructor function %s with prio "
                "%u, we will not instrument this, putting it into a "
                "block list.\n",
                F->getName().str().c_str(), Priority);
            denyListFunctions.push_back(F->getName().str());
        }
    }
}

bool isInList(const std::list<std::string>& list, const std::string& text)
{
    for (const auto& item : list)
        if (text.length() >= item.length() && fnmatch(item.c_str(), text.c_str(), 0) == 0)
            return true;
    return false;
}

bool allowedByLists(llvm::Function* F)
{
    bool return_default = true;
    if (!F->size() || isIgnoreFunction(F)) {
        return false;
    }

    std::string instFunction = F->getName().str();
    std::string source_file = getSourceName(F);

    if (!denyListFunctions.empty() && isInList(denyListFunctions, instFunction)) {
        return false;
    }

    if (!denyListFiles.empty() && !source_file.empty() && isInList(denyListFiles, source_file)) {
        return false;
    }

    if (!allowListFiles.empty() || !allowListFunctions.empty()) {
        return_default = false;

        if (!allowListFunctions.empty() && isInList(allowListFunctions, instFunction)) {
            return true;
        }

        if (!allowListFiles.empty() && !source_file.empty() && isInList(allowListFiles, source_file)) {
            return true;
        }

        if (source_file.empty()) {
            return false;
        }
    }

    return return_default;
}

#define DEBUG_TYPE "sancov"

static const uint64_t SanCtorAndDtorPriority = 2;

const char SanCovModuleCtorTracePcGuardName[] = "sancov.module_ctor_trace_pc_guard";
const char SanCovModuleCtorTracePcGuardLocName[] = "sancov.module_ctor_trace_pc_guard_loc";

const char SanCovTracePCGuardInitName[] = "__sanitizer_cov_trace_pc_guard_init";
const char SanCovTracePCGuardLocInitName[] = "__sanitizer_cov_trace_pc_guard_loc_init";
const char SanCovTracePCGuardName[] = "__sanitizer_cov_trace_pc_guard";

const char SanCovGuardsSectionName[] = "sancov_guards";
const char SanCovGuardsLocSectionName[] = "sancov_guards_loc";

const char ExitFuncName[] = "exit";

namespace {

SanitizerCoverageOptions OverrideFromCL(SanitizerCoverageOptions Options)
{
    Options.CoverageType = SanitizerCoverageOptions::SCK_Edge;
    Options.NoPrune = true;
    Options.TracePCGuard = true;
    return Options;
}

using DomTreeCallback = function_ref<const DominatorTree*(Function& F)>;
using PostDomTreeCallback = function_ref<const PostDominatorTree*(Function& F)>;

class BandFuzzSanCov
    : public PassInfoMixin<BandFuzzSanCov> {

public:
    BandFuzzSanCov(
        const SanitizerCoverageOptions& Options = SanitizerCoverageOptions())
        : Options(OverrideFromCL(Options))
    {
    }

    PreservedAnalyses run(Module& M, ModuleAnalysisManager& MAM);
    bool instrumentModule(Module& M, DomTreeCallback DTCallback,
        PostDomTreeCallback PDTCallback);

private:
    void UpdateDummyBlocks(Function& F);
    void parseSliceFile(const std::string& filename);
    void instrumentFunction(Function& F, DomTreeCallback DTCallback,
        PostDomTreeCallback PDTCallback);
    bool InjectCoverage(Function& F, ArrayRef<BasicBlock*> AllBlocks,
        bool IsLeafFunc = true);
    GlobalVariable* CreateFunctionLocalArrayInSection(size_t NumElements,
        Function& F, Type* Ty,
        const char* Section);
    GlobalVariable* CreateGuardLocArray(Function& F, ArrayRef<BasicBlock*> AllBlocks);
    GlobalVariable* CreatePCArray(Function& F, ArrayRef<BasicBlock*> AllBlocks);
    void CreateFunctionLocalArrays(Function& F, ArrayRef<BasicBlock*> AllBlocks,
        uint32_t special);
    void InjectCoverageAtBlock(Function& F, BasicBlock& BB, size_t Idx,
        bool IsLeafFunc = true);
    void InjectTracePCGuard(InstrumentationIRBuilder& IRB, size_t Idx);
    Function* CreateInitCallsForSections(Module& M, const char* CtorName,
        const char* InitFunctionName, Type* Ty,
        const char* Section);
    std::pair<Value*, Value*> CreateSecStartEnd(Module& M, const char* Section,
        Type* Ty);

    void SetNoSanitizeMetadata(Instruction* I)
    {
        I->setMetadata(LLVMContext::MD_nosanitize, MDNode::get(*C, std::nullopt));
    }

    std::string getSectionName(const std::string& Section) const;
    std::string getSectionStart(const std::string& Section) const;
    std::string getSectionEnd(const std::string& Section) const;
    FunctionCallee SanCovTracePC, SanCovTracePCGuard;
    FunctionCallee Exit;
    Type *PtrTy, *IntptrTy, *IntptrPtrTy, *Int64Ty, *Int64PtrTy, *Int32Ty, *Int32PtrTy,
        *Int16Ty, *Int8Ty, *Int8PtrTy, *Int1Ty, *Int1PtrTy;
    Module* CurModule;
    std::string CurModuleUniqueId;
    Triple TargetTriple;
    LLVMContext* C;
    const DataLayout* DL;

    StructType* SanCovGuardsLocStructTy;

    GlobalVariable* FunctionGuardArray; // for trace-pc-guard.
    GlobalVariable* FunctionGuardLocArray; // for trace-pc-guard-loc.
    GlobalVariable* Function8bitCounterArray; // for inline-8bit-counters.
    GlobalVariable* FunctionBoolArray; // for inline-bool-flag.
    GlobalVariable* FunctionPCsArray; // for pc-table.
    SmallVector<GlobalValue*, 20> GlobalsToAppendToUsed;
    SmallVector<GlobalValue*, 20> GlobalsToAppendToCompilerUsed;
    DenseSet<BasicBlock*> DummyBlocks;

    SanitizerCoverageOptions Options;

    GlobalVariable* AFLMapPtr = NULL;
    ConstantInt* One = NULL;
    ConstantInt* Zero = NULL;

    // specific bandfuzz options
    bool early_termination = false;
    bool slice = false;
};

} // namespace

extern "C" ::llvm::PassPluginLibraryInfo LLVM_ATTRIBUTE_WEAK
llvmGetPassPluginInfo()
{
    return { LLVM_PLUGIN_API_VERSION, "BandFuzzSanCov", "v1.0",
        [](PassBuilder& PB) {
            PB.registerOptimizerEarlyEPCallback(
                [](ModulePassManager& MPM, OptimizationLevel OL) {
                    MPM.addPass(BandFuzzSanCov());
                });
        } };
}

// entry point for the pass, get called by LLVM.
// get domintor tree and post dominator tree, then instrument the module.
PreservedAnalyses BandFuzzSanCov::run(Module& M,
    ModuleAnalysisManager& MAM)
{
    BandFuzzSanCov ModuleSancov(Options);
    auto& FAM = MAM.getResult<FunctionAnalysisManagerModuleProxy>(M).getManager();
    auto DTCallback = [&FAM](Function& F) -> const DominatorTree* {
        return &FAM.getResult<DominatorTreeAnalysis>(F);
    };

    auto PDTCallback = [&FAM](Function& F) -> const PostDominatorTree* {
        return &FAM.getResult<PostDominatorTreeAnalysis>(F);
    };

    if (ModuleSancov.instrumentModule(M, DTCallback, PDTCallback))
        return PreservedAnalyses::none();
    return PreservedAnalyses::all();
}

bool BandFuzzSanCov::instrumentModule(
    Module& M, DomTreeCallback DTCallback, PostDomTreeCallback PDTCallback)
{
    // setup bandfuzz mode according to environment variables
    early_termination = !!getenv(IS_EARLYTERMINATION);
    slice = !!getenv(IS_SLICE);

    scanForDangerousFunctions(&M);

    if (slice)
        parseSliceFile(getenv(SLICE_RESULT));

    C = &(M.getContext());
    DL = &M.getDataLayout();
    CurModule = &M;
    CurModuleUniqueId = getUniqueModuleId(CurModule);
    TargetTriple = Triple(M.getTargetTriple());
    FunctionGuardArray = nullptr;
    FunctionGuardLocArray = nullptr;
    Function8bitCounterArray = nullptr;
    FunctionBoolArray = nullptr;
    FunctionPCsArray = nullptr;
    IntptrTy = Type::getIntNTy(*C, DL->getPointerSizeInBits());
    IntptrPtrTy = PointerType::getUnqual(IntptrTy);
    Type* VoidTy = Type::getVoidTy(*C);
    IRBuilder<> IRB(*C);
    Int64PtrTy = PointerType::getUnqual(IRB.getInt64Ty());
    Int32PtrTy = PointerType::getUnqual(IRB.getInt32Ty());
    Int8PtrTy = PointerType::getUnqual(IRB.getInt8Ty());
    Int1PtrTy = PointerType::getUnqual(IRB.getInt1Ty());
    Int64Ty = IRB.getInt64Ty();
    Int32Ty = IRB.getInt32Ty();
    Int16Ty = IRB.getInt16Ty();
    Int8Ty = IRB.getInt8Ty();
    Int1Ty = IRB.getInt1Ty();
    PtrTy = PointerType::getUnqual(*C); // a generic pointer type

    SanCovGuardsLocStructTy = StructType::get(*C, { PtrTy, Int64Ty, PtrTy, Int64Ty });

    LLVMContext& Ctx = M.getContext();
    One = ConstantInt::get(IntegerType::getInt8Ty(Ctx), 1);
    Zero = ConstantInt::get(IntegerType::getInt8Ty(Ctx), 0);

    // Make sure smaller parameters are zero-extended to i64 if required by the
    // target ABI.
    AttributeList SanCovTraceCmpZeroExtAL;
    SanCovTraceCmpZeroExtAL = SanCovTraceCmpZeroExtAL.addParamAttribute(*C, 0, Attribute::ZExt);
    SanCovTraceCmpZeroExtAL = SanCovTraceCmpZeroExtAL.addParamAttribute(*C, 1, Attribute::ZExt);

    SanCovTracePCGuard = M.getOrInsertFunction(SanCovTracePCGuardName, VoidTy, Int32PtrTy);

    Exit = M.getOrInsertFunction(ExitFuncName, VoidTy, Int32Ty);

    for (auto& F : M)
        instrumentFunction(F, DTCallback, PDTCallback);

    Function* Ctor = nullptr;

    if (FunctionGuardArray) {
        Ctor = CreateInitCallsForSections(M, SanCovModuleCtorTracePcGuardName,
            SanCovTracePCGuardInitName, Int32PtrTy,
            SanCovGuardsSectionName);
    }

    if (FunctionGuardLocArray) {
        Ctor = CreateInitCallsForSections(M, SanCovModuleCtorTracePcGuardLocName, SanCovTracePCGuardLocInitName, VoidTy, SanCovGuardsLocSectionName);

        // Create a weak init function, so we won't get complaints
        IRBuilder<> IRB(*C);
        FunctionType* FuncTy = FunctionType::get(VoidTy, { PtrTy, PtrTy }, false);
        Function* F = cast<Function>(M.getOrInsertFunction(SanCovTracePCGuardLocInitName, FuncTy).getCallee());
        F->setLinkage(GlobalValue::WeakAnyLinkage);
        BasicBlock* BB = BasicBlock::Create(*C, "", F);
        IRB.SetInsertPoint(BB);
        IRB.CreateRetVoid();
    }

    appendToUsed(M, GlobalsToAppendToUsed);
    appendToCompilerUsed(M, GlobalsToAppendToCompilerUsed);

    return true;
}

std::pair<Value*, Value*> BandFuzzSanCov::CreateSecStartEnd(
    Module& M, const char* Section, Type* Ty)
{
    // Use ExternalWeak so that if all sections are discarded due to section
    // garbage collection, the linker will not report undefined symbol errors.
    // Windows defines the start/stop symbols in compiler-rt so no need for
    // ExternalWeak.
    GlobalValue::LinkageTypes Linkage = TargetTriple.isOSBinFormatCOFF()
        ? GlobalVariable::ExternalLinkage
        : GlobalVariable::ExternalWeakLinkage;
    GlobalVariable* SecStart = new GlobalVariable(M, Ty, false, Linkage, nullptr,
        getSectionStart(Section));
    SecStart->setVisibility(GlobalValue::HiddenVisibility);
    GlobalVariable* SecEnd = new GlobalVariable(M, Ty, false, Linkage, nullptr,
        getSectionEnd(Section));
    SecEnd->setVisibility(GlobalValue::HiddenVisibility);
    IRBuilder<> IRB(M.getContext());
    if (!TargetTriple.isOSBinFormatCOFF())
        return std::make_pair(SecStart, SecEnd);

    // Account for the fact that on windows-msvc __start_* symbols actually
    // point to a uint64_t before the start of the array.
    auto SecStartI8Ptr = IRB.CreatePointerCast(SecStart, Int8PtrTy);
    auto GEP = IRB.CreateGEP(Int8Ty, SecStartI8Ptr,
        ConstantInt::get(IntptrTy, sizeof(uint64_t)));
    return std::make_pair(IRB.CreatePointerCast(GEP, PointerType::getUnqual(Ty)),
        SecEnd);
}

Function* BandFuzzSanCov::CreateInitCallsForSections(
    Module& M, const char* CtorName, const char* InitFunctionName, Type* Ty,
    const char* Section)
{
    auto SecStartEnd = CreateSecStartEnd(M, Section, Ty);
    auto SecStart = SecStartEnd.first;
    auto SecEnd = SecStartEnd.second;
    Function* CtorFunc;
    Type* PtrTy = PointerType::getUnqual(Ty);
    std::tie(CtorFunc, std::ignore) = createSanitizerCtorAndInitFunctions(
        M, CtorName, InitFunctionName, { PtrTy, PtrTy }, { SecStart, SecEnd });
    assert(CtorFunc->getName() == CtorName);

    if (TargetTriple.supportsCOMDAT()) {

        // Use comdat to dedup CtorFunc.
        CtorFunc->setComdat(M.getOrInsertComdat(CtorName));
        appendToGlobalCtors(M, CtorFunc, SanCtorAndDtorPriority, CtorFunc);

    } else {

        appendToGlobalCtors(M, CtorFunc, SanCtorAndDtorPriority);
    }

    if (TargetTriple.isOSBinFormatCOFF()) {

        // In COFF files, if the contructors are set as COMDAT (they are because
        // COFF supports COMDAT) and the linker flag /OPT:REF (strip unreferenced
        // functions and data) is used, the constructors get stripped. To prevent
        // this, give the constructors weak ODR linkage and ensure the linker knows
        // to include the sancov constructor. This way the linker can deduplicate
        // the constructors but always leave one copy.
        CtorFunc->setLinkage(GlobalValue::WeakODRLinkage);
    }

    return CtorFunc;
}

// True if block has successors and it dominates all of them.
static bool isFullDominator(const BasicBlock* BB, const DominatorTree* DT)
{

    if (succ_empty(BB))
        return false;

    return llvm::all_of(successors(BB), [&](const BasicBlock* SUCC) {
        return DT->dominates(BB, SUCC);
    });
}

// True if block has predecessors and it postdominates all of them.
static bool isFullPostDominator(const BasicBlock* BB,
    const PostDominatorTree* PDT)
{

    if (pred_empty(BB))
        return false;

    return llvm::all_of(predecessors(BB), [&](const BasicBlock* PRED) {
        return PDT->dominates(BB, PRED);
    });
}

static bool shouldInstrumentBlock(const Function& F, const BasicBlock* BB,
    const DominatorTree* DT,
    const PostDominatorTree* PDT,
    const SanitizerCoverageOptions& Options)
{

    // Don't insert coverage for blocks containing nothing but unreachable: we
    // will never call __sanitizer_cov() for them, so counting them in
    // NumberOfInstrumentedBlocks() might complicate calculation of code coverage
    // percentage. Also, unreachable instructions frequently have no debug
    // locations.
    if (isa<UnreachableInst>(BB->getFirstNonPHIOrDbgOrLifetime()))
        return false;

    // Don't insert coverage into blocks without a valid insertion point
    // (catchswitch blocks).
    if (BB->getFirstInsertionPt() == BB->end())
        return false;

    if (Options.NoPrune || &F.getEntryBlock() == BB)
        return true;

    // Do not instrument full dominators, or full post-dominators with multiple
    // predecessors.
    return !isFullDominator(BB, DT) && !(isFullPostDominator(BB, PDT) && !BB->getSinglePredecessor());
}

void BandFuzzSanCov::UpdateDummyBlocks(Function& F)
{
    DummyBlocks.clear();
    for (BasicBlock& BB : F) {
        Instruction* TI = BB.getTerminator();
        if (TI->getNumSuccessors() > 1 && !isa<IndirectBrInst>(TI))
            for (unsigned i = 0, e = TI->getNumSuccessors(); i != e; ++i) {
                auto dummy = SplitCriticalEdge(TI, i, CriticalEdgeSplittingOptions().setIgnoreUnreachableDests(), "dummy");
                if (dummy)
                    DummyBlocks.insert(dummy);
            }
    }
}

void BandFuzzSanCov::parseSliceFile(const std::string& slice)
{
    std::ifstream file(slice);
    if (!file.is_open()) {
        return;
    }

    std::string line;
    while (std::getline(file, line)) {
        if (line.empty()) {
            continue;
        }
        // split line by ":", get the middle part (/repo_work/decoder/svc/isvcd_api.c:4512), and add to densemap.
        size_t firstColon = line.find(":");
        if (firstColon == std::string::npos) {
            // function name mode
            allowSliceFunctions.push_back(line);
        } else {
            // block mode
            size_t lastColon = line.find_last_of(":");
            if (lastColon == std::string::npos) {
                continue;
            }
            std::string item = line.substr(firstColon + 1, lastColon - firstColon - 1);
            allowSliceBlocks.push_back(item);
        }
    }
}

void BandFuzzSanCov::instrumentFunction(
    Function& F, DomTreeCallback DTCallback, PostDomTreeCallback PDTCallback)
{
    // skip instrumenting functions in the following cases:
    if (F.empty())
        return;
    if (!allowedByLists(&F))
        return; // Should not instrument if blacklisted.
    if (F.getName().find(".module_ctor") != std::string::npos)
        return; // Should not instrument sanitizer init functions.
    if (F.getName().startswith("__sanitizer_"))
        return; // Don't instrument __sanitizer_* callbacks.
    if (F.getLinkage() == GlobalValue::AvailableExternallyLinkage)
        return; // Don't touch available_externally functions, their actual body is elewhere.
    if (F.getName() == "__local_stdio_printf_options" || F.getName() == "__local_stdio_scanf_options")
        return; // Don't instrument MSVC CRT configuration helpers. They may run before normal initialization.
    if (isa<UnreachableInst>(F.getEntryBlock().getTerminator()))
        return; // Don't instrument dead functions.
    if (F.hasPersonalityFn() && isAsynchronousEHPersonality(classifyEHPersonality(F.getPersonalityFn())))
        return; // Don't instrument functions using SEH for now. Splitting basic blocks like we do for coverage breaks WinEHPrepare.
    if (F.hasFnAttribute(Attribute::NoSanitizeCoverage))
        return; // Don't instrument functions with the nosanitize attribute.

    if (slice && early_termination) {
        if (!allowSliceFunctions.empty() && isInList(allowSliceFunctions, F.getName().str())) {
            IRBuilder<> IRB(&*F.getEntryBlock().getFirstInsertionPt());
            IRB.CreateCall(Exit, { ConstantInt::get(Int32Ty, 69) }); // exit(69)
            IRB.CreateUnreachable();
            return;
        }
    }

    if (slice && !early_termination) {
        if (!allowSliceFunctions.empty() && !isInList(allowSliceFunctions, F.getName().str())) {
            return;
        }
    }

    // Start the instrumentation.
    SmallVector<BasicBlock*, 16> BlocksToInstrument;
    SmallVector<Instruction*, 8> CmpTraceTargets;
    SmallVector<Instruction*, 8> SwitchTraceTargets;

    UpdateDummyBlocks(F);
    const DominatorTree* DT = DTCallback(F);
    const PostDominatorTree* PDT = PDTCallback(F);
    bool IsLeafFunc = true;

    // Iterate over all blocks in the function and instrument them.
    for (auto& BB : F) {
        if (slice && !allowSliceBlocks.empty()) {
            bool ignoreBB = false;
            for (auto& Inst : BB) {
                DebugLoc Loc = Inst.getDebugLoc();
                if (Loc) {
                    std::string filename = Loc->getFilename().str();
                    std::string path = Loc->getDirectory().str();
                    auto blockItem = path + '/' + filename + ":" + std::to_string(Loc->getLine());
                    if (isInList(allowSliceBlocks, blockItem) == 0) {
                        ignoreBB = true;
                        break;
                    }
                }
            }

            if (ignoreBB) {
                continue;
            }
        }

        if (shouldInstrumentBlock(F, &BB, DT, PDT, Options))
            BlocksToInstrument.push_back(&BB);
    }

    InjectCoverage(F, BlocksToInstrument, IsLeafFunc);
}

GlobalVariable* BandFuzzSanCov::CreateFunctionLocalArrayInSection(
    size_t NumElements, Function& F, Type* Ty, const char* Section)
{

    ArrayType* ArrayTy = ArrayType::get(Ty, NumElements);
    auto Array = new GlobalVariable(
        *CurModule, ArrayTy, false, GlobalVariable::PrivateLinkage,
        Constant::getNullValue(ArrayTy), "__sancov_gen_");

    if (TargetTriple.supportsCOMDAT() && (TargetTriple.isOSBinFormatELF() || !F.isInterposable()))
        if (auto Comdat = getOrCreateFunctionComdat(F, TargetTriple))
            Array->setComdat(Comdat);
    Array->setSection(getSectionName(Section));
    Array->setAlignment(Align(DL->getTypeStoreSize(Ty).getFixedValue()));

    // sancov_pcs parallels the other metadata section(s). Optimizers (e.g.
    // GlobalOpt/ConstantMerge) may not discard sancov_pcs and the other
    // section(s) as a unit, so we conservatively retain all unconditionally in
    // the compiler.
    //
    // With comdat (COFF/ELF), the linker can guarantee the associated sections
    // will be retained or discarded as a unit, so llvm.compiler.used is
    // sufficient. Otherwise, conservatively make all of them retained by the
    // linker.
    if (Array->hasComdat())
        GlobalsToAppendToCompilerUsed.push_back(Array);
    else
        GlobalsToAppendToUsed.push_back(Array);

    return Array;
}

GlobalVariable* BandFuzzSanCov::CreateGuardLocArray(Function& F,
    ArrayRef<BasicBlock*> AllBlocks)
{
    size_t N = AllBlocks.size();
    assert(N);
    SmallVector<Constant*, 32> GuardLocs;
    IRBuilder<> IRB(&*F.getEntryBlock().getFirstInsertionPt());

    auto* GuardStart = IRB.CreatePointerCast(FunctionGuardArray, Int32PtrTy);
    auto* GuardEnd = IRB.CreateGEP(Int32Ty, GuardStart, ConstantInt::get(Int32Ty, N));

    for (size_t i = 0; i < N; i++) {

        // constract the initializer for GuardLocs {FileName, LineNumber, GuardPtr, GuardOffset}
        const BasicBlock* BB = AllBlocks[i];
        auto FileName = SmallString<32>("<unknown>");
        uint32_t LineNumber = 0;
        for (auto& I : *BB) {
            auto& Loc = I.getDebugLoc();
            if (Loc) {
                LineNumber = Loc->getLine();
                if (LineNumber == 0) {
                    continue;
                }
                auto File = Loc->getFilename();
                auto Dir = Loc->getDirectory();
                // FileName = dir + filename
                FileName = SmallString<32>();
                FileName.append(Dir);
                FileName.append("/");
                FileName.append(File);
                if (DummyBlocks.contains(BB)) {
                    FileName.append(" (dummy)");
                }
                break;
            }
        }

        // Create FileName string constant.
        Constant* FileNameConst = ConstantDataArray::getString(*C, FileName, true);
        GlobalVariable* FileNameGV = new GlobalVariable(
            *CurModule, FileNameConst->getType(), true,
            GlobalValue::PrivateLinkage, FileNameConst, ".str");
        GuardLocs.push_back(FileNameGV);

        // Create LineNumber constant.
        GuardLocs.push_back(ConstantInt::get(Int64Ty, LineNumber));

        // Guard*
        GuardLocs.push_back((Constant*)IRB.CreateGEP(Int32Ty, GuardStart, ConstantInt::get(Int32Ty, i)));

        // GuardEnd
        GuardLocs.push_back((Constant*)GuardEnd);
    }

    auto* GuardLocArray = CreateFunctionLocalArrayInSection(N, F, SanCovGuardsLocStructTy,
        SanCovGuardsLocSectionName);
    GuardLocArray->setInitializer(
        ConstantArray::get(ArrayType::get(SanCovGuardsLocStructTy, N), GuardLocs));
    GuardLocArray->setConstant(true);

    return GuardLocArray;
}

void BandFuzzSanCov::CreateFunctionLocalArrays(
    Function& F, ArrayRef<BasicBlock*> AllBlocks, uint32_t special)
{

    if (Options.TracePCGuard) {
        FunctionGuardArray = CreateFunctionLocalArrayInSection(
            AllBlocks.size() + special, F, Int32Ty, SanCovGuardsSectionName);

        FunctionGuardLocArray = CreateGuardLocArray(F, AllBlocks);
    }
}

bool BandFuzzSanCov::InjectCoverage(
    Function& F, ArrayRef<BasicBlock*> AllBlocks, bool IsLeafFunc)
{
    if (AllBlocks.empty())
        return false;
    uint32_t cnt_sel = 0, cnt_sel_inc = 0;
    static uint32_t first = 1;

    for (auto& BB : F) {
        for (auto& I : BB) {
            SelectInst* selectInst = nullptr;
            if ((selectInst = dyn_cast<SelectInst>(&I))) {
                Value* c = selectInst->getCondition();
                auto t = c->getType();
                if (t->getTypeID() == llvm::Type::IntegerTyID) {
                    cnt_sel++;
                    cnt_sel_inc += 2;
                } else if (t->getTypeID() == llvm::Type::FixedVectorTyID) {
                    FixedVectorType* tt = dyn_cast<FixedVectorType>(t);
                    if (tt) {
                        cnt_sel++;
                        cnt_sel_inc += (tt->getElementCount().getKnownMinValue() * 2);
                    }
                }
            }
        }
    }

    CreateFunctionLocalArrays(F, AllBlocks, first + cnt_sel_inc);
    if (!FunctionGuardArray) {
        fprintf(stderr, "BandFuzz: FunctionGuardArray created failed, failed to emit instrumentation.");
        return false;
    };

    if (first) {
        first = 0;
    }

    // Inject coverage for SelectInst.
    uint32_t local_selects = 0, skip_next_select = 0;
    for (auto& BB : F) {
        for (auto& I : BB) {
            SelectInst* selectInst = nullptr;
            if (!skip_next_select && (selectInst = dyn_cast<SelectInst>(&I))) {
                Value* condition = selectInst->getCondition();
                Value* result;
                auto t = condition->getType();
                IRBuilder<> IRB(selectInst->getNextNode());

                auto createGuardPtr = [&](void) {
                    return IRB.CreateIntToPtr(
                        IRB.CreateAdd(
                            IRB.CreatePointerCast(FunctionGuardArray, IntptrTy),
                            ConstantInt::get(
                                IntptrTy,
                                (local_selects++ + AllBlocks.size()) * 4)),
                        Int32PtrTy);
                };

                if (t->getTypeID() == llvm::Type::IntegerTyID) {
                    auto GuardPtr1 = createGuardPtr();
                    auto GuardPtr2 = createGuardPtr();
                    result = IRB.CreateSelect(condition, GuardPtr1, GuardPtr2);
                    skip_next_select = 1;
                    IRB.CreateCall(SanCovTracePCGuard, result)->setCannotMerge();
                } else if (t->getTypeID() == llvm::Type::FixedVectorTyID) {
                    if (auto* tt = dyn_cast<FixedVectorType>(t)) {
                        uint32_t elements = tt->getElementCount().getFixedValue();
                        if (elements) {
                            FixedVectorType* GuardPtr1 = FixedVectorType::get(Int32PtrTy, elements);
                            FixedVectorType* GuardPtr2 = FixedVectorType::get(Int32PtrTy, elements);
                            Value* val1 = createGuardPtr();
                            Value* val2 = createGuardPtr();
                            Value* x = IRB.CreateInsertElement(GuardPtr1, val1, (uint64_t)0);
                            Value* y = IRB.CreateInsertElement(GuardPtr2, val2, (uint64_t)0);
                            for (uint32_t i = 1; i < elements; i++) {
                                val1 = createGuardPtr();
                                val2 = createGuardPtr();
                                x = IRB.CreateInsertElement(x, val1, (uint64_t)i);
                                y = IRB.CreateInsertElement(y, val2, (uint64_t)i);
                            }
                            result = IRB.CreateSelect(condition, x, y);
                            skip_next_select = 1;
                        }
                        for (uint32_t i = 0; i < elements; i++) {
                            auto element = IRB.CreateExtractElement(result, i);
                            auto elementptr = IRB.CreateIntToPtr(element, Int32PtrTy);
                            auto elementld = IRB.CreateLoad(IRB.getInt32Ty(), elementptr);
                            IRB.CreateCall(SanCovTracePCGuard, elementld)->setCannotMerge();
                        }
                    }
                } else {
                    continue;
                }

            } else {
                skip_next_select = 0;
            }
        }
    }

    if (AllBlocks.empty() && !local_selects)
        return false;

    if (!AllBlocks.empty())
        for (size_t i = 0, N = AllBlocks.size(); i < N; i++)
            InjectCoverageAtBlock(F, *AllBlocks[i], i, IsLeafFunc);

    return true;
}

void BandFuzzSanCov::InjectCoverageAtBlock(Function& F,
    BasicBlock& BB,
    size_t Idx,
    bool IsLeafFunc)
{
    BasicBlock::iterator IP = BB.getFirstInsertionPt();
    bool IsEntryBB = &BB == &F.getEntryBlock();
    DebugLoc EntryLoc;

    if (IsEntryBB) {
        if (auto SP = F.getSubprogram())
            EntryLoc = DILocation::get(SP->getContext(), SP->getScopeLine(), 0, SP);
        // Keep static allocas and llvm.localescape calls in the entry block.  Even
        // if we aren't splitting the block, it's nice for allocas to be before
        // calls.
        IP = PrepareToSplitEntryBlock(BB, IP);
    }

    InstrumentationIRBuilder IRB(&*IP);
    if (EntryLoc)
        IRB.SetCurrentDebugLocation(EntryLoc);

    auto GuardPtr = IRB.CreateIntToPtr(
        IRB.CreateAdd(IRB.CreatePointerCast(FunctionGuardArray, IntptrTy),
            ConstantInt::get(IntptrTy, Idx * 4)),
        Int32PtrTy);
    IRB.CreateCall(SanCovTracePCGuard, GuardPtr)->setCannotMerge();
}

std::string BandFuzzSanCov::getSectionName(
    const std::string& Section) const
{

    if (TargetTriple.isOSBinFormatCOFF()) {
        return ".SCOV$GM"; // For SanCovGuardsSectionName.
    }

    if (TargetTriple.isOSBinFormatMachO())
        return "__DATA,__" + Section;
    return "__" + Section;
}

std::string BandFuzzSanCov::getSectionStart(
    const std::string& Section) const
{

    if (TargetTriple.isOSBinFormatMachO())
        return "\1section$start$__DATA$__" + Section;
    return "__start___" + Section;
}

std::string BandFuzzSanCov::getSectionEnd(
    const std::string& Section) const
{

    if (TargetTriple.isOSBinFormatMachO())
        return "\1section$end$__DATA$__" + Section;
    return "__stop___" + Section;
}