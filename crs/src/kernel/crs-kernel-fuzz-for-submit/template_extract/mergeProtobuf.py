import json
import os 
import hashlib
OUT = './out' 

protoCount = 0

inputList = set()
globalTypes = {}
constTypes = {}
defined = []

def genHash(obj):
    # try with md5
    return abs(hash(json.dumps(obj, sort_keys=True, indent=1)))
    #return hashlib.md5(json.dumps(obj, sort_keys=True, indent=1).encode()).hexdigest()

def handleConst(value):
    if not value in constTypes:
        constTypes[value] = True
        out = ''
        out += f'enum const_type_{value} {{\n'
        out += f'\tconst_type_{value}_field = 1 [(const_int) = {value}];\n'
        out += '}'
        defined.append(out)


def genProto(hashVal, data):
    out = ''

    out += 'message type' + str(hashVal) + ' {\n'
    isUnion = data['type'] == 'union'
    if isUnion:
        out += '\toneof cmd {\n'
    
    fieldId = 1
    for field in data['fields']:
        if isUnion:
            out += '\t'
        out += '\t'

        if 'repeated' in field:
            out += 'repeated '
        elif 'required' in field:
            out += 'required '

        if field['type'] == 'struct' or field['type'] == 'union':
            out += 'type' + str(genHash(field))
        elif field['type'] == 'syzkallerType':
            out += field['typename']
        elif field['type'] == 'const':
            handleConst(field['value'])
            out += f'const_type_{field["value"]}'
        else:
            out += field['type']
        out += ' '

        out += f'field_{fieldId} = {fieldId}'

        if ('size' in field) and (field['type'] != 'syzkallerType'):
            out += f' [(data_size) = {field["size"]}]'
        elif 'sizeof' in field:
            out += f' [(size_of) = "field_{field["sizeof"]}"]'
        
        out += ';\n'
        fieldId += 1
    if isUnion:
        out += '\t}\n'
    out += '}\n'
    defined.append(out)

def handle(data):
    if data["type"] == "struct":
        for field in data["fields"]:
            handle(field)
        hashVal = genHash(data)
        if not hashVal in globalTypes:
            globalTypes[hashVal] = True
            genProto(hashVal, data)
        return hashVal
    elif data["type"] == "union":
        for field in data["fields"]:
            handle(field)
        hashVal = genHash(data)
        if not hashVal in globalTypes:
            globalTypes[hashVal] = True
            genProto(hashVal, data)
        return hashVal
    else:
        return genHash(data)

for file_name in os.listdir(OUT):
    if file_name.endswith('.json'):
        file_path = os.path.join(OUT, file_name)
        f = open(file_path, 'rb')
        data = json.load(f)

        inputList.add(handle(data))

res = ''

res += 'syntax = "proto2";\n'
res += 'import "syzkaller.proto";\n\n'

res += 'message FuzzInput {\n'
res += '\toneof cmd {\n'
fieldId = 1
for inp in inputList:
    res += f'\t\ttype{inp} field_{fieldId} = {fieldId};\n'
    fieldId += 1
res += '\t}\n'
res += '}\n'
res += "\n".join(defined)

with open('out/merged.proto', 'w') as output:
    output.write(res)

