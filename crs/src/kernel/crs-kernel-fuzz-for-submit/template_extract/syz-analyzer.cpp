#include "syz-analyzer.h"

#define DB_PATH "./db"
#define FILTER_PATH "./filter/filtered.txt"
#include <fstream>

/*
    Tools
    - createConstValue : create const type MyValue
    - convertString : convert string
*/
MyValue createConstValue(uint64_t num, uint64_t size) {
    MyValue val;
    val.type = "const";
    val.size = size;
    val.value = num;
    return val;
}

uint64_t toLittle(uint64_t value, int size) {
    uint64_t result = 0;
    for (int i = 0; i < size; ++i) {
        result |= ((value >> (i * 8)) & 0xFF) << ((size - 1 - i) * 8);
    }
    return result;
}

std::string convertString(const std::string& input) {
    std::string output;
    std::string::size_type pos = 0;
    std::string::size_type found;
    while ((found = input.find("\\u0000", pos)) != std::string::npos) {
        output.append(input, pos, found - pos);
        output.append("\x00");                 
        pos = found + 6;                       
    }
    output.append(input, pos, input.size() - pos); 
    return output;
}

std::unordered_map<std::string, bool> readFilter(const std::string& file_path) {
    std::unordered_map<std::string, bool> line_map;
    std::ifstream file(file_path);

    if (file.is_open()) {
        std::string line;
        while (std::getline(file, line)) {
            if (line.find("$") != std::string::npos) {
                std::replace(line.begin(), line.end(), '$', '_');
                line_map[line] = true;
            }
        }
        file.close();
    }

    return line_map;
}

void indent(std::stringstream &out, int depth) {
    for (int i = 0; i < depth; i++) {
        out << "\t";
    }
}

void SyscallMatcher::initMyValue(MyValue &myval, std::string type) {
    myval.type = type;
    myval.value = 0;
    myval.svalue = 0xf1f2f3f4;
    myval.blobOffset = -1;
    myval.size = 0;
    myval.isArray = false;
}

/*
    Logging
*/
void errorExit(std::string str) {
    std::cout << str << std::endl;
    exit(-1);
} 

void SyscallMatcher::log() {
    pid_t pid = getpid();
    std::string fileName = std::string(OUTPUT_DIR)+ "mached_log_" + std::to_string(pid) + ".txt";
    std::cout << fileName << "\n";
    std::error_code EC;
    llvm::raw_fd_ostream file(fileName, EC, llvm::sys::fs::OF_Text);
    file << logs_.str() << "\n";
    file.close();
}

void SyscallMatcher::printValOut(MyValue &v1) {
    std::stringstream ss;
    printVal(ss, v1, 0);
    std::cout << ss.str() << "\n";
}

void SyscallMatcher::printVal(std::stringstream &out, MyValue v1, int depth) {
    if (v1.type == "ptr") {
        out << "--------- " << v1.type << " ------------\n";
        if (v1.valueMap.size()) {
            for (auto pair : v1.valueMap) {
                indent(out, depth);
                out << pair.first << " - \n";
                printVal(out, pair.second, depth+1);
            }
        } else {
            for (auto pair : v1.elem[0].valueMap) {
                indent(out, depth);
                out << pair.first << " - \n";
                printVal(out, pair.second, depth+1);
            }
        }
    } else if (v1.type == "struct") {
        out << "--------- struct ------------\n";
        if (v1.valueMap.size() == 0) {
            if (v1.structName == "") {
                errorExit("error parsing struct (structName)");
            }
            if (valueMap_.count(v1.structName) == 0 ) {
                std::cout << v1.structName << "\n";
                errorExit("error parsing struct (valueMap_)");
            }
            v1 = valueMap_[v1.structName];
            if (v1.valueMap.size() == 0) {
                std::cout << v1.type << "\n";
                std::cout << v1.structName << "\n";
                errorExit("error parsing struct (result of valueMap_)");
            }
        }
        for (auto pair : v1.valueMap) {
            indent(out, depth);
            out << pair.first << " - \n";
            printVal(out, pair.second, depth+1);
        }
    } else if (v1.type == "const") {
        indent(out, depth);
        out << "type : " << v1.type << "\n";
        indent(out, depth);
        out << "value : " << v1.value << "\n";
        indent(out, depth);
        out << "svalue : " << v1.svalue << "\n";
        indent(out, depth);
        out << "size : " << v1.size << "\n";
    } else if (v1.type == "var" || v1.type == "unknown" || v1.type == "sizeof") {
        indent(out, depth);
        out << "type : " << v1.type << "\n";
        indent(out, depth);
        out << "size : " << v1.size << "\n";
    } else if (v1.type == "resource") {
        indent(out, depth);
        out << "type : " << v1.type << "\n";
        indent(out, depth);
        if (v1.fcs.size() > 0) {
            out << "name : " << v1.fcs[0].functionName << "\n";
        }
    } else if (v1.type == "union") {
        indent(out, depth);
        out << "type : " << v1.type << "\n";
        for (MyValue val : v1.valueCandidates) {
            printVal(out, val, depth+1);
        }
    } else {
        indent(out, depth);
        out << "type : " << v1.type << "\n";
    }
    if (v1.blobOffset != -1) {
        indent(out, depth);
        out << "blobOffset : " << v1.blobOffset << "\n";
    }
}

/*
    Parsing Functions
    - handleMyValue : parse MyValue struct from json
    - handleFuncCall : parse MyFunctionCall struct from json
*/
MyValue SyscallMatcher::handleMyValue(json data) {
    MyValue val;
    initMyValue(val, "error");

    std::string type = data["type"];
    if (type == "resource") {
        val.type = "resource";
        val.size = data["size"];
        val.structName = data["resource_type_name"];
        for (int i = 0; i < data["resource_ctors"].size(); i++) {
            val.fcs.push_back(handleFuncCall(data["resource_ctors"][i]));
        }
    } else if (type == "ptr") {
        val.type = "ptr";
        MyValue elem = handleMyValue(data["elem"]);
        if (elem.type == "error") {
            //errorExit("error on handling ptr type in handleMyValue");
            return elem;
        }
        if (elem.type == "struct" || elem.type == "union") {
            val.elem.push_back(std::move(elem));
        } else {
            MyValue newStruct;
            newStruct.type = "struct";
            newStruct.blobOffset = -1;
            newStruct.size = elem.size;
            newStruct.valueMap[0] = elem;
            val.elem.push_back(std::move(newStruct));
        }
        val.size = 8;
    } else if (type == "array") {
        val.type = "struct";
        MyValue elem = handleMyValue(data["elem"]);
        if (elem.type == "error") {
            return elem;
        }
        elem.isArray = true;
        val.valueMap[0] = elem;
    } else if (type == "len") {
        val.type = "sizeof";
        val.size = data["size"];
    } else if (type == "flags") {
        val.type = "var";
        val.size = data["size"];
        /*
        // in syzkaller, we can't know the actual range of the "flags" type. so we just leave it as a "var" type.
        if (!data.contains("values")) {
            val.type = "var";
            val.size = data["size"];
        } else {
            val.type = "const";
            val.size = data["size"];
            for (auto &value: data["values"]) {
                val.valueCandidates.push_back(createConstValue(value, val.size));
            }
        }
        */
    } else if (type == "struct" ) {
        val.type = "struct";
        val.size = 0;
        //int idx = 0;
        for (int i = 0; i < data["fields"].size(); ++i) {
            MyValue parsed = handleMyValue(data["fields"][i]);
            if (parsed.type == "error")
                continue;
            val.valueMap[val.size] = parsed;
            val.size += parsed.size;
            if (parsed.size == -1) {
                if (i+1 != data["fields"].size()) {
                    // A normal structure can't have a field after a field with a size of -1. 
                    // But some "buffer" types can have them. It's a database problem. 
                    // So we'll skip the rest here.
                    // errorExit("Unexpected error in handling 'struct' type");
                    break;
                }
                val.size = -1;
            } 
        }
        if (val.valueMap.size() == 0) {
            std::string t = std::string(data["type_name"]);
            if (!data.contains("type_name")) {
                errorExit("Candidate parsing failed in handleMyValue (type_name)");
            }
            val.structName = t;
        }
    } else if (type == "const") {
        if (data["name"] == "port") {
            val.type = "const";
            val.size = data["size"];
            val.value = toLittle(data["value"],val.size);
            //std::cout << "handling port : " << val.value << "\n";
        } else {
            val.type = "const"; 
            val.value = data["value"];
            val.size = data["size"];
        }
    } else if (type == "buffer") {
        if (data["values"].size() != 0) {
            val.type = "union";
            uint32_t maxSize = 0;

            for (auto &value : data["values"]) {
                MyValue structVal;
                structVal.type = "struct";
                //structVal.size = data["size"];
                std::string valueStr = convertString(value);
                for (int i = 0; i < valueStr.size(); i++) {
                    MyValue newChar;
                    newChar.type = "const";
                    newChar.value = static_cast<int>(valueStr[i]);
                    newChar.size = 1;
                    structVal.valueMap[i] = std::move(newChar);
                }
                structVal.size = valueStr.size();
                if (maxSize < structVal.size) {
                    maxSize = structVal.size;
                }
                if (structVal.valueMap.size() == 0) {
                    // if the value is none("").
                    structVal.type = "var";
                    structVal.size = 0;
                }
                val.valueCandidates.push_back(std::move(structVal));
            }
            val.size = maxSize;
        } else {
            val.type = "var";
            val.size = data["size"];
        }
    } else if (type == "int") {
        val.type = "var";
        val.size = data["size"]; // size should be any value
    } else if (type == "union") {
        val.type = "union";
        int64_t maxSize = 0;
        for (int i = 0; i < data["candidates"].size(); i++) {
            MyValue cand = handleMyValue(data["candidates"][i]);
            if (cand.type == "error")
                continue;
            if (maxSize < cand.size) {
                maxSize = cand.size;
            }
            val.valueCandidates.push_back(cand);
        }
        val.size = maxSize;
        if (val.valueCandidates.size() == 0) {
            std::string t = std::string(data["type_name"]);
            if (!data.contains("type_name")) {
                errorExit("Candidate parsing failed in handleMyValue (type_name)");
            }
            val.structName = t;
        }
    } else if (type == "vma" || type == "proc" || type == "csum") {
        // unhandled type
        val.type = "var";
        val.size = data["size"];
    } else {
        errorExit("unhandled\n");
    }
    if (val.type == "var" || val.type == "const") {
        if (val.size == 0) {
            MyValue errVal;
            errVal.type = "error";
            return errVal;
        }
    }

    if (data.contains("type_name")) {
        val.structName = std::string(data["type_name"]);
        if (val.valueCandidates.size() != 0 || val.valueMap.size() != 0) {
            valueMap_[val.structName] = val;
        }
    }
    return val;
}

MyFunctionCall SyscallMatcher::handleFuncCall(json data) {
    MyFunctionCall mfc;
    mfc.functionName = data["name"];
    if (!data.contains("args") && !data["args"].is_array())
        errorExit("can't find args field");

    for (int i = 0; i < data["args"].size(); ++i ) {
        MyValue value = handleMyValue(data["args"][i]);
        if (value.type == "error")
            errorExit("error parsing function argument in handleFuncCall");
        mfc.arguments.push_back(value);
    }
    return mfc;
}

void SyscallMatcher::load() {
    const std::string directoryPath = DB_PATH;
    DIR* dir = opendir(directoryPath.c_str());
    if (dir == nullptr) {
        errorExit("Directory not found or could not be opened.");
    }

    std::unordered_map<std::string, bool> filterMap = readFilter(FILTER_PATH);
    std::cout << "filter size : " << filterMap.size() << "\n";

    // sendmsg sendto conversion

    struct dirent* entry;
    while ((entry = readdir(dir)) != nullptr) {
        std::string filePath = directoryPath + "/" + entry->d_name;
        // for debug purpose
        //if (filePath.find("sendmsg_nl_netfilter") == std::string::npos )
        //if (filePath.find("NL802154_CMD_SET_SHORT_ADDR") == std::string::npos )
        //    continue;
        if (filterMap.size() != 0 && filterMap.count(entry->d_name) == 0)
            continue;
        struct stat s;
        if (stat(filePath.c_str(), &s) == 0) {
            if (s.st_mode & S_IFREG) { 
                std::ifstream f(filePath);
                //std::cout << "handled " << filePath << "\n";
                json data = json::parse(f);
                funcCalls_.push_back(handleFuncCall(data));
                count_++;
            }
        }
    }

    closedir(dir);
}

/*
    Matching Functions
    - getConstVals : split const value
    - getVariableVals : split dynaminc variable value
    - matchStruct : matching value vs struct or struct vs value or struct vs struct
    - matchMyValue : matching value vs value
    - matchFuncCall: matching function call vs function call
    - matchFuncCallWithDB : matching function call with db
*/
std::vector<MyValue> getConstVals(MyValue &constVal,  std::map<int64_t, MyValue>& k) {
	std::vector<MyValue> res;
	uint64_t val = constVal.value;
    uint64_t blobOffset = constVal.blobOffset;

	if (k.count(0) == 0) {
        errorExit("error in getting const vals");
        return res;
	}

	for (auto it = k.begin(); it != k.end(); ++it) {
        MyValue myval;
        myval.type = "const";
        if (blobOffset != -1)
            myval.blobOffset = blobOffset + (*it).first;
        else
            myval.blobOffset = -1;
        if (std::next(it) == k.end()) {
            myval.size = constVal.size - (*it).first;
        } else {
            auto next = std::next(it);
            myval.size = (*next).first - (*it).first;
        }
        uint64_t part = val & (((1ULL << (8 * myval.size)) - 1));
        val = val >> (8 * myval.size);
        myval.value = toLittle(part, myval.size);
        res.push_back(myval);
    }

	return res;
}

std::vector<MyValue> getVariableVals(MyValue &variableVal,  std::map<int64_t, MyValue>& k) {
	std::vector<MyValue> res;
    uint64_t blobOffset = variableVal.blobOffset;
    
    if (variableVal.size == -1) {
        errorExit("error in getVariableVals");
    }

	if (k.count(0) == 0) {
        errorExit("error in getting const vals");
        return res;
	}

	for (auto it = k.begin(); it != k.end(); ++it) {
        MyValue myval;
        myval.type = "var";
        if (blobOffset != -1)
            myval.blobOffset = blobOffset + (*it).first;
        else
            myval.blobOffset = -1;
        if (std::next(it) == k.end()) {
            myval.size = variableVal.size - (*it).first;
        } else {
            auto next = std::next(it);
            myval.size = (*next).first - (*it).first;
        }
        res.push_back(myval);
    }

	return res;
}

// v1 is harness, v2 from db
bool SyscallMatcher::matchStruct(MyValue v1, MyValue v2, std::map<int64_t, std::vector<MyValue>> &map, bool genFlag) {
#if DEBUG
    logs_ << "MATCH STRUCT ------- v1 match : \n";
    printVal(logs_, v1, 0);
    logs_ << "MATCH STRUCT ------- v2 match : \n";
    printVal(logs_, v2, 0);
#endif
    if (!(v1.type == "struct" && (v2.type == "struct" || v2.type == "union"))) {
        // handling "var" vs "struct"
        if (v1.type != "struct" && (v2.type == "struct" || v2.type == "union")) {
#if DEBUG
            logs_ << "v1.type(" << v1.type << ")" << " vs " << "v2.type(" << v2.type << ") : " << genFlag << " \n";
#endif
            if (v1.type == "const" && v2.type == "struct") {
                std::vector<MyValue> res = getConstVals(v1, v2.valueMap);
                MyValue newStruct;
                initMyValue(newStruct, "struct");
                int idx = 0;
                for (auto val : res) {
                    newStruct.valueMap[idx] = val;
                    idx += val.size;
                }
                return matchStruct(newStruct, v2, map, genFlag);
            } else if (v2.type == "union") {
                bool res = false;
                for (auto &cand : v2.valueCandidates) {
                    if (matchStruct(v1, cand, map, genFlag)) {
                        res = true;
                    }
                }
                return res;
            } else if (v1.type == "var" && v2.type == "struct") {
                if (genFlag == false)
                    return true;
                if (v1.blobOffset != -1) {
                    map[v1.blobOffset].push_back(v2);
                }
                return true;
            } else if (v1.type == "unknown" && v2.type == "struct") {
                return v1.size == v2.size;
            } else if (v1.type == "resource" && v2.type == "struct") {
                if (v2.valueMap.size() != 1) {
                    // resource should include one element
                    return false;
                }
                MyValue newStruct;
                initMyValue(newStruct, "struct");
                newStruct.size = v1.size;
                newStruct.valueMap[0] = v1;
                return matchStruct(newStruct, v2, map, false);
            } else {
                std::cout << v1.type << "(" << v1.size << ")" << " vs " << v2.type << "("<< v2.size << ")"<< "\n";
                errorExit("error\n");
            }
        }
        if (v1.type == "struct" && (v2.type != "struct" && v2.type != "union")) {
            if (v2.type == "const") {
                std::vector<MyValue> res = getConstVals(v2, v1.valueMap);
                MyValue newStruct;
                newStruct.type = "struct";
                int idx = 0;
                for (auto val : res) {
                    newStruct.valueMap[idx] = val;
                    idx += val.size;
                }
                return matchStruct(v1, newStruct, map, genFlag);
            } else {
                std::vector<MyValue> res = getVariableVals(v2, v1.valueMap);
                MyValue newStruct;
                newStruct.type = "struct";
                int idx = 0;
                for (auto val : res) {
                    newStruct.valueMap[idx] = val;
                    idx += val.size;
                }
                return matchStruct(v1, newStruct, map, genFlag);
            }
            // for the other case, we will consider them as a "var"
        }

        return false;
    }

    if (v2.type == "strcut" && v2.valueMap.size() == 0) {
        if (v2.structName != "") {
            v2 = valueMap_[v2.structName];
        } else {
            std::cout << v2.structName << "\n";
            errorExit("can't find prdefined struct in matchStruct");
        }
    }

    auto it1 = v1.valueMap.begin();
    auto it2 = v2.valueMap.begin();

    // handling upper layer
    if ((it1 != v1.valueMap.end())) {
        MyValue val1 = (*it1).second;
        if (val1.type == "var" && val1.size == 1337) { 
            if (genFlag && val1.blobOffset != -1) {
                map[val1.blobOffset].push_back(v2);
            }
            return true;
        }
    }

    // handling struct vs union
    if (v1.type == "struct" && v2.type == "union") {
        bool res = false;
        for (auto &cand : v2.valueCandidates) {
            if (matchStruct(v1, cand, map, genFlag)) {
                res = true;
            }
        }
        return res;
    }

    while (true) {
        // Getting v1 value
        if (it1 == v1.valueMap.end())
            break;
        MyValue val1 = (*it1).second;

        // If val1 is dynamic it returns true.
        if (val1.type == "var" && val1.size == 1337) { 
            // Generation part
            if (genFlag && val1.blobOffset != -1) {
                MyValue varStruct; 
                varStruct.type = "struct";
                if (it2 == v2.valueMap.end()) {
                    MyValue newVar;
                    newVar.type = "var";
                    newVar.size = 1337;
                    newVar.blobOffset = -1;
                    varStruct.valueMap[0] = newVar;
                } else {
                    int total = 0;
                    while (true) {
                        MyValue it2Val = (*it2).second;
                        varStruct.valueMap[total] = it2Val;
                        if (it2Val.size == -1) {
                            // It should be end of fields
                            break;
                        }
                        total += it2Val.size;
                        it2++;
                        if (it2 == v2.valueMap.end()) {
                            break;
                        }
                    }
                }
                map[val1.blobOffset].push_back(varStruct);
            }
            return true;
        }

        // Getting v2 value
        if (it2 == v2.valueMap.end())
            break;
        MyValue val2 = (*it2).second;

        // skip if some offsets in v1 don't appear in v2
        // TODO : maybe need to add handling code for more complex structure?
        if ( (*it1).first >= 0 && (*it2).first >= 0 && (*it1).first > (*it2).first ) {
            auto nextIt2 = it2;
            nextIt2++;
            if (nextIt2 != v2.valueMap.end()) {
                auto nextVal2 = *(nextIt2);
               if ((*it1).first == nextVal2.first) {
                    it2++;
                    val2 = (*it2).second;
               }
            }
        }

        // If val2 is dynamic, it also returns true
        if (val2.type == "var" && val2.size == -1) {
            return true;
        }

        bool res = false;
        // Val1.type can't be "union" or "struct" here
        // We assume generally "struct" size should be -1 if it has one more dynamic field.
        if (val1.size == val2.size) {
            if (val2.type == "struct") {
                res = matchStruct(val1, val2, map, genFlag);
            } else if (val2.type == "union") {
                for (auto cand : val2.valueCandidates) {
                    if (matchStruct(val1, cand, map, false)) {
                        if (genFlag) {
                            // We matches struct again because this work should be done for "true" case
                            matchStruct(val1, cand, map, true);
                        }
                        res = true;
                    }
                }
            } else { 
                if (matchMyValue(val1, val2, false, map, genFlag)) {
                    res = true;
                } else {
#if DEBUG
                    if (val1.type == "const" && val2.type == "const") {
                        logs_ << "CONST MATCHING FAILED -------\n";
                        logs_ << val1.value << " vs " << val2.value << "\n";
                    }
#endif
                }
            }
            if (res == false)
                return false;
        } else if (val1.size < val2.size) { 
#if DEBUG
            logs_ << "v1.size(" << val1.size  << ") < v2.size(" << val2.size << ")\n";
#endif
            MyValue newStruct;
            newStruct.type = "struct";
            int total = 0;
            while (true) {
                MyValue it1Val = (*it1).second;
                newStruct.valueMap[total] = it1Val;
                if (it1Val.size == 1337) {
                    // If the value is a dynamic, this value sholud be end of the struct.
                    break;
                }
                total += it1Val.size;
                if (total == val2.size) {
                    // If val2.size and total are the same, we don't need to merge any more.
                    break;
                } else if (total > val2.size) {
                    // If the total is greater than val2.size, they have a different structure. We will skip this. 
                    return false;
                }
                it1++;
                if (it1 == v1.valueMap.end()) {
                    // It handles the case where there are no more elements until the total size matches val2.size. 
                    // We should handle this case too.
                    if (val2.type != "struct" && val2.type != "union") {
                        // TODO: should we handle this case? 
                        return false;
                    }
                    // example : var(16) vs struct(20) 
                    break;
                }
            }
            if (matchStruct(newStruct, val2, map, genFlag) == false) {
                return false;
            }
        } else if (val2.size < val1.size) { 
#if DEBUG
            logs_ << "v2.size(" << val1.size  << ") < v1.size(" << val2.size << ")\n";
#endif
            MyValue newStruct;
            newStruct.type = "struct";
            int total = 0;
            while (true) {
                MyValue it2Val = (*it2).second;
                newStruct.valueMap[total] = it2Val;
                if (it2Val.size == -1) {
                    newStruct.size = -1; // size update
                    break;
                }
                total += it2Val.size;
                if (total == val1.size) {
                    newStruct.size = total; // size update
                    break;
                } else if (total > val1.size) {
                    // assume there are no case that the offset is totally mimatched
                    // example : (1,3,1) vs (2,2)
                    return false;
                }
                it2++;
                if (it2 == v2.valueMap.end()) {
                    // example : (8) vs (4)
                    // If the value is only in the user harness, it's fine. We're going to match regardless of remaining part. 
                    MyValue newVar;
                    newVar.type = "var";
                    newVar.size = val1.size - total;
                    newVar.blobOffset = -1;
                    newStruct.valueMap[total] = newVar;
                    newStruct.size = total; // size update
                    break;
                }
            }
            if (matchStruct(val1, newStruct, map, genFlag) == false) {
                return false;
            }
        } else {
            return false;
        }

        if (it1 == v1.valueMap.end() || it2 == v2.valueMap.end())
            break;
        it1++;
        it2++;
    }
    return true;
}

// v1 -> from harness, v2 -> from database
// If MyValue is from the argument, we don't check the size.
bool SyscallMatcher::matchMyValue(MyValue v1, MyValue v2, bool isArgument, std::map<int64_t, std::vector<MyValue>> &map, bool genFlag) { 
    bool res = false;
    depth_ += 1;

    // pointer field can be null
    if (v1.type == "const" && v2.type == "ptr") {
        if (v1.value == 0) {
            return true;
        }
    }
    // pointer
    if (v1.type == "ptr" && v2.type != "ptr") {
        res = false;
    } else if (v1.type != "ptr" && v2.type == "ptr") {
        res = false;
    } else if (v1.type == "ptr" && v2.type == "ptr") {
        v1.type = "struct";
        res = matchStruct(v1, v2.elem[0], map, genFlag);
    // variable length
    } else if (v2.type == "var" && v2.size == -1) {
        res = true;
    } else if (v1.type == "var" && v1.size == 1337) {
        res = true;
    // const
    } else if (v1.type == "const" && v2.type == "const") {
        if (v2.valueCandidates.size() == 0) {
            if (isArgument)
                res = (v1.value == v2.value) || (v1.svalue == v2.value);
            else
                res = v1.size == v2.size && ((v1.svalue == v2.value) || (v1.value == v2.value));
        } else {
            res = false;
            for (auto &val : v2.valueCandidates) {
                if (isArgument) {
                    if ((v1.value == val.value) || (v1.svalue == val.value))
                        res = true;
                } else {
                    if (v1.size == val.size && ((v1.value == val.value) || (v1.svalue == val.value)))
                        res = true;
                }
            }
        }
    // resource
    } else if (v1.type == "resource" && v2.type == "resource") {
        if (v2.fcs.size() == 0) {
            if (v2.structName == "sock") {
                if (v1.fcs[0].functionName == "socket") {
                    res = true;
                } else {
                    res = false;
                }
            } else {
                // skip other case
                res = true;
            }
        } else {
            for (int i = 0; i < v2.fcs.size(); i++) {
                if (matchFuncCall(v1.fcs[0], v2.fcs[i], map, genFlag)) {
                    res = true;
                } else {
#if DEBUG
                    logs_ << "resource matched failed " << v1.fcs[0].functionName << "("<< v1.fcs[0].arguments.size() << ")"<< " vs " << v2.fcs[i].functionName << "\n";
#endif
                }
            }
        }
    // unknown
    } else if (v1.type == "unknown") {
        if (isArgument)
            res = true; 
        else
            res = v1.size == v2.size;
    // all other types
    } else if ((v1.type == "const" || v1.type == "var" || v1.type == "resource" || v1.type == "sizeof") && \
                (v1.type == "const" || v1.type == "var" || v1.type == "resource" || v1.type == "sizeof")) {
        if (isArgument)
            res = true; 
        else
            res = v1.size == v2.size;
    } else {
        std::cout << v1.type << " vs " << v2.type << "\n";
        errorExit("unhandled type matching\n");
        res = false;
    }
    if (res == true && genFlag == true && v1.blobOffset != -1) {
        if (v1.type == "var" && v2.type == "const") {
            v2.size = v1.size;
            if (v2.valueCandidates.size() != 0) {
                for (auto cand : v2.valueCandidates) {
                    map[v1.blobOffset].push_back(cand);
                }
            }
            map[v1.blobOffset].push_back(v2);
        } else if (v1.type == "var" && v2.type == "var") {
            v2.size = v1.size;
            map[v1.blobOffset].push_back(v2);
        }
    }

    return res;
}

bool SyscallMatcher::matchFuncCall(MyFunctionCall fc1, MyFunctionCall fc2, std::map<int64_t, std::vector<MyValue>> &map, bool genFlag) {
    bool res = true;
    if (fc1.arguments.size() != fc2.arguments.size()) {
        // ignore function call doesn't have a arguments
        // TODO : shuold add name based matching 
        if (fc1.arguments.size() == 0 || fc2.arguments.size() == 0)
            return true;
        res = false;
#if DEBUG
        logs_ << fc1.functionName << " vs " << fc2.functionName << ": arg size mismatched " << "\n";
#endif
    } else {
        for (int i = 0; i < fc1.arguments.size(); i++) {
            if (matchMyValue(fc1.arguments[i], fc2.arguments[i], true, map, genFlag) == false) {
                res = false;
#if DEBUG
                logs_ << fc1.functionName << " arg " << i << " vs " << fc2.functionName << " arg " << i << ": mismatched " << "\n";
                logs_ << fc1.arguments[i].type << " " << "v1 ---------------------------------------------\n";
                printVal(logs_, fc1.arguments[i], 0);
                logs_ << fc2.arguments[i].type << " " << "v2 ---------------------------------------------\n";
                printVal(logs_, fc2.arguments[i], 0);
#endif
                break;
            }
#if DEBUG
            logs_ << fc1.functionName << " arg " << i << " vs " << fc2.functionName << " arg " << i << ": matched " << "\n";
#endif
        }
    }
    return res;
}

std::vector<MyFunctionCall> SyscallMatcher::matchFuncCallWithDB(MyFunctionCall fc) {
    std::vector<MyFunctionCall> res;

    for (MyFunctionCall &funcCall : funcCalls_) {
        if (funcCall.functionName.find(fc.functionName+"$") == std::string::npos)
            continue;
        std::map<int64_t, std::vector<MyValue>> map;
        if (matchFuncCall(fc, funcCall, map, false)) {
            res.push_back(funcCall);
        }
    }
    return res;
}