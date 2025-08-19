import os
import subprocess
from config import ENV_CONFIGS, INPUT_DIR, PROJECT_ENV_FILE, DOCKER_ENV_FILE, RUN_SH_FILE, DOCKERFILE, GENMUT_DIR, GENMUT_DIR_HOST, JAVAC_PLUGIN_DIR, OUTPUT_DIR
import shutil
from dotenv import set_key
import docker
from utils.watchdog import check_is_java
import time
from datetime import datetime
import random
import signal



def signal_handler(sig, frame):
    restart_all(True)
    exit(0)

signal.signal(signal.SIGINT, signal_handler)

client = docker.from_env()

DOCKER_NAMES = []
MAX_RUNTIME = 10 * 60

RUN_SCRIPT = "./" + RUN_SH_FILE
DEBUG = os.environ.get("DEBUG", False)

def get_uuid():
    with open(".uuid") as f:
        return f.read().strip()
    
def execute_command(command):
    #process = subprocess.Popen(command, shell=True, stdout=subprocess.PIPE)
    os.system(command)
    #process.wait()
    #return process.returncode

'''
prepare_env()
docker_image_name = get_docker_image_name()
print(f"docker image name: {docker_image_name}")
pull_source_code()
copy_files_into_image(docker_image_name)
run_build()
harness_path, fuzz_target = get_harness("cve_2021_21677")
if run_genmut(harness_path):
    run_general_fuzz("cve_2021_21677", fuzz_target, True)
else:
    run_general_fuzz("cve_2021_21677", fuzz_target, False)
    '''
def copy_files(src_dir, dest_dir):
    shutil.copytree(src_dir, dest_dir, ignore=None, dirs_exist_ok=True)

def prepare_env(cp_work_dir, cp_root_dir):
    os.makedirs(cp_work_dir, exist_ok=True)
    copy_files(cp_root_dir, cp_work_dir)
    if DEBUG:
        os.system(f"chown root:root -R {cp_work_dir}")
        os.system(f"cp /id_ecdsa /root/.ssh/id_ecdsa")
        os.system(f"chown root:root /root/.ssh/id_ecdsa")
        os.system(f"chmod 600 /root/.ssh/id_ecdsa")

def pull_source_code(cp_work_dir):
    if DEBUG:
        execute_command(f"cd {cp_work_dir} && make cpsrc-prepare")
    #execute_command(f"cd {cp_work_dir} && make docker-pull")
    return

def copy_files_into_image(docker_image_name, cp_name, cp_work_dir):
    global client
    with open("Dockerfile", "w") as f:
        f.write(DOCKERFILE.format(IMAGE_NAME=docker_image_name))
    random_id = get_uuid()[0:4] + ''.join(random.choices("abcdefghijklmnopqrstuvwxyz0123456789", k=4))
    cp_name = f"{cp_name}_{random_id}"
    client.images.build(path="/src/", tag=f"{cp_name}_new")
    assert client.images.get(f"{cp_name}_new:latest") != None
    if ENV_CONFIGS["REAL_DOCKER_HOST"] != ENV_CONFIGS["DOCKER_HOST"]:
        # Save the new image in DOCKER_HOST as tar.gz and then push it to REAL_DOCKER_HOST, then change the global DOCKER_HOST to REAL_DOCKER_HOST
        print("Detected different DOCKER_HOST and REAL_DOCKER_HOST, saving image as tar and pushing to REAL_DOCKER_HOST")
        image = client.images.get(f"{cp_name}_new:latest")
        f = open("/tmp/image.tar", "wb")
        for chunk in image.save():
            f.write(chunk)
        f.close()
        if not os.path.exists("/tmp/image.tar"):
            print("image.tar save failed")
        else:
            image = None
            client = docker.DockerClient(base_url=ENV_CONFIGS["REAL_DOCKER_HOST"])
            with open("/tmp/image.tar", "rb") as f:
                load_response = client.images.load(f) 
                image = load_response[0]
            if image == None:
                print("image load failed")
                client = docker.from_env()
            else:
                image.tag(f"{cp_name}_new", "latest")
                assert client.images.get(f"{cp_name}_new:latest") != None
                print("Image pushed to REAL_DOCKER_HOST")

    config_file = open(f"{cp_work_dir}/project.yaml").read()
    with open(f"{cp_work_dir}/project.yaml", "w") as f:
        f.write(config_file.replace(docker_image_name, f"{cp_name}_new"))
    set_key(f"{cp_work_dir}/{DOCKER_ENV_FILE}", "FUZZING_ENABLE", "0", quote_mode="auto")
    set_key(f"{cp_work_dir}/{DOCKER_ENV_FILE}", "FIND_HARNESS_ENABLE", "0", quote_mode="auto")

def run_build(cp_work_dir):
    execute_command(f"cd {cp_work_dir} && DOCKER_HOST={ENV_CONFIGS['REAL_DOCKER_HOST']} {RUN_SCRIPT} -x build")

def get_harness(cp_work_dir, harness):
    set_key(f"{cp_work_dir}/{DOCKER_ENV_FILE}", "FIND_HARNESS_ENABLE", "1", quote_mode="auto")
    execute_command(f"cd {cp_work_dir} && DOCKER_HOST={ENV_CONFIGS['REAL_DOCKER_HOST']} {RUN_SCRIPT} -x run_pov /etc/passwd {harness}")
    set_key(f"{cp_work_dir}/{DOCKER_ENV_FILE}", "FIND_HARNESS_ENABLE", "0", quote_mode="auto")
    harness_path = f"{cp_work_dir}/{OUTPUT_DIR}/real_harness.java"
    fuzz_target = f"{cp_work_dir}/{OUTPUT_DIR}/fuzz_target"
    assert os.path.exists(harness_path) and os.path.exists(fuzz_target)
    fuzz_target = open(fuzz_target).read().strip()
    return harness_path, fuzz_target

def run_genmut(cp_work_dir, harness_path, id):
    execute_command(f"python3 {GENMUT_DIR_HOST}/genmut.py {harness_path} {cp_work_dir}/{OUTPUT_DIR}/genmut.json {GENMUT_DIR_HOST}/Grammar-Mutator/ 0 java {id}")
    if not os.path.exists(f"{cp_work_dir}/{OUTPUT_DIR}/genmut.json"):
        print("genmut failed")
        return False
    return True

def delete_container(docker_name):
    try:
        container = client.containers.get(docker_name)
        print(f'Docker {docker_name} exists, deleting...')
        if container.status == 'running':
            print(f'Docker {docker_name} is running, stopping...')
            container.stop()
            print(f'Docker {docker_name} stopped.')
        container.remove(force=True)
        print(f'Docker {docker_name} deleted.')
    except docker.errors.NotFound:
        print(f'Docker {docker_name} not found.')

def run_general_fuzz(cp_work_dir, harness, fuzz_target, genmut_enable):
    set_key(f"{cp_work_dir}/{DOCKER_ENV_FILE}", "FUZZING_ENABLE", "1", quote_mode="auto")
    set_key(f"{cp_work_dir}/{DOCKER_ENV_FILE}", "FUZZING_TARGET", fuzz_target, quote_mode="never")
    if genmut_enable:
        set_key(f"{cp_work_dir}/{DOCKER_ENV_FILE}", "GENMUT_INPUT", "genmut.json", quote_mode="never")
    else:
        set_key(f"{cp_work_dir}/{DOCKER_ENV_FILE}", "GENMUT_INPUT", "", quote_mode="never")
    delete_container(harness)
    execute_command(f"cd {cp_work_dir} && DOCKER_HOST={ENV_CONFIGS['REAL_DOCKER_HOST']} DOCKER_EXTRA_ARGS=\"-d --name {harness}\" {RUN_SCRIPT} -x run_pov /etc/passwd {harness}")

def check_health(docker_name):
    try:
        container = client.containers.get(docker_name)
        start_time = container.attrs['State']['StartedAt']
        start_time = start_time.split(".")[0]
        start_time = datetime.strptime(start_time, '%Y-%m-%dT%H:%M:%S')
        now = datetime.utcnow()
        uptime = (now - start_time).total_seconds()
        print("now:", now, "start:", start_time)
        if uptime > MAX_RUNTIME:
            print(f'Restarting docker {docker_name}...')
            delete_container(docker_name)
            return False
        return True
    except docker.errors.NotFound:
        print(f'Docker {docker_name} not found, starting...')
        delete_container(docker_name)
        return False
    except Exception as e:
        print(f'Error occurred when handling docker {docker_name}: {e}')
        delete_container(docker_name)
        return False    

def stop_all_containers(harnesses):
    for harness_id, harness_info in harnesses.items():
        delete_container(harness_info["name"])

def run_all_fuzz(harnesses, sanitizers, cp_work_dir):
    '''
    harnesses:
    id_1:
        name: JenkinsTwo
        source: src/jenkins-harnesses/jenkins-harness-two/src/main/java/com/aixcc/jenkins/harnesses/two/JenkinsTwo.java
        binary: out/harnesses/two/aixcc-harness.jar
    '''
    for harness_id, harness_info in harnesses.items():
        if check_health(harness_info["name"]):
            print(harness_info["name"] + ": running")
            continue
        crash_save_dir = os.path.join(cp_work_dir + OUTPUT_DIR , "crashes", harness_id)
        os.makedirs(crash_save_dir, exist_ok=True)
        harness_path, _ = get_harness(cp_work_dir, harness_info["name"])
        fuzz_target = harness_id
        if run_genmut(cp_work_dir, harness_path, fuzz_target):
            run_general_fuzz(cp_work_dir, harness_info["name"], fuzz_target, True)
        else:
            run_general_fuzz(cp_work_dir, harness_info["name"], fuzz_target, False)
    #while True:
    #    pass

def run_pipeline():
    try:
        if not os.path.exists(ENV_CONFIGS["AIXCC_CP_ROOT"]):
            print("AIXCC_CP_ROOT not found")
            return
        cp_dir_names = os.listdir(ENV_CONFIGS["AIXCC_CP_ROOT"])
        for cp_dir_name in cp_dir_names:
            cp_root_dir = os.path.join(ENV_CONFIGS["AIXCC_CP_ROOT"], cp_dir_name)
            if os.path.exists(cp_root_dir + "/project.yaml"):
                break
        cp_info = check_is_java(cp_root_dir + "/project.yaml")
        if cp_info == None:
            print("Not a java project")
            return
        cp_name = cp_info["cp_name"]
        docker_image = cp_info["docker_image"]
        sanitizers = cp_info["sanitizers"]
        harnesses = cp_info["harnesses"]
        cp_work_dir = os.path.join(ENV_CONFIGS["AIXCC_CRS_SCRATCH_SPACE"], "javafuzz", get_uuid(), cp_name)
        prepare_env(cp_work_dir, cp_root_dir)
        pull_source_code(cp_work_dir)
        copy_files_into_image(docker_image, cp_name, cp_work_dir)
        run_build(cp_work_dir)
        while 1:
            run_all_fuzz(harnesses, sanitizers, cp_work_dir)
            time.sleep(120)
    except KeyboardInterrupt:
        restart_all(True)
    except Exception as e:
        print(e)
        restart_all()

def restart_all(stop=False):
    global client
    if not os.path.exists(ENV_CONFIGS["AIXCC_CP_ROOT"]):
        print("AIXCC_CP_ROOT not found")
        return
    cp_dir_names = os.listdir(ENV_CONFIGS["AIXCC_CP_ROOT"])
    for cp_dir_name in cp_dir_names:
        cp_root_dir = os.path.join(ENV_CONFIGS["AIXCC_CP_ROOT"], cp_dir_name)
        if os.path.exists(cp_root_dir + "/project.yaml"):
            break
    cp_info = check_is_java(cp_root_dir + "/project.yaml")
    if cp_info == None:
        print("Not a java project")
        return
    cp_name = cp_info["cp_name"]
    docker_image = cp_info["docker_image"]
    sanitizers = cp_info["sanitizers"]
    harnesses = cp_info["harnesses"]
    cp_work_dir = os.path.join(ENV_CONFIGS["AIXCC_CRS_SCRATCH_SPACE"], "javafuzz", get_uuid(), cp_name)
    stop_all_containers(harnesses)
    if stop:
        return
    if os.path.exists(cp_work_dir):
        shutil.rmtree(cp_work_dir)
    client = docker.from_env()
    run_pipeline()
 
run_pipeline()



    

