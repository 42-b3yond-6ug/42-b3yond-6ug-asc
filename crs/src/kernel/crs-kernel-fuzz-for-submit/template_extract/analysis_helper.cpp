#include "analysis_helper.h"

std::map<std::string, std::string> AnalysisHelper::g_defined_;

std::string AnalysisHelper::getCalledRefs(llvm::Value *value)
{
    if (!value)
    {
        return "-";
    }
    std::string name;
    if (ConstantInt *ci = dyn_cast<ConstantInt>(value)) // if is ConstantInt
    {
        name = "\\[" + std::to_string(ci->getZExtValue()) + "\\]-";
        return name;
    }
    else
    {
        auto ins = dyn_cast<Instruction>(value);
        // todo: Query static values recursively.
        return "[^-\\]\\|]*-";
    }
}

std::string AnalysisHelper::getArgRefs(llvm::Value *value) // Check the parameter cross-reference to see if it is the return value of a function
{
    if (!value)
    {
        return "";
    }
    auto user = value->users();
    for (auto u : user)
    {
        StoreInst *iu = dyn_cast<StoreInst>(u);
        if (iu)
        {
            CallInst *CalledFunction = dyn_cast<CallInst>(iu->getValueOperand());
            if (CalledFunction) // If it is the return value of a function
            {
                std::string funcName = CalledFunction->getCalledFunction()->getName().str();
                std::string parameters;
                // TODO: Add more white lists based on strcut.txt
                if (funcName != "socket")
                    continue;

                for (int i = 0; i < CalledFunction->getNumOperands() - 1; i++) // Traverse all parameters to recursively query static values
                {
                    parameters += getCalledRefs(CalledFunction->getArgOperand(i));
                }
                size_t lastCommaPos = parameters.find_last_of('-');
                if (lastCommaPos != std::string::npos)
                {
                    parameters.erase(lastCommaPos, 1);
                }
                return funcName + "-" + parameters;
            }
        }
    }
    return "";
}

std::string getTypeString(llvm::Value *value) 
{
    std::string typeName;
    llvm::raw_string_ostream rso(typeName);
    value->getType()->print(rso);
    rso.flush();
    return typeName;
}

std::string AnalysisHelper::getValueRepresentation(llvm::Value *value) // get arg content
{
    std::string valueRep;
    llvm::raw_string_ostream rso(valueRep);
    value->print(rso);
    rso.flush();
    if (isa<ConstantExpr>(value))
    {
        auto constExpr = dyn_cast<ConstantExpr>(value);
        if (constExpr->getOpcode() == Instruction::GetElementPtr)
        {
            if (isa<GlobalVariable>(constExpr->getOperand(0)))
            {
                auto var = dyn_cast<GlobalVariable>(constExpr->getOperand(0));
                auto a5 = dyn_cast<ConstantDataArray>(var->getInitializer());
                if (a5)
                {
                    std::string testString;
                    testString = a5->getAsString().str();
                    return testString;
                }
            }
        }
    }
    if (isa<ConstantInt>(value))
    {
        auto constExpr = dyn_cast<ConstantInt>(value);
        return std::to_string(constExpr->getZExtValue());
    }
    else if (isa<ConstantPointerNull>(value))
    {
        return "[^\\]]+";
    }
    else
    {
        auto ins = dyn_cast<Instruction>(value);
        if (ins)
        {
            if (ins->getOpcode() == Instruction::Load) // load instruction
            {
                auto value = (ins->getOperand(0))->getName().str();
                value = getArgRefs(ins->getOperand(0)).length() > 0 ? getArgRefs((ins->getOperand(0))) : "[^\\]]+"; 
                return value;
            }
            else if (ins->getOpcode() == Instruction::ZExt) // ZExt instruction
            {
                auto i0 = ins->getOperand(0);
                if (isa<Instruction>(i0))
                {
                    auto i1 = dyn_cast<Instruction>(i0);
                    if (i1->getOpcode() == Instruction::Load)
                    {
                        auto value = i1->getOperand(0)->getName().str();
                        value = getArgRefs(i1->getOperand(0)).length() > 0 ? getArgRefs(ins) : "[^\\]]+";
                        return value;
                    }
                }
            }
            else if (ins->getOpcode() == Instruction::BitCast) // BitCast instruction
            {
                auto value = (ins->getOperand(0))->getName().str();
                value = getArgRefs(ins->getOperand(0)).length() > 0 ? getArgRefs(ins) : "[^\\]]+";
                return value;
            }
            else if (ins->getOpcode() == Instruction::Alloca) // Alloca Instruction
            {
                auto value = ins->getName().str();
                value = getArgRefs(ins).length() > 0 ? getArgRefs(ins) : "[^\\]]+";
                return value;
            }
        }
        return "[^\\]]+";
    }
}


std::string AnalysisHelper::getArgTypes(std::string line, int idx) {
    std::regex pattern2("\\$([^\\|]+)\\|");
    std::smatch match2;
    std::string funcName;
    if (std::regex_search(line, match2, pattern2)) {
        funcName = match2[1].str();
    }

    std::regex pattern("[CD]+\\[([^\\|]*)\\]+");
    std::smatch match;
    std::sregex_iterator iter(line.begin(), line.end(), pattern);
    std::sregex_iterator end;
    int curidx = 0;
    int cnt = 0;

    while (iter != end) {
        std::smatch match = *iter;
        if (curidx == idx) {
            std::stringstream out;

            std::vector<std::string> candidates;
            std::istringstream iss(match[1].str());
            std::string token;
            while (std::getline(iss, token, ' ')) {
                candidates.push_back(token);
            }
            // You can add branch to make an enum type
            if (candidates.size() > 1)  {
                out << "required " << funcName << "_Argument_" << idx << "_ENUM" << " = " << ++cnt << ";\n";
            } else { 
                out << "required " << funcName << "_Argument_" << idx << candidates[0] << " = " << ++cnt << ";\n";
            }
            return out.str();
        }
        ++iter;
        curidx++;
    }

    return "";
}

void AnalysisHelper::addArgRegex(std::stringstream &ss, CallInst *callInst, int idx) {
    auto *arg = callInst->getArgOperand(idx);
    ss << "\\|[DC]\\[";
    ss << "[^\\|\\]]*";
    ss << getValueRepresentation(arg);
    ss << "[^\\|]*";
    ss << "\\]";
}

std::string AnalysisHelper::callAnalysis(CallInst* callInst, int idx) {
    std::stringstream patternss;
    Function *callee = callInst->getCalledFunction();
    if (!callee || callee->isIntrinsic()) 
        return "";

    std::string calleeName = callee->getName().str();

    if (calleeName == "sendto") {
        calleeName = "sendmsg";
        patternss << "sendmsg" << "\\$[^\\|]+";
        addArgRegex(patternss, callInst, 0);
        addArgRegex(patternss, callInst, 1);
        addArgRegex(patternss, callInst, 3);
    } else {
        patternss << calleeName << "\\$[^\\|]+";
        for (unsigned argIdx = 0; argIdx < callInst->getNumOperands() - 1; ++argIdx) {
            addArgRegex(patternss, callInst, argIdx);
        }
    }

    std::string fileName = "./syz-features/struct.txt";
    std::ifstream inFile(fileName);
    if (!inFile.is_open()) {
        errs() << "Unable to open file: " << fileName  << "\n";
        return "";
    }

    std::regex pattern(patternss.str());
    std::vector<std::string> matched;
    std::string line;
    while (std::getline(inFile, line))
    {
        std::smatch match;
        if (std::regex_search(line, match, pattern))
        {
            std::string m = match[0].str();
            matched.push_back(m);
        }
    }
    std::stringstream defined;
    if (matched.size() > 0) {
        defined << "message " << calleeName << "_" << idx << "_data {";
        std::string definedName = std::string(defined.str());
        if (g_defined_.count(definedName)) {
            return definedName;
        }
        defined << "\n";
        defined << "\toneof data {\n";
        for (auto s: matched) {
            defined << "\t" << getArgTypes(s, idx);
        }
        defined << "\t}\n";
        defined << "}\n";
        g_defined_[definedName] = defined.str();
        return definedName;
    }
    return "";
}