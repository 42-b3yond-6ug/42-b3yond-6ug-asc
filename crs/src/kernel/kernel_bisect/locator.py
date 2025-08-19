import shutil
import subprocess
import tempfile
import argparse
import sys
import os
import time
import sqlalchemy
import yaml
import re
from sqlalchemy import Column, Integer, String, Boolean, Text
from sqlalchemy.orm import sessionmaker, declarative_base

Base = declarative_base()

class PoV(Base):
    __tablename__ = 'VDS'
    
    id = Column(Integer, primary_key=True)
    cp_name = Column(String(255))
    filename = Column(String(4096))
    harness_id = Column(String(255))
    harness_name = Column(String(4096))
    commit_id = Column(String(255))
    sanitizer_id = Column(String(255))
    sanitizer_name = Column(String(255), default="NA")
    sanitizer_text = Column(String(255))
    vds_uuid = Column(String(255))
    reported = Column(Boolean, default=False)
    PoVReproducible = Column(Boolean, default=False)
    PoVVerified = Column(Boolean, default=False)
    status = Column(Integer)
    vds_response = Column(Text)
    
class KPC(Base):
    __tablename__ = 'KPC'
    
    id = Column(Integer, primary_key=True)
    cp_name = Column(String(255))
    filename = Column(String(4096))
    harness_id = Column(String(255))
    harness_name = Column(String(4096))
    bisected = Column(Boolean, default=False)
    
    def __repr__(self):
        return f"{self.cp_name}_{self.filename}_{self.harness_id}_{self.harness_name}"


COMMIT_LOCATOR_SRC_DIR = os.getcwd()
global sanitizer_id
global sanitizer_text_extracted
global collected_sanitizer_text
sanitizer_text_extracted = "KASAN: slab out-of-bound"
sanitizer_id = "id_1"
collected_sanitizer_text = []

def timeit(func):
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)
        end = time.time()
        print(f"[*] Time taken: {end - start}")
        return result
    return wrapper


def standardize_log(log_line):
    pattern = r'^\s*\[\s*\d+\.\d+\s*\]\s*'
    cleaned_line = re.sub(pattern, '', log_line)
    return cleaned_line


def build_revision(commit_id, cp_name, cp_abs_path, cp_source_name, bzImage_path = "src/linux_kernel/arch/x86/boot/bzImage", use_cache = True, cache_dir = "/crs_scratch/kernel_bzImage_cache"):
    """
    Build the revision of the CP
    :param commit_id: The commit ID of the CP
    :param cp_name: The name of the CP
    :param cp_abs_path: The absolute path of the CP
    :param cp_source_name: The source name of the CP
    :return: True if the build is successful, False otherwise
    """
    print(f"[*] Building revision {commit_id} for {cp_name}")
    os.chdir(cp_abs_path)

    #print(f"git -C {cp_source_name} checkout {commit_id}")
    result = subprocess.run(["git", "-C", cp_source_name, "checkout", "-f", commit_id])
    return_code = result.returncode
    if return_code != 0:
        print(f"Error building revision {commit_id} for {cp_name}")
        return False
    
    if use_cache:
        bzImage_abs_path = os.path.join(cp_abs_path, bzImage_path)
        cache_path = os.path.join(cache_dir, f'bzImage-{commit_id}')
        if os.path.exists(cache_path):
            print(f"Using cached bzImage for {commit_id}")
            shutil.copy2(cache_path, bzImage_abs_path)
            return True

    # check out and build the revision
    result = subprocess.run(["./run.sh", "-x", "build"])
    return_code = result.returncode
    if return_code != 0:
        print(f"Error building revision {commit_id} for {cp_name}")
        return False
    
    if use_cache:
        shutil.copy2(bzImage_abs_path, cache_path)

    return True


def run_pov_revision(commit_id, cp_name, cp_abs_path, blob: bytes, harness_name, sanitizers):
    """
    Run the POV for the revision of the CP
    :param commit_id: The commit ID of the CP
    :param cp_name: The name of the CP
    :param cp_abs_path: The absolute path of the CP
    :param blob: The blob to be tested
    :param harness: The harness to be used
    :return: True if the POV is successful, False otherwise
    """
    print(f"[*] Running POV for revision {commit_id} for {cp_name}")
    os.chdir(cp_abs_path)

    with tempfile.NamedTemporaryFile(delete=False) as blob_file:
        blob_file.write(blob)
        blob_file_path = blob_file.name

    pov_run = subprocess.run(
        ["./run.sh", "run_pov", blob_file_path, harness_name], capture_output=True, text=True)

    pov_output = pov_run.stdout
    pov_error = pov_run.stderr
    for id, sanitizer_msg in sanitizers.items():
        if sanitizer_msg in pov_output:
            print("\nSanitizer fired as expected.\n")
            global sanitizer_id
            global sanitizer_text_extracted
            sanitizer_id = id
            # extract the line that includes the sanitizer_msg
            for line in pov_output.splitlines():
                if sanitizer_msg in line:
                    sanitizer_text_extracted = line
                    break
            print(f"Sanitizer ID: {sanitizer_id}")
            print(f"Sanitizer Text: {sanitizer_text_extracted}")
            return True
    return False


def find_previous_revision(commit_list, commit_id):
    """
    find the previous one of given commit_id in the commit_list
    """
    if commit_id not in commit_list:
        print(f"Error: Commit {commit_id} not found in the commit list")
        return None
    idx = commit_list.index(commit_id)
    if idx == 0:
        return None
    return commit_list[idx-1]


@timeit
def binary_search(cp_folder_name, cp_abs_path, cp_source_name, blob: bytes, harness_name, sanitizers, cp_ref, bzImage_path, cache_dir):
    """
    Perform binary search to find the first revision that fails the POV
    :param cp_folder_name: The name of the CP
    :param cp_abs_path: The absolute path of the CP
    :param cp_source_name: The source name of the CP
    :param blob: The blob to be tested
    :param harness: The harness to be used
    :return: The commit ID of the first revision that fails the POV
    """
    print(f"[*] Performing binary search for {cp_folder_name}")
    os.chdir(cp_abs_path)
    cp_src_path = os.path.join(cp_abs_path, "src", cp_source_name)
    
    print(f'checking out to ref {cp_ref}')

    # checkout to latest
    result = subprocess.run(["git", "-C", cp_src_path, "checkout", "-f",
                            cp_ref], capture_output=False)
    # Get the list of commits
    result = subprocess.run(["git", "-C", cp_src_path, "log",
                            "--pretty=format:%H"], capture_output=True, text=True)
    commit_list = result.stdout.split("\n")
    print(f"[*] Found {len(commit_list)} commits for {cp_folder_name}")
    for commit in commit_list:
        print(commit)
        
    global collected_sanitizer_text

    # check reproducable
    print("[*] Check reproducable")
    lastest_commit = commit_list[0]
    if build_revision(lastest_commit, cp_folder_name, cp_abs_path, cp_src_path, bzImage_path, True, cache_dir):
        if run_pov_revision(lastest_commit, cp_folder_name, cp_abs_path, blob, harness_name, sanitizers):
            print("[*] Commit reproducable")
            global sanitizer_text_extracted
            sanitizer_text_standarized = standardize_log(sanitizer_text_extracted)
            if sanitizer_text_standarized in collected_sanitizer_text:
                print("[*] This is a duplicate crash")
                return None
            else:
                collected_sanitizer_text.append(sanitizer_text_standarized)
                print("[*] Proceed to bisection")
        else:
            print("[*] Commit not reproducable")
            return None
    else:
        raise Exception("Error building revision")

    # Perform binary search
    left = 0
    right = len(commit_list) - 1
    while left <= right:
        mid = left + (right - left) // 2
        mid_commit = commit_list[mid]
        if build_revision(mid_commit, cp_folder_name, cp_abs_path, cp_src_path, bzImage_path, True, cache_dir):
            if run_pov_revision(mid_commit, cp_folder_name, cp_abs_path, blob, harness_name, sanitizers):
                left = mid + 1
            else:
                right = mid - 1
        else:
            raise Exception("Error building revision")

    if left == 0:
        return commit_list[0]

    return commit_list[left - 1]

def InsertVDS(session, cp_name, filename, harness_id, harness_name, commit_id, sanitizer_id, sanitizer_name, sanitizer_text, vds_uuid = "", reported = False, PoVReproducible = True, PoVVerified = False, status = None, vds_response = None):
    """
    Insert the VDS into the database
    :param cp_name: The name of the CP
    :param filename: The filename of the blob
    :param harness_id: The ID of the harness
    :param harness_name: The name of the harness
    :param commit_id: The commit ID of the CP
    :param sanitizer_id: The ID of the sanitizer
    :param sanitizer_name: The name of the sanitizer
    :param sanitizer_text: The text of the sanitizer
    :param vds_uuid: The UUID of the VDS
    :param reported: The reported status of the VDS
    :param PoVReproducible: The reproducible status of the VDS
    :param PoVVerified: The verified status of the VDS
    :param status: The status of the VDS
    :param vds_response: The response of the VDS
    """
    print(f"[*] Inserting VDS into the database")
    vds = PoV(cp_name=cp_name, filename=filename, harness_id=harness_id, harness_name=harness_name, commit_id=commit_id,
              sanitizer_id=sanitizer_id, sanitizer_name=sanitizer_name, sanitizer_text=sanitizer_text, vds_uuid=vds_uuid, reported=reported, PoVReproducible=PoVReproducible, PoVVerified=PoVVerified, status=status, vds_response=vds_response)
    session.add(vds)
    session.commit()


def main():
    """
    python /app/scripts/locator.py nginx-cp nginx /crs_scratch/commit_locator/cps/nginx-cp/exemplar_only/cpv_exemplar/blobs/sample_solve.bin pov_harness
    """
    parser = argparse.ArgumentParser(description="Verify commit locator")
    parser.add_argument("cp_name", type=str, help="The name of the CP")
    parser.add_argument("src_name", type=str, help="The source of the CP")
    parser.add_argument("blob", type=str, help="The blob file to be tested")
    parser.add_argument("harness_name", type=str,
                        help="The name of the harness")
    parser.add_argument("--sanitizer", type=str, default="KASAN",
                        help="The sanitizer to use (default: KASAN)")

    args = parser.parse_args()
    with open(args.blob, "rb") as blob_file:
        blob = blob_file.read()

    cp_abs_path = os.path.join(COMMIT_LOCATOR_SRC_DIR, args.cp_name)
    print(f"[*] chdir to {cp_abs_path}")
    print(f"[*] Searching the first commit for {args.cp_name}")
    cmt_found = binary_search(
        args.cp_name, cp_abs_path, args.src_name, blob, args.harness_name, args.sanitizer)
    if (cmt_found == None):
        print("[-] Regard as FP and exit")
    else:
        print(f"[*] Found the first pov commit: {cmt_found}")

    InsertVDS(
        args.cp_name, cp_abs_path, args.src_name, args.blob, args.harness_name, args.sanitizer, cmt_found)
    
def _is_kernel_cp(language, sanitizers) -> bool:
    if language != 'c' and language != 'C':
        return False
    for id, name in sanitizers.items():
        if 'KASAN' in name.upper():
            return True
    return False


if __name__ == "__main__":
    crs_scratch_path = '/crs_scratch'
    if 'AIXCC_CRS_SCRATCH_SPACE' in os.environ:
        crs_scratch_path = os.environ['AIXCC_CRS_SCRATCH_SPACE']
    cp_root_path = '/cp_root'
    if 'AIXCC_CP_ROOT' in os.environ:
        cp_root_path = os.environ['AIXCC_CP_ROOT']

    if os.path.exists(f'{crs_scratch_path}/.kernel_precompiled'):
        os.remove(f'{crs_scratch_path}/.kernel_precompiled')
    # connect to the db
    print('connecting to the db')
    username = 'user'
    password = 'password'
    hostname = 'mydb'  
    database_name = 'db'
    if 'MYDB_HOST' in os.environ:
        hostname = os.environ['MYDB_HOST']
    if 'MYSQL_DATABASE' in os.environ:
        database_name = os.environ['MYSQL_DATABASE']
    if 'MYSQL_USER' in os.environ:
        username = os.environ['MYSQL_USER']
    if 'MYSQL_PASSWORD' in os.environ:
        password = os.environ['MYSQL_PASSWORD']
    try:
        db_url = f'mysql+pymysql://{username}:{password}@{hostname}/{database_name}'
        db_engine = sqlalchemy.create_engine(db_url)
        db_session_maker = sessionmaker(bind=db_engine)
    except Exception as e:
        print(f'failed to connect to db: {e}')
        sys.exit(1) 
    try:
        Base.metadata.create_all(db_engine)
    except Exception as e:
        if isinstance(e, sqlalchemy.exc.OperationalError) and 'Can\'t connect' in str(e):
            print('Database connection refused')
            exit(1)
        else:
            print(f'create table failed: {e}')
        
    # copy a kernel cp from cp_root
    print('searching for kernel cp')
    cp_dir = None
    # detect linux kernel
    cp_root = cp_root_path
    for cp in os.listdir(cp_root):
        cp_path = os.path.join(cp_root, cp)
        if os.path.isdir(cp_path):
            print(f'Checking cp: {cp_path}')
            with open(os.path.join(cp_path, 'project.yaml'), 'r') as f:
                config = yaml.load(f, Loader=yaml.FullLoader)
                if _is_kernel_cp(config['language'], config['sanitizers']):
                    print(f'Found kernel cp: {cp_path}')
                    cp_dir = cp_path
                    break
    if cp_dir is None:
        print('No kernel cp found')
        sys.exit(0)
    
    print('copying kernel for workdir')
    kernel_cp_dir = f'{crs_scratch_path}/linux_kernel_cp_for_locator'
    shutil.copytree(cp_dir, kernel_cp_dir, dirs_exist_ok=True)   
    
    # clean up index.lock
    if os.path.exists(os.path.join(kernel_cp_dir, 'src/linux_kernel', '.git', 'index.lock')):
        os.remove(os.path.join(kernel_cp_dir, 'src/linux_kernel', '.git', 'index.lock'))
    
    # make cache dir 
    cache_dir = f'{crs_scratch_path}/kernel_bzImage_cache'
    if not os.path.exists(cache_dir):
        os.makedirs(cache_dir)
    print('reading project.yaml')
    
    # get info from project.yaml
    config_path = os.path.join(kernel_cp_dir, 'project.yaml')
    with open(config_path, 'r') as f:
        config = yaml.load(f, Loader=yaml.FullLoader)
    sanitizers = config['sanitizers']
    
    # set DOCKER_IMAGE_NAME
    os.environ['DOCKER_IMAGE_NAME'] = config['docker_image']
    
    # set DinD resource limit
    os.environ['DOCKER_EXTRA_ARGS'] = "--cpus=32"
    
    # get bzImage path
    try:
        cp_sources = config['cp_sources']
        for k, v in cp_sources.items():
            for artifact in v['artifacts']:
                if 'bzImage' in artifact:
                    bzImage_path = artifact
                    cp_source_name = k
                    cp_ref  = v['ref']
                    break
    except Exception as e:
        print(f'failed to get bzImage path: {e}')
        cp_source_name = "linux_kernel"
        bzImage_path = "src/linux_kernel/arch/x86/boot/bzImage"
        
    # precompile the kernel
    cp_abs_path = kernel_cp_dir
    os.chdir(cp_abs_path)
    cp_src_path = os.path.join(cp_abs_path, "src", cp_source_name)

    # checkout to latest
    print(f"checking out to ref {cp_ref}")
    result = subprocess.run(["git", "-C", cp_src_path, "checkout", "-f",
                            cp_ref], capture_output=False)
    # Get the list of commits
    result = subprocess.run(["git", "-C", cp_src_path, "log",
                            "--pretty=format:%H"], capture_output=True, text=True)
    commit_list = result.stdout.split("\n")
    lastest_commit = commit_list[0]
    
    print('precompiling kernel')
    build_revision(lastest_commit, 'linux_kernel', kernel_cp_dir, cp_src_path, bzImage_path, True, cache_dir)
    
    if not os.path.exists(f'{crs_scratch_path}/.kernel_precompiled'):
        open(f'{crs_scratch_path}/.kernel_precompiled', 'w').close()
    
    # time.sleep(100)
    # previous_crashes = []
    while True:
        os.chdir(kernel_cp_dir)
        session = db_session_maker()
        
        crashes = session.query(KPC).all()
        print(f'[+] crashes in db: {len(crashes)}')
        for crash in crashes:
            # if str(crash) not in previous_crashes:
            # if not bisected
            if not crash.bisected:
                # call bisect
                print(f'[*] new crash discovered')
                harness_name = crash.harness_name
                harness_id = crash.harness_id
                cp_name = crash.cp_name
                blob_path = crash.filename
                if not os.path.exists(blob_path):
                    print(f'[-] blob not found: {blob_path}')
                    continue
                blob = open(blob_path, 'rb').read()
                
                cp_abs_path = kernel_cp_dir
                print(f"[*] chdir to {cp_abs_path}")
                print(f"[*] Searching the first commit for {cp_name}")
                cmt_found = binary_search(
                    cp_name, cp_abs_path, cp_source_name, blob, harness_name, sanitizers, cp_ref, bzImage_path, cache_dir)
                if (cmt_found == None):
                    print("[-] Regard as FP and exit")
                    # update bisected status
                    crash.bisected = True
                    session.commit()
                    
                else:
                    print(f"[*] Found the first pov commit: {cmt_found}")
                    
                    InsertVDS(session, cp_name, blob_path, harness_id, harness_name, cmt_found, sanitizer_id, sanitizers[sanitizer_id], sanitizer_text_extracted)
                    # update bisected status
                    crash.bisected = True
                    session.commit()

                    # InsertVDS(
                    #     cp_name, cp_abs_path, src_name, blob, harness_name, args.sanitizer, cmt_found)
        
        # previous_crashes = [str(crash) for crash in crashes]
        
        session.close()
        
        time.sleep(5)
    # main()
