#!/usr/bin/python3
import subprocess
import sys
import time
import os

PROTO_BIN = "/home/youngjoo/works/protobuf/bin/protoc"
SYZKALLER_PROTO = "/home/youngjoo/works/protobuf/bin/syzkaller.proto"
HARNESS_DIR = "/home/youngjoo/works/linux_kernel_harnesses/"

OUT = "output.txt"

if not os.path.isfile(PROTO_BIN):
    print("Please set the protoc binary path")
    exit(0)
if not os.path.isfile(SYZKALLER_PROTO):
    print("Please set the syzkaller.proto file path")
    exit(0)
if not os.path.isdir(HARNESS_DIR):
    print("Please set harrness directory")
    exit(0)

def dotest(f, name):
    # setting env
    subprocess.call("mkdir -p out", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.call("rm -rf out/*", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # building inliner and trace generator
    #print("Building proto generator and inliner ..")
    ret = subprocess.call("clang -shared -fPIC inliner.cpp -o inliner.so", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if ret != 0:
        raise Exception("Error in building inliner")
    ret = subprocess.call("clang -shared -fPIC syz-analyzer.cpp trace_generator.cpp -o trace_generator.so -lz3 -g", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if ret != 0:
        raise Exception("Error in building trace generator")

    # building harness
    #print("Building harness..")
    ret = subprocess.call(f"clang -emit-llvm -fno-discard-value-names -S {name} -o /tmp/harness.ll -O3", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if ret != 0:
        raise Exception("Error in building given harness")
    ret = subprocess.call(f"opt -load ./inliner.so -inliner -scalarizer -enable-new-pm=0 /tmp/harness.ll -S -o /tmp/harness_inlined.ll", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if ret != 0:
        raise Exception("Error in inlining harness")

    #print("Running proto generator ..")
    start = time.time()
    try:
        ret = subprocess.run(f"opt -load ./trace_generator.so -trace_generator -enable-new-pm=0 /tmp/harness_inlined.ll", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=600) 
        if ret.returncode != 0:
            raise Exception("Error in generating proto file")
    except subprocess.TimeoutExpired:
        f.write(f"[error] {name} | timeout \n")
        return
    print(f"Elapsed time: {time.time()-start:.2f} seconds")

    #print("Evaluating ..")
    error = False
    subprocess.call(f"cp {SYZKALLER_PROTO} ./out/", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for entry in os.listdir("./out"):
        if entry.endswith("proto") and entry != "syzkaller.proto":
            ret = subprocess.call([PROTO_BIN, "--proto_path", "./out/", "./out/"+entry, "-o", "/tmp/out"])
            if ret != 0:
                error = True
                #raise Exception(f"Error in testing {entry}")
                print(f"{entry} error")
            else:
                print(f"{entry} done")

    if error:
        f.write(f"[error] {name} | time : {time.time()-start:.2f}\n")
    else :
        f.write(f"[success] {name} | time : {time.time()-start:.2f}\n")

    #print("Evaluating done ..")


def search(path):
    f = open(OUT, 'w')
    for root, _, files in os.walk(path):
        for file in files:
            filename = root  + "/" + file
            if filename.endswith("harness_L1.c") or filename.endswith("harness_L2.c"):
                print("process ", filename)
                dotest(f, filename)
    f.close()

search(HARNESS_DIR)
