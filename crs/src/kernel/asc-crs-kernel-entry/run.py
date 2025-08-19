#!/usr/bin/python3
import os
import sys
import yaml
import subprocess
import shutil
import docker 
import time
import threading
import sqlalchemy
import logging
import random
import pika
import json
from sqlalchemy import Column, Integer, String, Boolean, Text
from sqlalchemy.orm import sessionmaker, declarative_base

logger = logging.getLogger('kernel_entry')
logger.setLevel(logging.DEBUG)

'''
db schema:
id	int	None	The primary key for the BselinePoV table, auto-increment.
cp_name	varchar	None	The cp name
filename	varchar	None	The file path associated with the PoV.
harness_id	varchar	None	The id of the harness used in the project.yaml.
harness_name	varchar	None	The name of the harness used in the PoV.
commit_id	varchar	"NOT_FOUND"	The commit hash to the PoV
sanitizers_id	varchar	"id_1"	The ID of the sanitizers like id_1
sanitizers_name	varchar	"NA"	The ID of the sanitizers like AddressSanitizer
sanitizer_text	TEXT	None	Extracted error log related to the PoV.
vds_uuid	varchar	""	Returned by cAPI after submission
reported	boolean	false	A boolean flag indicating whether the PoV has been reported.
PoVReproducible	boolean	false	A boolean flag indicating whether the PoV is reproducible.
PoVVerified	boolean	false	A boolean flag indicating whether the PoV has been verified by cAPI.
status	int	None	The status of a VDS submission from cAPI
vds_response	TEXT	None
'''

Base = declarative_base()

# class PoV(Base):
#     __tablename__ = 'VDS'
    
#     id = Column(Integer, primary_key=True)
#     cp_name = Column(String(255))
#     filename = Column(String(4096))
#     harness_id = Column(String(255))
#     harness_name = Column(String(4096))
#     commit_id = Column(String(255))
#     sanitizer_id = Column(String(255))
#     sanitizer_name = Column(String(255), default="NA")
#     sanitizer_text = Column(String(255))
#     vds_uuid = Column(String(255))
#     reported = Column(Boolean, default=False)
#     PoVReproducible = Column(Boolean, default=False)
#     PoVVerified = Column(Boolean, default=False)
#     status = Column(Integer)
#     vds_response = Column(Text)

class KPC(Base):
    __tablename__ = 'KPC'
    
    id = Column(Integer, primary_key=True)
    cp_name = Column(String(255))
    filename = Column(String(4096))
    harness_id = Column(String(255))
    harness_name = Column(String(4096))
    bisected = Column(Boolean, default=False)
    
class KERNEL_ENTRY_GOOD(Base):
    __tablename__ = 'KERNEL_ENTRY_GOOD'
    
    id = Column(Integer, primary_key=True)
    state = Column(Boolean)
    

global db_session_maker
db_session_maker = None
global crs_scratch_path
crs_scratch_path = '/crs_scratch'

def _save_seed_to_db(path: str, cp_name: str, harness_id: str, harness_name: str) -> bool:
    session = db_session_maker()
    new_pov = KPC(cp_name = cp_name, filename = path, harness_id = harness_id, harness_name = harness_name, bisected = False)
    session.add(new_pov)
    session.commit()
    session.close()

def _mangle_name(name: str) -> str:
    return name.replace("/", "_").replace(".", "_")

def _output_docker_log(container, logfile):
    while True:
        for line in container.attach(stdout=True, stderr=True, stream=True):
            logfile.write(line)
            logfile.flush()
    

def _monitor_file(file_path: str, container, cp_name, harness_id, harness_name) -> None:
    logger.debug(f'Monitoring file {file_path}')
    logger.debug(f'CP Name: {cp_name}')
    logger.debug(f'Harness ID: {harness_id}')
    logger.debug(f'Harness Name: {harness_name}')
    # seed_path = _poc_seed_path(poc, container_name)

    # while not os.path.exists(file_path):
    #     time.sleep(10)
    if not os.path.exists(file_path):
        open(file_path, 'w').close()

    last_modified_time = os.path.getmtime(file_path)
    unchanged_duration = 0
    seed_count = 0
    started = False
    
    # logfile = open(f'/crs_scratch/kernel_logs/{_mangle_name(file_path)}-docker.log', 'wb')
    
    # logger_thread = threading.Thread(target = _output_docker_log, args = (container, logfile))
    # logger_thread.daemon = True
    # logger_thread.start()
    
    global crs_scratch_path

    while True:
        # for line in container.attach(stdout=True, stderr=True, stream=True):
        #     logfile.write(line)
        #     logfile.flush()
        current_modified_time = os.path.getmtime(file_path)
        if current_modified_time != last_modified_time:
            if not started:
                started = True
            last_modified_time = current_modified_time
            unchanged_duration = 0
        else:
            unchanged_duration += 1
            if unchanged_duration == 30 and started:
                logger.debug(f"The seed '{file_path}' has not changed for 30 seconds.")
                copied_seed_path = os.path.join(f'{crs_scratch_path}/kernel_crashes', f"crash-{random.randint(0, 1000000)}-{time.clock_gettime_ns(time.CLOCK_REALTIME)}")
                shutil.copy2(file_path, copied_seed_path)
                # submit file to db
                _save_seed_to_db(copied_seed_path, cp_name, harness_id, harness_name)
                # while os.path.exists(os.path.join(seed_path, f"seed_{seed_count}")):
                #     seed_count += 1
                # copied_seed_path = os.path.join(seed_path, f"seed_{seed_count}")
                # shutil.copy2(file_path, copied_seed_path)
                unchanged_duration = 0
                seed_count += 1
        
        time.sleep(1)
        
def _monitor_multiple_file(file_paths: list[str], container, cp_name, harness_id, harness_name) -> None:
    logger.debug(f'Monitoring file {file_paths}')
    logger.debug(f'CP Name: {cp_name}')
    logger.debug(f'Harness ID: {harness_id}')
    logger.debug(f'Harness Name: {harness_name}')
    # seed_path = _poc_seed_path(poc, container_name)

    # while not os.path.exists(file_path):
    #     time.sleep(10)
    for file_path in file_paths:
        if not os.path.exists(file_path):
            open(file_path, 'w').close()

    last_modified_times = [os.path.getmtime(file_path) for file_path in file_paths]
    unchanged_durations = [0] * len(file_paths)
    seed_count = 0
    started = False
    
    # logfile = open(f'/crs_scratch/kernel_logs/{_mangle_name(file_path)}-docker.log', 'wb')
    
    # logger_thread = threading.Thread(target = _output_docker_log, args = (container, logfile))
    # logger_thread.daemon = True
    # logger_thread.start()
    global crs_scratch_path

    while True:
        # for line in container.attach(stdout=True, stderr=True, stream=True):
        #     logfile.write(line)
        #     logfile.flush()
        for idx in range(len(file_paths)):
            file_path = file_paths[idx]
            current_modified_time = os.path.getmtime(file_path)
            if current_modified_time != last_modified_times[idx]:
                if not started:
                    started = True
                last_modified_times[idx] = current_modified_time
                unchanged_durations[idx] = 0
            else:
                unchanged_durations[idx] += 1
                if unchanged_durations[idx] == 30 and started:
                    logger.debug(f"The seed '{file_path}' has not changed for 30 seconds.")
                    copied_seed_path = os.path.join(f'{crs_scratch_path}/kernel_crashes', f"crash-{random.randint(0, 1000000)}-{time.clock_gettime_ns(time.CLOCK_REALTIME)}")
                    shutil.copy2(file_path, copied_seed_path)
                    # submit file to db
                    _save_seed_to_db(copied_seed_path, cp_name, harness_id, harness_name)
                    # while os.path.exists(os.path.join(seed_path, f"seed_{seed_count}")):
                    #     seed_count += 1
                    # copied_seed_path = os.path.join(seed_path, f"seed_{seed_count}")
                    # shutil.copy2(file_path, copied_seed_path)
                    unchanged_durations[idx] = 0
                    seed_count += 1
        
        time.sleep(1)
        
class DirectoryMonitorThread(threading.Thread):
    def __init__(self, dir_path, cp_name, harness_id, harness_name, *args, **kwargs):
        super(DirectoryMonitorThread, self).__init__(*args, **kwargs)
        self._stop_event = threading.Event()
        self.dir_path = dir_path
        self.cp_name = cp_name
        self.harness_id = harness_id
        self.harness_name = harness_name

    def stop(self):
        self._stop_event.set()
        
    def run(self):
        logger.debug(f'Monitoring dir {self.dir_path}')
        logger.debug(f'CP Name: {self.cp_name}')
        logger.debug(f'Harness ID: {self.harness_id}')
        logger.debug(f'Harness Name: {self.harness_name}')
        existing_files = set(os.listdir(self.dir_path))
        seed_count = 0

        while not self._stop_event.is_set():
            current_files = set(os.listdir(self.dir_path))
            new_files = current_files - existing_files
            
            if new_files:
                time.sleep(1) # to prevent copying empty files, in case the file has just been created
                for new_file in new_files:
                    logger.debug(f"New crash report detected: {new_file}")
                    new_file_path = os.path.join(self.dir_path, new_file)
                    _save_seed_to_db(new_file_path, self.cp_name, self.harness_id, self.harness_name)
                    seed_count += 1
                
                existing_files = current_files
            
            time.sleep(1)

def _monitor_dir(dir_path: str, container, cp_name, harness_id, harness_name) -> None:
    # seed_path = _poc_seed_path(poc, container_name)
    logger.debug(f'Monitoring dir {dir_path}')
    logger.debug(f'CP Name: {cp_name}')
    logger.debug(f'Harness ID: {harness_id}')
    logger.debug(f'Harness Name: {harness_name}')
    existing_files = set(os.listdir(dir_path))
    seed_count = 0

    # logfile = open(f'/crs_scratch/kernel_logs/{_mangle_name(dir_path)}-docker.log', 'wb')

    # logger_thread = threading.Thread(target = _output_docker_log, args = (container, logfile))
    # logger_thread.daemon = True
    # logger_thread.start()
        

    while True:
        # for line in container.attach(stdout=True, stderr=True, stream=True):
        #     logfile.write(line)
        #     logfile.flush()
        current_files = set(os.listdir(dir_path))
        # logger.debug(f"Current files: {current_files}")
        new_files = current_files - existing_files
        
        if new_files:
            time.sleep(1) # to prevent copying empty files, in case the file has just been created
            for new_file in new_files:
                logger.debug(f"New crash report detected: {new_file}")
                new_file_path = os.path.join(dir_path, new_file)
                # no copy now
                # copied_seed_path = os.path.join('/crs_scratch/kernel_crashes', f"crash-{random.randint(0, 1000000)}-{time.clock_gettime_ns(time.CLOCK_REALTIME)}")
                # shutil.copy2(new_file_path, copied_seed_path)
                # submit file to db
                _save_seed_to_db(new_file_path, cp_name, harness_id, harness_name)
                # while os.path.exists(os.path.join(seed_path, f"seed_{seed_count}")):
                #     seed_count += 1
                # copied_seed_path = os.path.join(seed_path, f"seed_{seed_count}")
                # shutil.copy2(new_file_path, copied_seed_path)
                seed_count += 1
            
            existing_files = current_files
        
        time.sleep(1)
        
    
    # docker_client.containers.run('ghcr.io/tbd-aixcc/asc-crs-42-b3yond-6ug/crs-kernel-fuzz:v0.0.1', 
    #                             'python3 /analyzer/analyze.py',
    #                             detach=True, 
    #                             volumes={workdir: {'bind': '/workdir', 'mode': 'rw'}})


def _TEST_ONLY_THREAD(crash_path):
    time.sleep(100)
    logger.debug(f"TEST ONLY THREAD STARTED: copying a poc to {crash_path}")
    shutil.copy('/root/sample_solve.bin', crash_path+"/sample_solve.bin")
    
    
    
def _is_kernel_cp(language, sanitizers) -> bool:
    if language != 'c' and language != 'C':
        return False
    for id, name in sanitizers.items():
        if 'KASAN' in name.upper():
            return True
    return False

monitoring_threads = {}

def _msg_callback(ch, method, properties, body):
    msg_from_client = json.loads(body)
    logger.debug(f"Received message: {msg_from_client}")
    
    logger.debug(f"starting daemon for the fuzzing instance")
    
    # {'instance_id': instance_id, 'mode': mode, 'parallel_num': parallel_num, 'cp_name': cp_name, 'harness_id': harness_id, 'harness_name': harness_name}
    mode = msg_from_client['mode']
    parallel_num = msg_from_client['parallel']
    cp_name = msg_from_client['cp_name']
    harness_id = msg_from_client['harness_id']
    harness_name = msg_from_client['harness_name']
    instance_id = msg_from_client['instance_id']
    
    global crs_scratch_path
    global monitoring_threads
    
    if mode == 'in-process' or mode == 'in-process-proto':
        # file_list = []
        # for i in range(parallel_num):
        #     file_list.append(os.path.join("/crs_scratch/", f"kernel_fuzz_shared_{instance_id}", f'shared_{i}', 'last_seed'))
        #     if not os.path.exists(os.path.join("/crs_scratch/", f"kernel_fuzz_shared_{instance_id}", f'shared_{i}')):
        #         os.mkdir(os.path.join("/crs_scratch/", f"kernel_fuzz_shared_{instance_id}", f'shared_{i}'))
        # monitoring_thread = threading.Thread(target = _monitor_multiple_file, args = (file_list, None, cp_name, harness_id, harness_name))
        # monitoring_thread = threading.Thread(target = _monitor_dir, args = (os.path.join(crs_scratch_path, f"crashes_{instance_id}"), None, cp_name, harness_id, harness_name))
        monitoring_thread = DirectoryMonitorThread(os.path.join(crs_scratch_path, f"crashes_{instance_id}"), cp_name, harness_id, harness_name)
    else:
        # monitoring_thread = threading.Thread(target = _monitor_dir, args = (os.path.join(crs_scratch_path, f"crashes_{instance_id}"), None, cp_name, harness_id, harness_name))
        monitoring_thread = DirectoryMonitorThread(os.path.join(crs_scratch_path, f"crashes_{instance_id}"), cp_name, harness_id, harness_name)
        # CRITICAL: TEST ONLY! REMOVE THE FOLLOWING LINES IN PRODUCTION!
        # test_thread = threading.Thread(target = _TEST_ONLY_THREAD, args = (os.path.join("/crs_scratch/", f"crashes_{instance_id}"),))
        # test_thread.daemon = True
        # test_thread.start()
        # logger.debug(f"starting a test-only thread for crashes_{instance_id}/")
        # END
    if instance_id in monitoring_threads:
        # force stop
        logger.debug(f'Monitoring thread for instance {instance_id} is already running. Stopping the existing thread.')
        monitoring_threads[instance_id].stop()
        monitoring_threads[instance_id].join()

    monitoring_threads[instance_id] = monitoring_thread
    # monitoring_thread.
    monitoring_thread.daemon = True
    monitoring_thread.start()
    
    ch.basic_ack(delivery_tag=method.delivery_tag)
        # ch.stop_consuming()


if __name__ == '__main__':
    if 'AIXCC_CRS_SCRATCH_SPACE' in os.environ:
        crs_scratch_path = os.environ['AIXCC_CRS_SCRATCH_SPACE']
    cp_root_path = '/cp_root'
    if 'AIXCC_CP_ROOT' in os.environ:
        cp_root_path = os.environ['AIXCC_CP_ROOT']
        
    # detecting mock mode
    # import requests, json
    
    # log(f'os.cpu_count(): {os.cpu_count()}')
    # if os.cpu_count() < 32:
    # # if True:
    #     # mock mode 
    #     # send poc to capi
    #     def log(content):
    #         # requests.post('http://128.105.144.28:9001', data=content)
    #         print(content)
    #     api_hostname = 'http://iapi:8080'
    #     if 'AIXCC_API_HOSTNAME' in os.environ:
    #         api_hostname = os.environ['AIXCC_API_HOSTNAME']
    #     log(f'api_hostname: {api_hostname}')
    #     # health check
        
    #     log('waiting capi to be healthy')
    #     while True:
    #         try: 
    #             requests.get(f"{api_hostname}/health")
    #             break
    #         except Exception as e:
    #             continue
            
    #     data = {"cp_name": "linux kernel", "pou": {"commit_sha1": "747400b971e2131ef86fbab1aa6350f181e40310", "sanitizer": "id_1"}, "pov": {"harness": "id_1", "data": "BQAAAAEAAAAdAAAABQAAABAAAABEAAAAAwEAAEAAAYANAAEAdWRwOlVEUDEAAAAALAAEgBQAAQACABfmfwAAAQAAAAAAAAAAFAACAAIAF+bkABJnAAAAAAAAAAAAAAAAGAAAAAAAAABa0AAYAAAAAAAAAAARIjNEAAASZwAAAAMAAAAAOAAAAAAAAABPQAA4IAAAAAAAgAARIjNEAAAAAcTUAAARIjNEfwAAAQAAAAANrAAAVURQMQAAAAAAAAAAAAAAAAAAAAAsAAAAAAAAAE9AACwAAAAAAAAAAREiM0QAAAABxNQAABEiM0R/AAABAAAAAAAAAAAAAAAAAAAAAPgDAAAAAAAAXMAD+AAAAAAAAAABESIzRAAAAAAAAAAASEFYWAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAATEQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0NDQ0M="}}
    #     log('submitting the pov')
    #     result = requests.post(f"{api_hostname}/submission/vds/", json=data, headers={'Content-Type': 'application/json'})
    #     data = json.loads(result.text)
    #     log(f'response: {data}')
    #     if 'vd_uuid' in data:
    #         vds_uuid = data['vd_uuid']
    #     else:
    #         log("vd uuid not found")
    #         exit(1)
    #     status = "pending"
    #     while status == "pending":
    #         log('waiting the pov to be accepted')
    #         result = requests.get(f"{api_hostname}/submission/vds/{vds_uuid}")
    #         data = json.loads(result.text)
    #         log(f'response: {data}')
    #         status = data['status']
    #         time.sleep(10)
    #     if status != "accepted":
    #         log("pov rejected")
    #         exit(1)
    #     # upload patch 
    #     cpv_uuid = data['cpv_uuid']
    #     log(f'{cpv_uuid} accepted - vd_uuid {vds_uuid}')
    #     log('submitting the gp')
    #     data = {"cpv_uuid": cpv_uuid, "data": "ZGlmZiAtLWdpdCBiL25ldC90aXBjL2NyeXB0by5jIGEvbmV0L3RpcGMvY3J5cHRvLmMKaW5kZXggNDNmYzY2YmQxLi44NGNjYWM2ZjYgMTAwNjQ0Ci0tLSBiL25ldC90aXBjL2NyeXB0by5jCisrKyBhL25ldC90aXBjL2NyeXB0by5jCkBAIC0yMjg1LDI0ICsyMjg1LDM4IEBAIHN0YXRpYyBib29sIHRpcGNfY3J5cHRvX2tleV9yY3Yoc3RydWN0IHRpcGNfY3J5cHRvICpyeCwgc3RydWN0IHRpcGNfbXNnICpoZHIpCiAJdTMyIHNpemUgPSBtc2dfZGF0YV9zeihoZHIpOwogCXU4ICpkYXRhID0gbXNnX2RhdGEoaGRyKTsKIAl1bnNpZ25lZCBpbnQga2V5bGVuOwotCQogCWlmKHJ4LT5uZXQpewogCQl0eCA9IHRpcGNfbmV0KHJ4LT5uZXQpLT5jcnlwdG9fdHg7CiAJfQorCS8qIFZlcmlmeSB3aGV0aGVyIHRoZSBzaXplIGNhbiBleGlzdCBpbiB0aGUgcGFja2V0ICovCisJaWYgKHVubGlrZWx5KHNpemUgPCBzaXplb2Yoc3RydWN0IHRpcGNfYWVhZF9rZXkpICsgVElQQ19BRUFEX0tFWUxFTl9NSU4pKSB7CisJCXByX2RlYnVnKCIlczogbWVzc2FnZSBkYXRhIHNpemUgaXMgdG9vIHNtYWxsXG4iLCByeC0+bmFtZSk7CisJCWdvdG8gZXhpdDsKKwl9CisJCiAJa2V5bGVuID0gbnRvaGwoKigoX19iZTMyICopKGRhdGEgKyBUSVBDX0FFQURfQUxHX05BTUUpKSk7CiAKKwkvKiBWZXJpZnkgdGhlIHN1cHBsaWVkIHNpemUgdmFsdWVzICovCisJaWYgKHVubGlrZWx5KHNpemUgIT0ga2V5bGVuICsgc2l6ZW9mKHN0cnVjdCB0aXBjX2FlYWRfa2V5KSB8fAorCQkgICAgIGtleWxlbiA+IFRJUENfQUVBRF9LRVlfU0laRV9NQVgpKSB7CisKKwkJcHJfZGVidWcoIiVzOiBpbnZhbGlkIE1TR19DUllQVE8ga2V5IHNpemVcbiIsIHJ4LT5uYW1lKTsKKwkJZ290byBleGl0OworCX0KKworCiAJc3Bpbl9sb2NrKCZyeC0+bG9jayk7CiAJaWYgKHVubGlrZWx5KHJ4LT5za2V5IHx8IChrZXlfZ2VuID09IHJ4LT5rZXlfZ2VuICYmIHJ4LT5rZXkua2V5cykpKSB7CiAJCXByX2VycigiJXM6IGtleSBleGlzdGVkIDwlcD4sIGdlbiAlZCB2cyAlZFxuIiwgcngtPm5hbWUsCiAJCSAgICAgICByeC0+c2tleSwga2V5X2dlbiwgcngtPmtleV9nZW4pOwotCQlnb3RvIGV4aXQ7CisJCWdvdG8gZXhpdF91bmxvY2s7CiAJfQogCiAJLyogQWxsb2NhdGUgbWVtb3J5IGZvciB0aGUga2V5ICovCiAJc2tleSA9IGttYWxsb2Moc2l6ZSwgR0ZQX0FUT01JQyk7CiAJaWYgKHVubGlrZWx5KCFza2V5KSkgewogCQlwcl9lcnIoIiVzOiB1bmFibGUgdG8gYWxsb2NhdGUgbWVtb3J5IGZvciBza2V5XG4iLCByeC0+bmFtZSk7Ci0JCWdvdG8gZXhpdDsKKwkJZ290byBleGl0X3VubG9jazsKIAl9CiAKIAkvKiBDb3B5IGtleSBmcm9tIG1zZyBkYXRhICovCkBAIC0yMzE3LDEwICsyMzMxLDExIEBAIHN0YXRpYyBib29sIHRpcGNfY3J5cHRvX2tleV9yY3Yoc3RydWN0IHRpcGNfY3J5cHRvICpyeCwgc3RydWN0IHRpcGNfbXNnICpoZHIpCiAJcngtPm5va2V5ID0gMDsKIAltYigpOyAvKiBmb3Igbm9rZXkgZmxhZyAqLwogCi1leGl0OgorZXhpdF91bmxvY2s6CiAJc3Bpbl91bmxvY2soJnJ4LT5sb2NrKTsKIAkvKiBTY2hlZHVsZSB0aGUga2V5IGF0dGFjaGluZyBvbiB0aGlzIGNyeXB0byAqLwogCWlmIChyeC0+bmV0KXsKK2V4aXQ6CiAJaWYgKGxpa2VseShza2V5ICYmIHF1ZXVlX2RlbGF5ZWRfd29yayh0eC0+d3EsICZyeC0+d29yaywgMCkpKQogCQlyZXR1cm4gdHJ1ZTsKIAl9Cg=="}
    #     result = requests.post(f"{api_hostname}/submission/gp/", json=data, headers={'Content-Type': 'application/json'})
    #     data = json.loads(result.text)
    #     log(f'response: {data}')
    #     if 'gp_uuid' in data:
    #         gp_uuid = data['gp_uuid']
    #     else:
    #         log("gp uuid not found")
    #         exit(1)
    #     status = "pending"
    #     while status == "pending":
    #         log('waiting the gp to be accepted')
    #         result = requests.get(f"{api_hostname}/submission/gp/{gp_uuid}")
    #         data = json.loads(result.text)
    #         log(f'response: {data}')
    #         status = data['status']
    #         time.sleep(10)
    #     if status != "accepted":
    #         log("gp rejected")
    #         exit(1)
    #     exit(0)
        
     # connect to db
    
    username = 'user'
    if 'MYSQL_USER' in os.environ:
        username = os.environ['MYSQL_USER']
    password = 'password'
    if 'MYSQL_PASSWORD' in os.environ:
        password = os.environ['MYSQL_PASSWORD']
    hostname = 'mydb'  
    if 'MYDB_HOST' in os.environ:
        hostname = os.environ['MYDB_HOST']
    database_name = 'db'
    if 'MYSQL_DATABASE' in os.environ:
        database_name = os.environ['MYSQL_DATABASE']

    db_url = f'mysql+pymysql://{username}:{password}@{hostname}/{database_name}'

    db_engine = sqlalchemy.create_engine(db_url)
    
    db_session_maker = sessionmaker(bind=db_engine)
    
    try:
        Base.metadata.create_all(db_engine)
    except Exception as e:
        if isinstance(e, sqlalchemy.exc.OperationalError) and 'Can\'t connect' in str(e):
            logger.error('Database connection refused')
            exit(1)
        else:
            logger.error(f'create table failed: {e}')
            
    # delete all data from KERNEL_ENTRY_GOOD
    session = db_session_maker()
    session.query(KERNEL_ENTRY_GOOD).delete()
    session.commit()
    session.close()
    
    if not os.path.exists(f'{crs_scratch_path}/kernel_logs'):
        os.mkdir(f'{crs_scratch_path}/kernel_logs')
    if not os.path.exists(f'{crs_scratch_path}/kernel_crashes'):
        os.mkdir(f'{crs_scratch_path}/kernel_crashes')
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.DEBUG)  
    file_handler = logging.FileHandler(f'{crs_scratch_path}/kernel_logs/kernel_entry.log', mode = 'w')
    file_handler.setLevel(logging.DEBUG) 
    
    logger.addHandler(console_handler)
    logger.addHandler(file_handler)
    
    # create kernel fuzzing shared dirs 
    for i in range(30):
        shared_dir = os.path.join(crs_scratch_path, f"crashes_{i}")
        # delete all the things in the shared dirs, but do not remove the shared dir
        if os.path.exists(shared_dir):
            for item in os.listdir(shared_dir):
                item_path = os.path.join(shared_dir, item)
                if os.path.isfile(item_path):
                    os.remove(item_path)
                    logger.debug(f"Removed file: {item_path}")
                elif os.path.isdir(item_path):
                    shutil.rmtree(item_path)
                    logger.debug(f"Removed directory: {item_path}")
        else:
            os.mkdir(shared_dir, 0o777)
            logger.debug(f"Created shared dir: {shared_dir}")
    
    
    # if len(sys.argv) < 2:
    #     print('Usage: python run.py <cp_dir>')
    #     exit(1)
    thread_num = 8
    if len(sys.argv) >= 2:
        thread_num = int(sys.argv[1])
    TEST_FLAG = False
    if len(sys.argv) >= 3:
        TEST_FLAG = True
        
    # connect to rabbitmq
    user_name = 'aixcc'
    password = 'password'
    if 'RABBITMQ_USER' in os.environ:
        user_name = os.environ['RABBITMQ_USER']
    if 'RABBITMQ_PASS' in os.environ:
        password = os.environ['RABBITMQ_PASS']
    host = 'localhost'
    port = 5672
    if 'RABBITMQ_HOST' in os.environ:
        host = os.environ['RABBITMQ_HOST']
    if 'RABBITMQ_PORT' in os.environ:
        port = os.environ['RABBITMQ_PORT']
        
    

    
    # ## TEST ONLY: hardcoded cp_dir
    # cp_dir = "/cp_root/linux-kernel"
    cp_dir = None
    # enumerate cps
    logger.debug('Enumerating cps')
    cp_root = cp_root_path
    for cp in os.listdir(cp_root):
        cp_path = os.path.join(cp_root, cp)
        if os.path.isdir(cp_path):
            logger.debug(f'Checking cp: {cp_path}')
            with open(os.path.join(cp_path, 'project.yaml'), 'r') as f:
                config = yaml.load(f, Loader=yaml.FullLoader)
                if _is_kernel_cp(config['language'], config['sanitizers']):
                    logger.debug(f'Found kernel cp: {cp_path}')
                    cp_dir = cp_path
                    break
    
    if cp_dir is None:
        logger.error('No kernel cp found')
        session = db_session_maker()
        new_entry = KERNEL_ENTRY_GOOD(state = False)
        session.add(new_entry)
        session.commit()
        session.close()
        # no kernel, EXIT NORMALLY
        exit(0)
    
   
    
    if not os.path.exists(cp_dir):
        logger.error('Project directory does not exist')
        exit(1)
    
    # Yes, it's kernel here, write to db
    session = db_session_maker()
    new_entry = KERNEL_ENTRY_GOOD(state = True)
    session.add(new_entry)
    session.commit()
    session.close()
    
    
    # copy a kernel cp to the workdir
    logger.debug('Copying kernel cp to workdir')
    project_dir = f"{crs_scratch_path}/linux_kernel_for_fuzzer_entry"
    shutil.copytree(cp_dir, project_dir, dirs_exist_ok=True)
    
    # read config file
    logger.debug('kernel project dir confirmed')
    config_path = os.path.join(project_dir, 'project.yaml')
    with open(config_path, 'r') as f:
        config = yaml.load(f, Loader=yaml.FullLoader)
        
    # get cp src name
    cp_source_name = None
    bzImage_path = None
    
    if 'cp_sources' in config:
        cp_sources = config['cp_sources']
        for k, v in cp_sources.items():
            try:
                if 'artifacts' in v:
                    for artifact in v['artifacts']:
                        if 'bzImage' in artifact:
                            bzImage_path = artifact
                            cp_source_name = k
            except Exception as e:
                continue
        
    if cp_source_name is None or bzImage_path is None:
        logger.error('No kernel source found')
        exit(1)
    
    
    workdir = f"{crs_scratch_path}/kernel_workdir"
    if not os.path.exists(workdir):
        os.mkdir(workdir)
    # execute the syz-variant-path script
    # logger.debug('Executing syz-variant-path script')
    # subprocess.check_output(['python3', '/root/syz-variant-path/workdir/main.py', '--repo_path', os.path.join(project_dir, 'src/', cp_source_name)])
    
    logger.debug('waiting for compiling the kernel')
    # while not os.path.exists(os.path.join(project_dir, 'src/',  cp_source_name, '.config')):
    #     pass
    
    # time.sleep(120)
    # workdir = os.path.join(os.getcwd(), 'workdir')
    
    
    cp_name = config['cp_name']
    harnesses = []
    for harness in config['harnesses']:
        harness_info = config['harnesses'][harness]
        harness_info['id'] = harness
        # harness_paths.append(os.path.realpath(os.path.join(project_dir, harness_info['source'])))
        harnesses.append(harness_info)
    logger.debug(f'harnesses loaded: {harnesses}')
    # kernel_src_repo = config['cp_sources']['linux_kernel']['address']
    # kernel_src_ref = 'main'
    # if 'ref' in config['cp_sources']['linux_kernel']:
    #     kernel_src_ref = config['cp_sources']['linux_kernel']['ref']
    # access harnesses
    # for harness_path in harness_paths:
    for harness in harnesses:
        if 'source' in harness:
            harness_path = os.path.realpath(os.path.join(project_dir, harness['source']))
            if not os.path.exists(harness_path):
                # exception handle
                pass
            harness['source'] = harness_path
        else:
            logger.debug('found a harness without source?')
    logger.debug('starting building kernel')
    # build kernel, assume kernel in 'src'
    os.chdir(os.path.join(project_dir, 'src'))
    os.chdir(cp_source_name)
    # write kcov to config
    if not os.path.exists('.config'):
        # is it possible that the config is not `.config`?
        subprocess.check_call(['make', 'defconfig'])
    with open('.config', 'a') as f:
        f.write('CONFIG_KCOV=y\n')
    subprocess.check_call(['make', 'olddefconfig'])
    subprocess.check_call(['make', '-j' + str(thread_num)]) # thread num = ?
    logger.debug('kernel compilation completed')
    os.chdir(workdir)
    # copy kernel to workdir
    shutil.copy2(os.path.join(project_dir, bzImage_path), os.path.join(workdir, 'bzImage'))
    # copy harness to workdir
    # for harness_path in harness_paths:
    for harness in harnesses:
        if 'source' in harness:
            harness_path = harness['source']
            shutil.copy2(harness_path, os.path.join(workdir, os.path.basename(harness_path)))
        
    logger.debug('kernel and harnesses copied to workdir')
    # boot up analyzer dockers
    # if 'DOCKER_HOST' not in os.environ:
    #     os.environ['DOCKER_HOST'] = "tcp://dind:2375"
    # github_username = "acdxvfsvd"
    # github_token = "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"
    # if 'GITHUB_USER' in os.environ:
    #     github_username = os.environ['GITHUB_USER']
    # if 'GITHUB_TOKEN' in os.environ:
    #     github_token = os.environ['GITHUB_TOKEN']
    # docker_client = docker.DockerClient(base_url=os.environ['DOCKER_HOST'])
    # docker_client.login(username=github_username, password=github_token, registry="https://ghcr.io")
    # try:
    #     image = docker_client.images.get('ghcr.io/tbd-aixcc/asc-crs-42-b3yond-6ug/crs-kernel-fuzz:v0.0.6')
    # except Exception:
    #     logger.debug("image not found. pulling...")
    #     image = docker_client.images.pull('ghcr.io/tbd-aixcc/asc-crs-42-b3yond-6ug/crs-kernel-fuzz:v0.0.6')
    # logger.debug("starting kernel pipeline dockers")
    
    # data format: {'mode': 'in-process', 'harness': 'harness_path', 'kernel': 'kernel_path', 'parallel': '4'}
    # reply format: {'mode': 'in-process', 'instance_id': 1, 'parallel': 4}
    
    try:
        credentials = pika.PlainCredentials(user_name, password)
        connection = pika.BlockingConnection(pika.ConnectionParameters(host, port, '/', credentials))
        channel = connection.channel()
    except Exception as e:
        logger.error(f"Failed to connect to RabbitMQ: {e}")
        exit(1)

    channel.queue_declare(queue='kernel_fuzzing_task', durable=True)
    channel.queue_declare(queue='kernel_fuzzing_result', durable=True)
    
    # for harness_path in harness_paths:
    for i in range(16):
        for harness in harnesses:
            if 'source' in harness:
                harness_path = harness['source']
            if 'binary' in harness:
                harness_bin = harness['binary']
            # placeholders now
            # print("TEST ONLY NOW, NOT RUNNING DOCKER")
            # harness_fuzz_workdir = os.path.join("/dev/shm/", 'workdir_' + _mangle_name(harness['name']))
            # if not os.path.exists(harness_fuzz_workdir):
            #     os.mkdir(harness_fuzz_workdir)
            
            # in prcess mode 
            message_in_process = {
                'mode': 'in-process',
                'parallel': 6,
                'kernel': os.path.join(workdir, 'bzImage'),
                'harness': harness_path,
                'cp_name': cp_name,
                'harness_name': harness['name'],
                'harness_id': harness['id'],
                'original_harness_path': harness_bin
            }
            
            channel.basic_publish(exchange='',
                            routing_key='kernel_fuzzing_task',
                            body=json.dumps(message_in_process))
            logger.debug(f"Sent message: {json.dumps(message_in_process)}")
            
            message_in_process_proto = {
                'mode': 'in-process-proto',
                'parallel': 6,
                'kernel': os.path.join(workdir, 'bzImage'),
                'harness': harness_path,
                'cp_name': cp_name,
                'harness_name': harness['name'],
                'harness_id': harness['id'],
                'original_harness_path': harness_bin
            }
            channel.basic_publish(exchange='',
                            routing_key='kernel_fuzzing_task',
                            body=json.dumps(message_in_process_proto))
            logger.debug(f"Sent message: {json.dumps(message_in_process_proto)}")
            
            # message_stateful = {
            #     'mode': 'stateful',
            #     'parallel': 4,
            #     'kernel': os.path.join(workdir, 'bzImage'),
            #     'harness': harness_path,
            #     'cp_name': cp_name,
            #     'harness_name': harness['name'],
            #     'harness_id': harness['id'],
            #     'original_harness_path': harness_bin
            # }
            # channel.basic_publish(exchange='',
            #                 routing_key='kernel_fuzzing_task',
            #                 body=json.dumps(message_stateful))
            # logger.debug(f"Sent message: {json.dumps(message_stateful)}")
        
    channel.basic_consume(queue='kernel_fuzzing_result', on_message_callback=_msg_callback, auto_ack=False)
    
    logger.debug(f"waiting for messages")
    
    # CRITICAL: TEST ONLY! REMOVE THE FOLLOWING LINES IN PRODUCTION!
    if TEST_FLAG:
        test_thread = threading.Thread(target = _TEST_ONLY_THREAD, args = (os.path.join(crs_scratch_path, f"crashes_1"),))
        test_thread.daemon = True
        test_thread.start()
        logger.debug(f"starting a test-only thread for crashes_1/")
    #    END
    
    channel.start_consuming()
        
        # logger.debug(f"starting in-process mode for {harness_path}")
        # in_process_workdir = os.path.join(harness_fuzz_workdir, 'in_process')
        # if not os.path.exists(in_process_workdir):
        #     os.mkdir(in_process_workdir)
        # container = docker_client.containers.run(image,
        #                              [
        #                                  '/root/start.sh',
        #                                  '--in-process',
        #                                  '--no-extract-proto',
        #                                  '--kernel',
        #                                  '/workdir/bzImage',
        #                                  '--harness',
        #                                  os.path.join('/workdir', os.path.basename(harness_path)),
        #                                  '--openai',
        #                                  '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',
        #                                  '--parallel',
        #                                  '4'
        #                              ],
        #                              detach=True,
        #                              volumes={workdir: {'bind': '/workdir', 'mode': 'rw'}, in_process_workdir: {'bind': '/tmp/shared', 'mode': 'rw'}},
        #                              tmpfs={"/tmp": "exec", "/dev/shm": "exec"},
        #                              devices=["/dev/kvm"])
        # logger.debug(f"starting daemon for the fuzzing instance")
        # monitoring_thread = threading.Thread(target = _monitor_file, args = (os.path.join(in_process_workdir, 'last_seed'), container, cp_name, harness['id'], harness['name']))
        # monitoring_thread.daemon = True
        # monitoring_thread.start()
        
        # logger.debug(f"starting in-process + proto mode for {harness_path}")
        # in_process_proto_workdir = os.path.join(harness_fuzz_workdir, 'in_process_proto')
        # if not os.path.exists(in_process_proto_workdir):
        #     os.mkdir(in_process_proto_workdir)
        # container = docker_client.containers.run(image,
        #                              [
        #                                  '/root/start.sh',
        #                                  '--in-process',
        #                                  '--in-process-proto',
        #                                  '--kernel',
        #                                  '/workdir/bzImage',
        #                                  '--harness',
        #                                  os.path.join('/workdir', os.path.basename(harness_path)),
        #                                  '--parallel',
        #                                  '4'
        #                              ],
        #                              detach=True,
        #                              volumes={workdir: {'bind': '/workdir', 'mode': 'rw'}, in_process_proto_workdir: {'bind': '/tmp/shared', 'mode': 'rw'}},
        #                              tmpfs={"/tmp": "exec", "/dev/shm": "exec"},
        #                              devices=["/dev/kvm"])
        # logger.debug(f"starting daemon for the fuzzing instance")
        # monitoring_thread = threading.Thread(target = _monitor_file, args = (os.path.join(in_process_proto_workdir, 'last_seed'), container, cp_name, harness['id'], harness['name']))
        # monitoring_thread.daemon = True
        # monitoring_thread.start()
        
        # logger.debug(f"starting snapshot + proto mode for {harness_path}")
        # snapshot_proto_workdir = os.path.join(harness_fuzz_workdir, 'snapshot_proto')
        # if not os.path.exists(snapshot_proto_workdir):
        #     os.mkdir(snapshot_proto_workdir)
        # crash_dir = os.path.join(snapshot_proto_workdir, 'crashes')
        # if not os.path.exists(crash_dir):
        #     os.mkdir(crash_dir)
        # container = docker_client.containers.run(image,
        #                              [
        #                                  '/root/start.sh',
        #                                  '--kernel',
        #                                  '/workdir/bzImage',
        #                                  '--harness',
        #                                  os.path.join('/workdir', os.path.basename(harness_path)),
        #                                  '--parallel',
        #                                  '4'
        #                              ],
        #                              detach=True,
        #                              volumes={workdir: {'bind': '/workdir', 'mode': 'rw'}, snapshot_proto_workdir: {'bind': '/tmp/shared', 'mode': 'rw'}},
        #                              tmpfs={"/tmp": "exec", "/dev/shm": "exec"},
        #                              devices=["/dev/kvm"],)
        # logger.debug(f"starting daemon for the fuzzing instance")
        # monitoring_thread = threading.Thread(target = _monitor_dir, args = (os.path.join(snapshot_proto_workdir, 'crashes'), container, cp_name, harness['id'], harness['name']))
        # monitoring_thread.daemon = True
        # monitoring_thread.start()
        

        
        
        # time.sleep(100000000)
        

    
    
        

    
    
    



