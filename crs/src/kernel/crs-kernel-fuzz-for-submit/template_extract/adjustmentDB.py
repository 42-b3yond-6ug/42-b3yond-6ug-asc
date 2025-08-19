import os
import json

DB = './db'

def modify(data):
    res = False
    if isinstance(data, dict):
        for key, value in data.items():
            if isinstance(value, str):
                if value.startswith("syz_open_dev"):
                    if data["args"][0]["type"] != "ptr":
                        continue
                    var = {"type":"int", "size":8}
                    newArgs = [var, data["args"][0], var, var]
                    data["args"] = newArgs
                    data["name"] = value.replace("syz_open_dev", "openat")
                    res = True
                if value.startswith("syz_init_net_socket"):
                    data["name"] = value.replace("syz_init_net_socket", "socket")
                    res = True
                if value.startswith("openat"):
                    if len(data["args"]) == 4:
                        continue
                    elif len(data["args"]) == 3:
                        var = {"type":"int", "size":8}
                        data["args"].append(var)
                        res = True
            else:
                if modify(value):
                    res = True
    elif isinstance(data, list):
        for item in data:
            if modify(item):
                res = True
    return res 

def load_json(file_path):
    with open(file_path, 'r') as file:
        data = json.load(file)
    return data

def dump_json(data, file_path):
    with open(file_path, 'w') as file:
        json.dump(data, file, indent=4)

def walk(directory):
    for root, dirs, files in os.walk(directory):
        for file in files:
            path = os.path.join(root, file)
            #if file.startswith('syz_open_dev') or file.startswith('syz_init_net_socket'):
            data = load_json(path)
            if modify(data):
                dump_json(data, path)
walk(DB)
