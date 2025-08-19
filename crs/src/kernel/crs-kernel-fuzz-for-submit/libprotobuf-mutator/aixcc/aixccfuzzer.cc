#include "aixcc/fuzzinput.pb.h"

#include "port/protobuf.h"

#include <nlohmann/json.hpp>

#include "base64.hpp"

#include <fstream>

#include "src/libfuzzer/libfuzzer_macro.h"

// #define DEBUG

std::vector<uint8_t> bitfield_cache;
int pending_bits = 0;
struct FieldInfo {
    google::protobuf::FieldDescriptor* field;
    int repeated_index;
    size_t offset;
    int depth;
};

struct SizeField {
    google::protobuf::FieldDescriptor* field;
    std::string target_type;
    size_t offset;
    size_t size;
    bool is_big_endian;
    bool is_offset;
    size_t field_idx;
};
// std::map<google::protobuf::FieldDescriptor*, uint64_t> offset_cache;
// std::vector<google::protobuf::FieldDescriptor*> field_cache;
// std::map<google::protobuf::FieldDescriptor*, uint64_t> depth_cache;
// std::map<google::protobuf::FieldDescriptor*, FieldInfo> field_info_cache;
std::vector<FieldInfo> field_info_cache;
std::vector<SizeField> size_field_cache;

void PrepareGlobalState() {
    bitfield_cache.clear();
    pending_bits = 0;
    field_info_cache.clear();
    size_field_cache.clear();
}

void ConvertIntFieldToBytes(uint64_t value, size_t size, bool is_big_endian, std::vector<uint8_t>& bytes, int offset) {
    if (is_big_endian) {
        for (size_t i = 0; i < size; i++) {
            bytes[offset + i] = (value >> ((size - i - 1) * 8)) & 0xFF;
        }
    } else {
        for (size_t i = 0; i < size; i++) {
            bytes[offset + i] = (value >> (i * 8)) & 0xFF;
        }
    }
}

void ConvertIntFieldToBytes(uint64_t value, size_t size, bool is_big_endian, std::vector<uint8_t>& bytes) {
    // if (field->)
    if (size & 0x8000) { // bitfield
        size_t group_size = (size >> 16) * 8;
        size_t bit_size = size & 0x7FFF;
        /* bitfield grouping rule:
        assuming struct {
            int16:14 a = 1;
            int16:1  b = 0;
            int16:1  c = 1;
        }
        the bits arrangement for the value is :
        1 0 00000000000001 
        c b a 
        the int16 value should be 0x8001
        in small endian format, the bytes should be 0x01 0x80
        */
        for (int i = 0; i < bit_size; i++) {
            uint8_t bit = (value >> i) & 0x1;
            bitfield_cache.push_back(bit);
            pending_bits++;
        }
        if (pending_bits == group_size) { // commit bytes
            uint64_t group_value = 0;
            for (int i = 0; i < group_size; i++) {
                group_value |= (bitfield_cache[i] << i);
            }
            bitfield_cache.clear();
            pending_bits = 0;
            ConvertIntFieldToBytes(group_value, group_size / 8, is_big_endian, bytes);
        }
    } else {
        if (is_big_endian) {
            for (size_t i = 0; i < size; i++) {
                bytes.push_back((value >> ((size - i - 1) * 8)) & 0xFF);
            }
        } else {
            for (size_t i = 0; i < size; i++) {
                bytes.push_back((value >> (i * 8)) & 0xFF);
            }
        }
    }
}



template <typename T>
size_t GetMessageSize(T& proto_input);

template <typename T>
size_t GetFieldSize(const google::protobuf::FieldDescriptor* field, const T& proto_input, const google::protobuf::Reflection* reflection, int repeated_index = -1) {
    size_t result = 0;
    // if (field->is_repeated()) {
    //     for (int i = 0; i < reflection->FieldSize(proto_input, field); i++) {
    //         auto curr = GetFieldSize(field, proto_input, reflection, i);
    //         result += curr;
    //     }
    //     return result;
    // }
    switch (field->type()) {
        case google::protobuf::FieldDescriptor::TYPE_INT32:
        case google::protobuf::FieldDescriptor::TYPE_UINT32:
        case google::protobuf::FieldDescriptor::TYPE_ENUM:
            result = 4;
            break;
        case google::protobuf::FieldDescriptor::TYPE_INT64:
        case google::protobuf::FieldDescriptor::TYPE_UINT64:
            result = 8;
            break;
        case google::protobuf::FieldDescriptor::TYPE_STRING:
        case google::protobuf::FieldDescriptor::TYPE_BYTES: {
            if (repeated_index != -1) {
                auto value = reflection->GetRepeatedString(proto_input, field, repeated_index);
                result = value.size();
                if (field->options().HasExtension(const_bytes)) {
                    result = field->options().GetExtension(const_bytes).size();
                }
            } else {
                auto value = reflection->GetString(proto_input, field);
                result = value.size();
                if (field->options().HasExtension(const_bytes)) {
                    result = field->options().GetExtension(const_bytes).size();
                }
            }
            // result = s.size();
        }
            break;
        case google::protobuf::FieldDescriptor::TYPE_MESSAGE: {
            result = 0;
            if (repeated_index != -1) {
                const google::protobuf::Message& sub_message = reflection->GetRepeatedMessage(proto_input, field, repeated_index);
                result = GetMessageSize(sub_message);
            } else {
                const google::protobuf::Message& sub_message = reflection->GetMessage(proto_input, field);
                result = GetMessageSize(sub_message);
            }
            // auto& sub_message = reflection->GetMessage(proto_input, field);
            // auto sub_descriptor = sub_message.GetDescriptor();
            // auto sub_reflection = sub_message.GetReflection();
            // for (int i = 0; i < sub_descriptor->field_count(); i++) {
            //     if (sub_descriptor->field(i)->is_repeated()) {
            //         for (int j = 0; j < sub_reflection->FieldSize(sub_message, sub_descriptor->field(i)); j++) {
            //             auto curr = GetFieldSize(sub_descriptor->field(i), sub_message, sub_reflection, j);
            //             result += curr;
            //         }
            //     } else {
            //         if (!sub_reflection->HasField(sub_message, sub_descriptor->field(i))){
            //             continue;
            //         }
            //         auto curr = GetFieldSize(sub_descriptor->field(i), sub_message, sub_reflection);
            //         result += curr;
            //     }
            //     // std::cout << "Sub field name: " << sub_descriptor->field(i)->name() << "\n";
            //     // std::cout << "Sub field size: " << curr << "\n";
            // }
        }
            break;
        default:
        #ifdef DEBUG
            std::cout << "Unknown field type\n";
        #endif
            result = 0;
            break;
    }
    const google::protobuf::FieldOptions& field_options = field->options();
    if (field_options.HasExtension(data_size)) {
        result = field_options.GetExtension(data_size);
        // if (result & 0x8000) {
        //     result = (result & 0x7fff) >> 16;
        // }
    }
    size_t size_min = 0, size_max = 1048576;
    if (field_options.HasExtension(min_size)) {
        size_min = field_options.GetExtension(min_size);
    }
    if (field_options.HasExtension(max_size)) {
        size_max = field_options.GetExtension(max_size);
    }
    if (result < size_min) {
        result = size_min;
    } else if (result > size_max) {
        result = size_max;
    }
    return result;
}

template <typename T>
size_t GetMessageSize(T& proto_input) {
    size_t result = 0;
    const google::protobuf::Descriptor* descriptor = proto_input.GetDescriptor();
    const google::protobuf::Reflection* reflection = proto_input.GetReflection();
    for (int i = 0; i < descriptor->field_count(); i++) {
        if (descriptor->field(i)->containing_oneof()) {
            if (!reflection->HasOneof(proto_input, descriptor->field(i)->containing_oneof())) {
                continue;
            }
        }
        if (descriptor->field(i)->is_repeated()) {
            for (int j = 0; j < reflection->FieldSize(proto_input, descriptor->field(i)); j++) {
                auto curr = GetFieldSize(descriptor->field(i), proto_input, reflection, j);
                result += curr;
            }
            continue;
        } 
        if (!reflection->HasField(proto_input, descriptor->field(i))) {
            continue;
        }
        auto field = descriptor->field(i);
        result += GetFieldSize(field, proto_input, reflection);
    }
    return result;
}

uint64_t GetFieldIntValue(const google::protobuf::FieldDescriptor* field, const google::protobuf::Message& proto_input, const google::protobuf::Reflection* reflection, int repeated_index = -1) {
    uint64_t result = 0;
    if (repeated_index != -1) {
        switch (field->type()) {
            case google::protobuf::FieldDescriptor::TYPE_INT32:
                result = reflection->GetRepeatedInt32(proto_input, field, repeated_index);
                break;
            case google::protobuf::FieldDescriptor::TYPE_INT64:
                result = reflection->GetRepeatedInt64(proto_input, field, repeated_index);
                break;
            case google::protobuf::FieldDescriptor::TYPE_UINT32:
                result = reflection->GetRepeatedUInt32(proto_input, field, repeated_index);
                break;
            case google::protobuf::FieldDescriptor::TYPE_UINT64:
                result = reflection->GetRepeatedUInt64(proto_input, field, repeated_index);
                break;
            case google::protobuf::FieldDescriptor::TYPE_ENUM:
                result = reflection->GetRepeatedEnumValue(proto_input, field, repeated_index);
                break;
            default:
            #ifdef DEBUG
                std::cout << "Unknown field type\n";
            #endif
                result = -1;
                break;
        }
        return result;
    }
    switch (field->type()) {
        case google::protobuf::FieldDescriptor::TYPE_INT32:
            result = reflection->GetInt32(proto_input, field);
            break;
        case google::protobuf::FieldDescriptor::TYPE_INT64:
            result = reflection->GetInt64(proto_input, field);
            break;
        case google::protobuf::FieldDescriptor::TYPE_UINT32:
            result = reflection->GetUInt32(proto_input, field);
            break;
        case google::protobuf::FieldDescriptor::TYPE_UINT64:
            result = reflection->GetUInt64(proto_input, field);
            break;
        case google::protobuf::FieldDescriptor::TYPE_ENUM:
            result = reflection->GetEnumValue(proto_input, field);
            break;
        default:
            std::cout << "Unknown field type\n";
            result = -1;
            break;
    }
    if (field->type() == google::protobuf::FieldDescriptor::TYPE_ENUM) {
        // get enum options
        const google::protobuf::EnumValueDescriptor* enum_value = field->enum_type()->FindValueByNumber(result);
        if (enum_value->options().HasExtension(const_int)) {
            result = enum_value->options().GetExtension(const_int);
        }
    }
    return result;
}

std::string GetFieldStringValue(const google::protobuf::FieldDescriptor* field, const google::protobuf::Message& proto_input, const google::protobuf::Reflection* reflection, int repeated_index = -1) {
    std::string result = "";
    if (repeated_index != -1) {
        result = reflection->GetRepeatedString(proto_input, field, repeated_index);
        if (field->options().HasExtension(const_bytes)) {
            result = field->options().GetExtension(const_bytes);
        }
        return result;
    }
    result = reflection->GetString(proto_input, field);
    if (field->options().HasExtension(const_bytes)) {
        result = field->options().GetExtension(const_bytes);
    }
    return result;
}

size_t GetSingleFieldSize(int field_idx) {
    if (field_idx < 0 || field_idx >= field_info_cache.size()) {
        return -1;
    }
    // auto field = field_info_cache[field_idx].field;
    // auto repeated_index = field_info_cache[field_idx].repeated_index;
    auto depth = field_info_cache[field_idx].depth;
    for (size_t i = field_idx + 1; i < field_info_cache.size(); i++) {
        if (field_info_cache[i].depth <= depth) {
            return field_info_cache[i].offset - field_info_cache[field_idx].offset;
        }
    }
    return -1;
}

void FillInSizeFields(std::vector<uint8_t>& fuzz_input) {
    for (size_t i = 0; i < size_field_cache.size(); i++) {
        size_t offset = size_field_cache[i].offset;
        size_t size = size_field_cache[i].size;
        bool is_big_endian = size_field_cache[i].is_big_endian;
        bool is_offset = size_field_cache[i].is_offset;
        auto field = size_field_cache[i].field;
        auto field_idx = size_field_cache[i].field_idx;
        int target_field_idx = -1;
        // firstly, forward
        for (size_t j = field_idx; j < field_info_cache.size(); j++) {
            if (field_info_cache[j].field == field) {
                target_field_idx = j;
                break;
            }
        }
        if (target_field_idx == -1) {
            // secondly, backward
            for (int j = field_idx - 1; j >= 0; j--) {
                if (field_info_cache[j].field == field) {
                    target_field_idx = j;
                    break;
                }
            }
        }
        if (target_field_idx == -1) {
        #ifdef DEBUG
            std::cout << "Cannot find target field\n";
        #endif
            continue;
        }
        if (is_offset) {
            // same layer 
            bool found = false;
            int j = target_field_idx;
            while (j < field_info_cache.size() && field_info_cache[j].depth >= field_info_cache[field_idx].depth) {
                if (field_info_cache[j].depth == field_info_cache[field_idx].depth
                    && field_info_cache[j].field && field_info_cache[j].field->name() == size_field_cache[i].target_type) {
                #ifdef DEBUG
                    printf("Found target field: %s\n", field_info_cache[j].field->name().c_str());
                #endif
                    // get parent field & calculate size
                    for (int k = j - 1; k >= 0; k--) {
                        if (field_info_cache[k].depth == field_info_cache[field_idx].depth - 1) {
                            auto parent_offset = field_info_cache[k].offset;
                            auto target_offset = field_info_cache[j].offset;
                            auto result = target_offset - parent_offset;
                        #ifdef DEBUG
                            printf("Parent offset: %lu, Target offset: %lu, Result: %lu\n", parent_offset, target_offset, result);
                        #endif
                            ConvertIntFieldToBytes(result, size, is_big_endian, fuzz_input, offset);
                            found = true;
                            break;
                        }
                    }
                    found = true;
                    break;
                }
                j++;
            }
            if (!found) {
                // find in previous fields
            }
        } else { // not offset, just size
            if (size_field_cache[i].target_type == "parent") {
                // parent layer
                auto parent_offset = 0;
                for (int j = 0; j < field_info_cache.size(); j++) {
                    if (field_info_cache[j].depth <= field_info_cache[field_idx].depth - 1) {
                        parent_offset = field_info_cache[j].offset;
                        break;
                    }
                }
                auto next_offset = 0;
                for (int j = target_field_idx + 1; j < field_info_cache.size(); j++) {
                    if (field_info_cache[j].depth <= parent_offset) {
                        next_offset = field_info_cache[j].offset;
                        break;
                    }
                }
                auto result = next_offset - parent_offset;
            #ifdef DEBUG
                printf("Parent offset: %d, Target offset: %d, Result: %d\n", parent_offset, next_offset, result);
            #endif
                ConvertIntFieldToBytes(result, size, is_big_endian, fuzz_input, offset);
            } else {
                // same layer 
                bool found = false;
                int j = target_field_idx;
                while (j < field_info_cache.size() && field_info_cache[j].depth >= field_info_cache[field_idx].depth) {
                    if (field_info_cache[j].depth == field_info_cache[field_idx].depth
                        && field_info_cache[j].field && field_info_cache[j].field->name() == size_field_cache[i].target_type) {
                    #ifdef DEBUG
                        printf("Found target field: %s\n", field_info_cache[j].field->name().c_str());
                    #endif
                        auto result = GetSingleFieldSize(j);
                        if (result != -1) {
                            ConvertIntFieldToBytes(result, size, is_big_endian, fuzz_input, offset);
                        } else {
                        #ifdef DEBUG
                            std::cout << "Failed to get size for target field\n";
                        #endif
                        }
                        found = true;
                        break;
                    }
                    j++;
                }
                if (!found) {
                    // upper layer 
                    for (int j = target_field_idx - 1; j >= 0; j--) {
                        if (field_info_cache[j].field && field_info_cache[j].field->name() == size_field_cache[i].target_type) {
                            #ifdef DEBUG
                            printf("Found target field: %s\n", field_info_cache[j].field->name().c_str());
                            #endif
                            auto result = GetSingleFieldSize(j);
                            if (result != -1) {
                                ConvertIntFieldToBytes(result, size, is_big_endian, fuzz_input, offset);
                            } else {
                            #ifdef DEBUG
                                std::cout << "Failed to get size for target field\n";
                            #endif
                            }
                            found = true;
                            break;
                        }
                    }
                }
                if (!found) {
                    // upper layer, type
                    for (int j = target_field_idx - 1; j >= 0; j--) {
                        // std::cout << "Field type name: " << field_info_cache[j].field->type_name() << std::endl;
                        if (field_info_cache[j].field->type() == google::protobuf::FieldDescriptor::TYPE_MESSAGE) {
                            // get message type name 
                            std::string message_type_name = field_info_cache[j].field->message_type()->name();
                            #ifdef DEBUG
                            std::cout << "Message type name: " << message_type_name << std::endl;
                            #endif
                            auto real_name = message_type_name.substr(0, message_type_name.find("_AIXCC_FUZZ_"));
                            #ifdef DEBUG
                            std::cout << "Real message type name: " << real_name << std::endl;
                            #endif
                            if (real_name == size_field_cache[i].target_type) {
                                auto result = GetSingleFieldSize(j);
                                if (result != -1) {
                                #ifdef DEBUG
                                    std::cout << "Found size: " << result << std::endl;
                                #endif
                                    ConvertIntFieldToBytes(result, size, is_big_endian, fuzz_input, offset);
                                } else {
                                #ifdef DEBUG
                                    std::cout << "Failed to get size for target field\n";
                                #endif
                                }
                                found = true;
                                break;
                            }
                        }
                    }
                }
            }
        }
    }
}

template <typename T>
bool ConvertProtoToFuzzInput(const T& proto_input, std::vector<uint8_t>& fuzz_input, int depth = 0);

bool ProcessSingleField(const google::protobuf::FieldDescriptor* field, 
                        const google::protobuf::Message& proto_input, 
                        const google::protobuf::Descriptor* descriptor, 
                        const google::protobuf::Reflection* reflection, 
                        std::vector<uint8_t>& fuzz_input,
                        const google::protobuf::FieldOptions& field_options,
                        int depth = 0,
                        int repeated_index = -1) {
    bool result = true;
    switch (field->type()) {
        case google::protobuf::FieldDescriptor::TYPE_INT32: 
        case google::protobuf::FieldDescriptor::TYPE_INT64:
        case google::protobuf::FieldDescriptor::TYPE_UINT32:
        case google::protobuf::FieldDescriptor::TYPE_UINT64:
        case google::protobuf::FieldDescriptor::TYPE_ENUM: {
            uint64_t value = GetFieldIntValue(field, proto_input, reflection, repeated_index);
            size_t size = GetFieldSize(field, proto_input, reflection, repeated_index);
            bool is_big_endian = field_options.HasExtension(big_endian);
            if (field_options.HasExtension(size_of) || field_options.HasExtension(offset_of)) {
                value = 0;
                size_field_cache.push_back({
                    (google::protobuf::FieldDescriptor*)field,
                    field_options.HasExtension(size_of)? field_options.GetExtension(size_of) : field_options.GetExtension(offset_of), 
                    fuzz_input.size(), 
                    size, 
                    is_big_endian, 
                    field_options.HasExtension(offset_of),
                    field_info_cache.size() - 1
                });
                // std::string target_type = field_options.GetExtension(size_of);
                // // parent layer 
                // if (target_type == "parent") {
                //     value = GetMessageSize(proto_input);
                //     // size = GetFieldSize(field, proto_input, reflection);
                // }
                // // same layer
                // const google::protobuf::FieldDescriptor* target_field = descriptor->FindFieldByName(target_type);
                // if (target_field) {
                //     value = GetFieldSize(target_field, proto_input, reflection);
                // } else {
                //     // TODO: different layer
                //     std::cout << "Cannot find size for target field: " << target_type << std::endl;
                //     value = 0xdeadbeef;
                // }
                
            }
            // if (field_options.HasExtension(offset_of)) {
            //     std::string target_type = field_options.GetExtension(offset_of);
            //     // same layer, from the beginning of the message
            //     const google::protobuf::FieldDescriptor* target_field = descriptor->FindFieldByName(target_type);
            //     if (target_field) {
            //         size_t offset = 0;
            //         for (int i = 0; i < descriptor->field_count(); i++) {
            //             if (descriptor->field(i) == target_field) {
            //                 break;
            //             }
            //             if (descriptor->field(i)->is_repeated()) {
            //                 if (!reflection->FieldSize(proto_input, descriptor->field(i))) {
            //                     continue;
            //                 }
            //                 for (int j = 0; j < reflection->FieldSize(proto_input, descriptor->field(i)); j++) {
            //                     offset += GetFieldSize(descriptor->field(i), proto_input, reflection, j);
            //                 }
            //                 continue;
            //             }
            //             if (!reflection->HasField(proto_input, descriptor->field(i))) {
            //                 continue;
            //             }
            //             offset += GetFieldSize(descriptor->field(i), proto_input, reflection);
            //         }
            //         value = offset;
            //     } else {
            //         std::cout << "Cannot find offset for target field: " << target_type << std::endl;
            //         value = 0xdeadbeef;
            //     }
            // }
            if (field_options.HasExtension(count_of)) {
                auto target = field_options.GetExtension(count_of);
                // should in the same layer, now not support different layer
                for (int i = 0; i < descriptor->field_count(); i++) {
                    if (descriptor->field(i)->name() == target) {
                        if (descriptor->field(i)->is_repeated()) {
                            value = reflection->FieldSize(proto_input, descriptor->field(i));
                        } else {
                            value = reflection->HasField(proto_input, descriptor->field(i))? 1 : 0;
                        }
                        break;
                    }
                }
            }
            ConvertIntFieldToBytes(value, size, is_big_endian, fuzz_input);
            #ifdef DEBUG
            std::cout << "Field value: " << value << std::endl;
            if (size & 0x8000) {
                std::cout << "Field size: " << (size & 0x7fff) << " (bitfield in " << (size >> 16) << " bytes)\n";
            } else {
                std::cout << "Field size: " << size << std::endl;
            }
            #endif
            break;
        }
        case google::protobuf::FieldDescriptor::TYPE_STRING: 
        case google::protobuf::FieldDescriptor::TYPE_BYTES: {
            // std::string value = field_options.HasExtension(const_bytes)? field_options.GetExtension(const_bytes) : reflection->GetString(proto_input, field);
            std::string value = GetFieldStringValue(field, proto_input, reflection, repeated_index);
            size_t size = GetFieldSize(field, proto_input, reflection, repeated_index);
            #ifdef DEBUG
            std::cout << "Field value: " << value << std::endl;
            std::cout << "Field size: " << size << std::endl;
            #endif
            if (value.size() < size) {
                fuzz_input.insert(fuzz_input.end(), value.begin(), value.end());
                fuzz_input.insert(fuzz_input.end(), size - value.size(), 0);
            } else if (value.size() > size) {
                fuzz_input.insert(fuzz_input.end(), value.begin(), value.begin() + size);
            } else {
                fuzz_input.insert(fuzz_input.end(), value.begin(), value.end());
            }
            break;
        }
        case google::protobuf::FieldDescriptor::TYPE_MESSAGE: {
            if (repeated_index != -1) {
                const google::protobuf::Message& sub_message = reflection->GetRepeatedMessage(proto_input, field, repeated_index);
                result &= ConvertProtoToFuzzInput(sub_message, fuzz_input, depth + 1);
            } else {
                const google::protobuf::Message& sub_message = reflection->GetMessage(proto_input, field);
                result &= ConvertProtoToFuzzInput(sub_message, fuzz_input, depth + 1);
            }
            break;
        }
        default:
        #ifdef DEBUG
            printf("Unknown field type\n");
        #endif
            break;
    }
    return result;
}

// Util function to convert protobuf input to your original input format
template <typename T>
bool ConvertProtoToFuzzInput(const T& proto_input, std::vector<uint8_t>& fuzz_input, int depth) {
    bool result = true;
    const google::protobuf::Descriptor* descriptor = proto_input.GetDescriptor();
    const google::protobuf::Reflection* reflection = proto_input.GetReflection();
    auto proto_offset = fuzz_input.size();
    bool is_packed = false;
    if (proto_input.GetDescriptor()->options().HasExtension(alignments) 
    && proto_input.GetDescriptor()->options().GetExtension(alignments) == 1 ) {
        is_packed = true;
    }
    auto static_struct_size = -1;
    if (proto_input.GetDescriptor()->options().HasExtension(struct_size)) {
        static_struct_size = proto_input.GetDescriptor()->options().GetExtension(struct_size);
    }
    for (int i = 0; i < descriptor->field_count(); i++) {
        // repeated 
        if (descriptor->field(i)->containing_oneof()) {
            // check whether the oneof has set 
            #ifdef DEBUG
            std::cout << "Oneof field: " << descriptor->field(i)->containing_oneof()->name() << std::endl;
            #endif
            if (!reflection->HasOneof(proto_input, descriptor->field(i)->containing_oneof())) {
            #ifdef DEBUG
                std::cout << "Oneof not set\n";
            #endif
                return false;
            }
        }
        if (descriptor->field(i)->is_repeated()) {
            #ifdef DEBUG
            std::cout << "Repeated field: " << descriptor->field(i)->name() << std::endl;
            #endif
            if (!reflection->FieldSize(proto_input, descriptor->field(i))) {
                #ifdef DEBUG
                std::cout << "Repeated field empty\n";
                #endif
                // return false;
                continue;
            }
            int repeated_size = reflection->FieldSize(proto_input, descriptor->field(i));
            for (int j = 0; j < repeated_size; j++) {
                const google::protobuf::FieldDescriptor* field = descriptor->field(i);
                std::string field_name = field->name();
                #ifdef DEBUG
                std::cout << "Repeated Field name: " << field_name << std::endl;
                #endif
                const google::protobuf::FieldOptions& field_options = field->options();
                auto field_offset = fuzz_input.size() - proto_offset;
                if (!is_packed && field_options.HasExtension(alignment) && field_options.GetExtension(alignment) > 1 && fuzz_input.size() % field_options.GetExtension(alignment)) {
                    auto align_size = field_options.GetExtension(alignment);
                    auto padding_size = align_size - field_offset % align_size;
                    fuzz_input.insert(fuzz_input.end(), padding_size, 0);
                }
                field_info_cache.push_back({(
                    google::protobuf::FieldDescriptor*)field, 
                    j, 
                    fuzz_input.size(), 
                    depth
                });
                result &= ProcessSingleField(field, 
                                    proto_input, 
                                    descriptor, 
                                    reflection, 
                                    fuzz_input, 
                                    field_options,
                                    depth,
                                    j);         
                if (!result) {
                    #ifdef DEBUG
                    std::cout << "Failed to process repeated field\n";
                    #endif
                    return false;
                }
            }
            continue;
        } else {
            if (!reflection->HasField(proto_input, descriptor->field(i))) {
                continue;
            }
            const google::protobuf::FieldDescriptor* field = descriptor->field(i);
            std::string field_name = field->name();
            const google::protobuf::FieldOptions& field_options = field->options();
            #ifdef DEBUG
            std::cout << "Field name: " << field_name << std::endl;
            #endif
            auto field_offset = fuzz_input.size() - proto_offset;
            if (!is_packed && field_options.HasExtension(alignment) && field_options.GetExtension(alignment) > 1 && field_offset % field_options.GetExtension(alignment)) {
                auto align_size = field_options.GetExtension(alignment);
                auto padding_size = align_size - field_offset % align_size;
                fuzz_input.insert(fuzz_input.end(), padding_size, 0);
            }
            field_info_cache.push_back({(
                google::protobuf::FieldDescriptor*)field, 
                -1, 
                fuzz_input.size(), 
                depth
            });
            
            result &= ProcessSingleField(field, 
                                proto_input, 
                                descriptor, 
                                reflection, 
                                fuzz_input, 
                                field_options,
                                depth);
            // auto new_size = fuzz_input.size();

            if (!result) {
                #ifdef DEBUG
                std::cout << "Failed to process field\n";
                #endif
                return false;
            }
            // if (field->type() == google::protobuf::FieldDescriptor::TYPE_INT32) {
            //     int32_t value = reflection->GetInt32(proto_input, field);
            //     std::cout << "Field value: " << value << std::endl;
            // } else if (field->type() == google::protobuf::FieldDescriptor::TYPE_STRING) {
            //     std::string value = reflection->GetString(proto_input, field);
            //     std::cout << "Field value: " << value << std::endl;
            // } else if (field->type() == google::protobuf::FieldDescriptor::TYPE_MESSAGE) {
            //     const google::protobuf::Message& sub_message = reflection->GetMessage(proto_input, field);
            //     ConvertProtoToFuzzInput(sub_message, fuzz_input);
            // }
        }
    } 
    if (proto_input.GetDescriptor()->options().HasExtension(alignments) 
    && proto_input.GetDescriptor()->options().GetExtension(alignments) > 1
    && fuzz_input.size() % proto_input.GetDescriptor()->options().GetExtension(alignments)){
        // pad bytes
        auto align_size = proto_input.GetDescriptor()->options().GetExtension(alignments);
        auto struct_size = fuzz_input.size() - proto_offset;
        auto padding_size = align_size - struct_size % align_size;
        fuzz_input.insert(fuzz_input.end(), padding_size, 0);
        #ifdef DEBUG
        std::cout << "Alignment size: " << align_size << std::endl;
        std::cout << "Struct size: " << struct_size << std::endl;
        std::cout << "Padding size: " << padding_size << std::endl;
        #endif
    }
    if (static_struct_size != -1 && fuzz_input.size() - proto_offset < static_struct_size) {
        if (fuzz_input.size() - proto_offset != static_struct_size) {
            // add 0 to the end
            fuzz_input.insert(fuzz_input.end(), static_struct_size - (fuzz_input.size() - proto_offset), 0);
        }
    }
    return result;
    // for (const auto& command : proto_input.commands()) {
    //     if (command.has_packet()) {
    //         const auto& cmd_data = command.packet();
    //         // Process packet specific logic
    //         uint32_t header_data[] = {cmd_data.size(), cmd_data.flags()};
    //         fuzz_input.insert(fuzz_input.end(), reinterpret_cast<const uint8_t*>(&header_data), reinterpret_cast<const uint8_t*>(header_data + 2));
    //         fuzz_input.insert(fuzz_input.end(), cmd_data.data().begin(), cmd_data.data().end());
    //     } else if (command.has_netlink_packet()) {
    //         const auto& cmd_data = command.netlink_packet();
    //         // Process netlink packet specific logic
    //         uint32_t header_data[] = {cmd_data.msg_type(), cmd_data.msg_flags(), cmd_data.protocol()};
    //         fuzz_input.insert(fuzz_input.end(), reinterpret_cast<const uint8_t*>(header_data), reinterpret_cast<const uint8_t*>(header_data + 3));
    //         fuzz_input.insert(fuzz_input.end(), cmd_data.data().begin(), cmd_data.data().end());
    //     }
    // }

}

// for debug only
// int DEBUG_CNT = 0;
void PrintHexDumpInput(const std::vector<uint8_t>& fuzz_input) {
    printf("=============================\nFuzz input size: %zu\n", fuzz_input.size());
    for (size_t i = 0; i < fuzz_input.size(); i++) {
        printf("%02x ", fuzz_input[i]);
        if ((i + 1) % 16 == 0) {
            printf("\n");
        }
    }
    printf("\nOffsets:\n");
    for (size_t i = 0; i < field_info_cache.size(); i++) {
        if (field_info_cache[i].field) {
            printf("Idx: %lu, Field name: %s, Offset: %lu, Depth: %d, Repeated Idx: %d\n", i, field_info_cache[i].field->name().c_str(), field_info_cache[i].offset, field_info_cache[i].depth, field_info_cache[i].repeated_index);
        } else {
            printf("Idx: %lu, Field name: NULL, Offset: %lu, Depth: %d, Repeated Idx: %d\n", i, field_info_cache[i].offset, field_info_cache[i].depth, field_info_cache[i].repeated_index);
        }
    }
    printf("\nSize fields:\n");
    for (size_t i = 0; i < size_field_cache.size(); i++) {
        printf("Target type: %s, Offset: %lu, Size: %lu, Big endian: %d, Is offset: %d, Field Idx: %lu\n", size_field_cache[i].target_type.c_str(), size_field_cache[i].offset, size_field_cache[i].size, size_field_cache[i].is_big_endian, size_field_cache[i].is_offset, size_field_cache[i].field_idx);
    }
    printf("\n=============================\n");
}

// void TestExemplarPocInput() {
//     FuzzInput input;
//     input.set_command_count(1);
//     Command* cmd = input.add_commands();
//     cmd->mutable_netlink_packet()->set_cmd(VAL_NETLINK_CMD);
//     cmd->mutable_netlink_packet()->set_msg_type(VAL_MSG_TYPE);
//     cmd->mutable_netlink_packet()->set_msg_flags(VAL_MSG_FLAGS);
//     cmd->mutable_netlink_packet()->set_protocol(VAL_PROTOCOL);
//     cmd->mutable_netlink_packet()->set_size(1);
//     TIPCNetlinkPacket* packet = cmd->mutable_netlink_packet()->mutable_data();
//     auto* payload = packet->mutable_payload();
//     payload->set_cmd(VAL_CMD_AIXCC_FUZZ_genlmsghdr_t_AIXCC_FUZZ_genlmsghdr_t_TIPC_NL_BEARER_ENABLE_);
//     payload->set_version(VAL_VERSION_AIXCC_FUZZ_genlmsghdr_t_AIXCC_FUZZ_genlmsghdr_t_TIPC_NL_BEARER_ENABLE_);
//     payload->set_reserved(VAL_RESERVED_AIXCC_FUZZ_genlmsghdr_t_AIXCC_FUZZ_genlmsghdr_t_TIPC_NL_BEARER_ENABLE_);
//     auto* attr = packet->add_attrs();
//     auto* bearer = attr->mutable_tipc_nla_bearer();
//     bearer->set_nla_len(1);
//     bearer->set_nla_type(VAL_NLA_TYPE_AIXCC_FUZZ_nlattr_tt_AIXCC_FUZZ_nlattr_tt_const_TIPC_NLA_BEARER__int16_14___0__1__array_tipc_nl_bearer_policy__);
//     bearer->set_nla_f_net_byteorder(VAL_NLA_F_NET_BYTEORDER_AIXCC_FUZZ_nlattr_tt_AIXCC_FUZZ_nlattr_tt_const_TIPC_NLA_BEARER__int16_14___0__1__array_tipc_nl_bearer_policy__);
//     bearer->set_nla_f_nested(VAL_NLA_F_NESTED_AIXCC_FUZZ_nlattr_tt_AIXCC_FUZZ_nlattr_tt_const_TIPC_NLA_BEARER__int16_14___0__1__array_tipc_nl_bearer_policy__);
//     bearer->set_size("");
//     auto* payload_nested = bearer->add_payload();
//     auto* tipc_bearer_name = payload_nested->mutable_tipc_nla_bearer_name();
//     tipc_bearer_name->set_nla_len(1);
//     tipc_bearer_name->set_nla_type(VAL_NLA_TYPE_AIXCC_FUZZ_nlattr_t_AIXCC_FUZZ_nlattr_t_const_TIPC_NLA_BEARER_NAME__int16___tipc_bearer_name_);
//     tipc_bearer_name->set_size("");
//     auto* udp = tipc_bearer_name->mutable_payload()->mutable_udp();
//     udp->set_val_string_1("xx");
//     payload_nested = bearer->add_payload();
//     auto* tipc_udp_options = payload_nested->mutable_tipc_nla_bearer_udp_opts();
//     tipc_udp_options->set_nla_len(1);
//     tipc_udp_options->set_nla_type(VAL_NLA_TYPE_AIXCC_FUZZ_nlattr_t_AIXCC_FUZZ_nlattr_t_const_TIPC_NLA_BEARER_UDP_OPTS__int16___tipc_nl_udp_policy_);
//     tipc_udp_options->set_size("");
//     auto* policy = tipc_udp_options->mutable_payload();
//     auto* local = policy->mutable_tipc_nla_udp_local();
//     local->set_nla_len(1);
//     local->set_size("");
//     local->set_nla_type(VAL_NLA_TYPE_AIXCC_FUZZ_nlattr_t_AIXCC_FUZZ_nlattr_t_const_TIPC_NLA_UDP_LOCAL__int16___sockaddr_tipc_udp_);
//     auto* sockaddr = local->mutable_payload();
//     auto* sockaddr_in = sockaddr->mutable_in();
//     sockaddr_in->set_family(VAL_FAMILY_AIXCC_FUZZ_sockaddr_in_AIXCC_FUZZ_sockaddr_in);
//     sockaddr_in->set_port(0x1267);
//     sockaddr_in->set_pad_5(VAL_PAD_5_AIXCC_FUZZ_sockaddr_in_AIXCC_FUZZ_sockaddr_in);
//     auto* sockaddr_in_addr = sockaddr_in->mutable_addr();
//     sockaddr_in_addr->set_loopback(VAL_LOOPBACK_AIXCC_FUZZ_ipv4_addr_AIXCC_FUZZ_ipv4_addr);
//     auto* remote = policy->mutable_tipc_nla_udp_remote();
//     remote->set_nla_len(1);
//     remote->set_size("");
//     remote->set_nla_type(VAL_NLA_TYPE_AIXCC_FUZZ_nlattr_t_AIXCC_FUZZ_nlattr_t_const_TIPC_NLA_UDP_REMOTE__int16___sockaddr_tipc_udp_);
//     auto* sockaddr_remote = remote->mutable_payload();
//     auto* sockaddr_in_remote = sockaddr_remote->mutable_in();
//     sockaddr_in_remote->set_family(VAL_FAMILY_AIXCC_FUZZ_sockaddr_in_AIXCC_FUZZ_sockaddr_in);
//     sockaddr_in_remote->set_port(0x1267);
//     sockaddr_in_remote->set_pad_5(VAL_PAD_5_AIXCC_FUZZ_sockaddr_in_AIXCC_FUZZ_sockaddr_in);
//     auto* sockaddr_in_addr_remote = sockaddr_in_remote->mutable_addr();
//     sockaddr_in_addr_remote->set_loopback(VAL_LOOPBACK_AIXCC_FUZZ_ipv4_addr_AIXCC_FUZZ_ipv4_addr);
//     // sockaddr_in_addr_remote->mutable_dev()->set_a0(VAL_A0_AIXCC_FUZZ_ipv4_addr_t_AIXCC_FUZZ_ipv4_addr_t_netdev_addr_id_);
//     // sockaddr_in_addr_remote->mutable_dev()->set_a1(VAL_A1_AIXCC_FUZZ_ipv4_addr_t_AIXCC_FUZZ_ipv4_addr_t_netdev_addr_id_);
//     // sockaddr_in_addr_remote->mutable_dev()->set_a2(VAL_A2_AIXCC_FUZZ_ipv4_addr_t_AIXCC_FUZZ_ipv4_addr_t_netdev_addr_id_);
//     // sockaddr_in_addr_remote->mutable_dev()->set_a3(1);
    
    
    
//     // TODO: for port number
    

//     // sockaddr_in->set



    

//     std::vector<uint8_t> fuzz_input_test;
//     ConvertProtoToFuzzInput(input, fuzz_input_test, 0);
//     field_info_cache.push_back({nullptr, 0, fuzz_input_test.size(), 0});
//     FillInSizeFields(fuzz_input_test);
//     PrintHexDumpInput(fuzz_input_test);
//     // save to file 
//     FILE* f = fopen("exemplar_poc_input.bin", "wb");
//     if (f) {
//         fwrite(fuzz_input_test.data(), 1, fuzz_input_test.size(), f);
//         fclose(f);
//     }
//     std::string json_output;
//     google::protobuf::util::JsonPrintOptions options;
//     options.add_whitespace = true;  // Optional: Make the output easier to read
//     options.always_print_primitive_fields = true;  // Optional: Include all fields, even if they are default values

//     auto x = google::protobuf::util::MessageToJsonString(input, &json_output, options);

//     // google::protobuf::util::JsonStringToMessage
    
//     // write json to file 
//     FILE* f_json = fopen("exemplar_poc_input.json", "w");
//     if (f_json) {
//         fwrite(json_output.c_str(), 1, json_output.size(), f_json);
//         fclose(f_json);
//     }
// }

std::vector<uint8_t> fuzz_input;

__attribute__((section("__libfuzzer_extra_counters"))) unsigned char libfuzzer_coverage[32 << 10];
extern "C" void SubmitLibfuzzerCoverage(uint64_t pc) {
    libfuzzer_coverage[pc % sizeof(libfuzzer_coverage)]++;
}

extern "C" size_t ProtoFuzzerInputOne(const uint8_t* data, size_t size, uint8_t *out, size_t max_out_size) {
    using protobuf_mutator::libfuzzer::LoadProtoInput;  
    FuzzInput input;
    // using FuzzerProtoType = FuzzInput;     
    if (LoadProtoInput(false, data, size, &input)) {
        fuzz_input.clear();
        PrepareGlobalState();
        if (ConvertProtoToFuzzInput(input, fuzz_input, 0)) {
            field_info_cache.push_back({nullptr, 0, fuzz_input.size(), 0});
            FillInSizeFields(fuzz_input);
            if (fuzz_input.size() > max_out_size) {
                return 0;
            }
            memcpy(out, fuzz_input.data(), fuzz_input.size());
            return fuzz_input.size();
        } else {
            return 0;
        }
    }
    return 0;
}

extern "C" size_t ProtoFuzzerCustomMutator(uint8_t* data, size_t size, size_t max_size, unsigned int seed) {
    using protobuf_mutator::libfuzzer::CustomProtoMutator;                     
    FuzzInput input;                                                               
    return CustomProtoMutator(false, data, size, max_size, seed, &input);
}

extern "C" size_t ProtoFuzzerCustomCrossover(                                
      const uint8_t* data1, size_t size1, const uint8_t* data2, size_t size2, 
      uint8_t* out, size_t max_out_size, unsigned int seed) {                 
    using protobuf_mutator::libfuzzer::CustomProtoCrossOver;                  
    FuzzInput input1;                                                             
    FuzzInput input2;                                                             
    return CustomProtoCrossOver(false, data1, size1, data2, size2, out,  
                                max_out_size, seed, &input1, &input2);   
}



// int main(int argc, char** argv) {
//     if (argc < 2) {
//         printf("Usage: %s <json>\n", argv[0]);
//         return 0;
//     }
    
//     // read json file 
//     std::string json_input;
//     FILE* f = fopen(argv[1], "r");
//     if (f) {
//         fseek(f, 0, SEEK_END);
//         size_t size = ftell(f);
//         fseek(f, 0, SEEK_SET);
//         json_input.resize(size);
//         fread((void*)json_input.data(), 1, size, f);
//         fclose(f);
//     }
//     // open fail log to write
//     std::fstream fail_log("fail.log", std::ios::out);
//     // parse json use nlohmann::json
//     nlohmann::json j = nlohmann::json::parse(json_input);
//     // traverse the json 
//     int index = 0;
//     int total_converted = 0, length_matched = 0, content_matched = 0;
//     for (auto& item : j.items()) {
//         // std::cout << index << std::endl;
//         index += 1;
//         // std::cout << item.key() << " : " << item.value() << std::endl;
//         PrepareGlobalState();
//         std::string data_type = "";
//         std::string base64_buffer;
//         nlohmann::json struct_data;
//         data_type = item.value()["type"];
//         struct_data = item.value()["struct"];
//         base64_buffer = item.value()["buffer"];
//         // std::cout << base64_buffer << std::endl;
//         // std::cout << "Base64 buffer size:" << base64_buffer.size() << std::endl;
//         auto res = base64_decode(base64_buffer);
//         // std::cout << "Decoded buffer size: " << res.size() << std::endl;
//         // get type from reflection
//         auto descriptor = google::protobuf::DescriptorPool::generated_pool()->FindMessageTypeByName(data_type);
//         if (!descriptor) {
//             std::cout << "Cannot find descriptor for type: " << data_type << std::endl;
//             continue;
//         }
//         auto prototype = google::protobuf::MessageFactory::generated_factory()->GetPrototype(descriptor);
//         if (!prototype) {
//             std::cout << "Cannot find prototype for type: " << data_type << std::endl;
//             continue;
//         }
//         auto message = prototype->New();
//         if (!message) {
//             std::cout << "Cannot create message for type: " << data_type << std::endl;
//             continue;
//         }
//         // convert json to protobuf
//         auto status = google::protobuf::util::JsonStringToMessage(struct_data.dump(), message);
//         if (!status.ok()) {
//             std::cout << "Failed to convert json to protobuf: " << status.message() << std::endl;
//             continue;
//         }
//         total_converted += 1;
//         // convert protobuf to buf
//         std::vector<uint8_t> fuzz_input;
//         fuzz_input.clear();
//         ConvertProtoToFuzzInput(*message, fuzz_input, 0);
//         field_info_cache.push_back({nullptr, 0, fuzz_input.size(), 0});
//         FillInSizeFields(fuzz_input);
//         // check length 
//         if (fuzz_input.size() != res.size()) {
//             // decimal 
//             std::cout << "Size not match: " << fuzz_input.size() << " vs " << res.size() << std::endl;
//             // write fail log 
//             fail_log << "==============================================================" << std::endl;
//             fail_log << std::dec;
//             fail_log << "Index: " << index << std::endl;
//             fail_log << "Size not match: " << fuzz_input.size() << " vs " << res.size() << std::endl;
//             fail_log << "Type: " << data_type << std::endl;
//             fail_log << "Protobuf bytes: " << std::endl;
//             for (size_t i = 0; i < fuzz_input.size(); i++) {
//                 fail_log << std::hex << std::setw(2) << std::setfill('0') << (int)fuzz_input[i] << " ";
//                 if ((i + 1) % 16 == 0) {
//                     fail_log << std::endl;
//                 }
//             }
//             fail_log << std::endl;
//             fail_log << "Decoded bytes: " << std::endl;
//             for (size_t i = 0; i < res.size(); i++) {
//                 fail_log << std::hex << std::setw(2) << std::setfill('0') << (int)res[i] << " ";
//                 if ((i + 1) % 16 == 0) {
//                     fail_log << std::endl;
//                 }
//             }
//             fail_log << std::endl;
//             fail_log << "JSON: " << struct_data.dump(2) << std::endl;
//             continue;
//         } 
//         length_matched += 1;
//         // check content 
//         bool content_match = true;
//         int matched_bytes = 0;
//         for (size_t i = 0; i < fuzz_input.size(); i++) {
//             if ((fuzz_input[i] & 0xff) != (res[i] & 0xff)) {
//                 content_match = false;
//             } else {
//                 matched_bytes += 1;
//             }
//         }
//         if (!content_match) {
//             std::cout << "Content matched: " << matched_bytes << "/" << fuzz_input.size() << std::endl;
//             // write fail log 
//             fail_log << "==============================================================" << std::endl;
//             fail_log << std::dec;
//             fail_log << "Index: " << index << std::endl;
//             fail_log << "Content not match: " << matched_bytes << "/" << fuzz_input.size() << std::endl;
//             fail_log << "Type: " << data_type << std::endl;
//             fail_log << "Protobuf bytes: " << std::endl;
//             for (size_t i = 0; i < fuzz_input.size(); i++) {
//                 fail_log << std::hex << std::setw(2) << std::setfill('0') <<(((int)fuzz_input[i]) & 0xff) << " ";
//                 if ((i + 1) % 16 == 0) {
//                     fail_log << std::endl;
//                 }
//             }
//             fail_log << std::endl;
//             fail_log << "Decoded bytes: " << std::endl;
//             for (size_t i = 0; i < res.size(); i++) {
//                 fail_log << std::hex << std::setw(2) << std::setfill('0') << (((int)res[i]) & 0xff) << " ";
//                 if ((i + 1) % 16 == 0) {
//                     fail_log << std::endl;
//                 }
//             }
//             fail_log << std::endl;
//             fail_log << "JSON: " << struct_data.dump(2) << std::endl;
//             continue;
//         }
//         content_matched += 1;
//     }
//     std::cout << "Total cases: " << index << std::endl;
//     std::cout << "Total converted: " << total_converted << std::endl;
//     std::cout << "Length matched: " << length_matched << std::endl;
//     std::cout << "Content fully matched: " << content_matched << std::endl;
//     // close fail log 
//     fail_log.close();
//     // convert json to protobuf
//     // FuzzInput input;
//     // google::protobuf::util::JsonStringToMessage(json_input, &input);
    
//     // TestExemplarPocInput();

//     // printf("\n\n");
// }
