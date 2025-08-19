import os
import subprocess
HARNESS = '/home/youngjoo/works/linux_kernel_harnesses'

poc = []
poc1 = []
poc2 = []
poc1 += ['poc_1049', 'poc_1100', 'poc_413', 'poc_509','poc_515','poc_580', 'poc_581', 'poc_582', 'poc_583', 'poc_584', 'poc_585', 'poc_591', 'poc_593', 'poc_596', 'poc_600','poc_601', 'poc_612']
poc2 += ['poc_1049', 'poc_1066', 'poc_413', 'poc_509','poc_515','poc_580', 'poc_581', 'poc_582', 'poc_583', 'poc_584', 'poc_585', 'poc_591', 'poc_593', 'poc_596', 'poc_600','poc_601', 'poc_612']

poc1 += ['poc_1050', 'poc_1147', 'poc_476', 'poc_590', 'poc_639', 'poc_1133', 'poc_290']
poc2 += ['poc_1050', 'poc_1147', 'poc_476', 'poc_590', 'poc_178', 'poc_1133', 'poc_290', 'poc_639']

poc = poc2
for name in poc:
    subprocess.call('rm -rf hash.txt && touch hash.txt', shell=True)

    print("generating .. ", name)
    dirname = HARNESS + '/' + name + '/L2protobufs'
    subprocess.call('./run_trace_gen23.sh ' + name, shell=True)
    #dirname = HARNESS + '/' + name + '/protobufs'
    #subprocess.call('./run_trace_gen22.sh ' + name, shell=True)

    print("merging .. ", name)
    subprocess.call('python3 mergeProtobuf.py', shell=True)
    subprocess.call('rm -rf ' + dirname , shell=True)
    subprocess.call('mkdir -p ' + dirname , shell=True)
    subprocess.call('cp out/*proto ' + dirname , shell=True)
    subprocess.call('python3 generateMatched.py', shell=True)
    subprocess.call('cp matched.txt ' + dirname , shell=True)
