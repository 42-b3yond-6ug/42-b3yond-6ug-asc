from concurrent.futures import ThreadPoolExecutor, as_completed
import subprocess
import shutil
import time
import random
import os

SYZ_QUERY = '/home/youngjoo/works/syzkaller/syz-query/syz-query'
DB_DIR = 'db/'

data = ''
with open('./syz-features/struct.txt','r') as f:
    data = f.read().split('\n')[:-1]


# convert sendmsg to sendto
def convert(name):
    output = "tmp_"+str(random.randint(0,0xffffffffffffffff))
    try:
        cmd = SYZ_QUERY + " -syscall '" + name + "' -convert-sendto "  + "-out " + output
        subprocess.check_output(cmd, shell=True, stderr=subprocess.DEVNULL)
    except:
        return

    with open(output,'r') as f:
        data = f.read()
        data = data.replace('"name": "sendmsg', '"name": "sendto')
        with open(output+'modified','w') as f2:
            f2.write(data)
    shutil.move(output+'modified', DB_DIR + name.replace('sendmsg$', 'sendto_'))
    os.remove(output)

def process_line(line):
    name = line[:line.find('|')]
    output = "tmp_"+str(random.randint(0,0xffffffffffffffff))

    #if name.find('sendto') == -1 and name.find('sendmsg') == -1:
    #    return
    if name.find('sendmsg') != -1:
        convert(name)
    try:
        cmd = SYZ_QUERY + " -syscall '" + name + "' "  + "-out " + output
        subprocess.check_output(cmd, shell=True, stderr=subprocess.DEVNULL)
        shutil.move(output, DB_DIR + name.replace('$', '_'))
        return f"Processed {name}"
    except:
        return f"Error {name}"

with ThreadPoolExecutor(max_workers=4) as executor:
    futures = [executor.submit(process_line, line) for line in data]

    i = 0
    for future in as_completed(futures):
        result = future.result()
        if (result):
            print(result, i, "/", len(data))
            i += 1

os.system('python3 adjustmentDB.py')
