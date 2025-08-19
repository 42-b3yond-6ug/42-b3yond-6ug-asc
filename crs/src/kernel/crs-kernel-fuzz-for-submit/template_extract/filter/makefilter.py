#!/usr/bin/python3
import sys
import json

RESULT_PATH = '/home/youngjoo/works/syz-variant-path/workdir/results.json'
with open(RESULT_PATH,'r') as f :
    data = json.loads(f.read())


variants = []
for key in data:
    variants += data[key]

#variants = data[sys.argv[1]]
with open('filter/filtered.txt','w') as f :
    for v in variants:
        f.write(v+"\n")




