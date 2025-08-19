from lib.Watcher import watch_folder
from config import ENV_CONFIGS, INPUT_DIR, PROJECT_ENV_FILE, DOCKER_ENV_FILE, RUN_SH_FILE, DOCKERFILE, GENMUT_DIR, GENMUT_DIR_HOST, JAVAC_PLUGIN_DIR, OUTPUT_DIR
from utils.watchdog import check_is_java
from sqlalchemy import Boolean, ForeignKey, Text, create_engine, Column, Integer, String, ForeignKey, Index, Integer, String, JSON, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os
import time

DEBUG = os.environ.get("DEBUG", False)

def get_uuid():
    with open(".uuid") as f:
        return f.read().strip()

Base = declarative_base()
class FuzzResult(Base):

    __tablename__ = 'fuzz_result'
    id = Column(Integer, primary_key=True)
    cp_name = Column(String(255))
    harness_id = Column(String(255))
    path_to_crash = Column(String(255))
    sanitizer_report = Column(Text)


def get_db_conn_str():
    db_host = os.getenv('MYDB_HOST').replace('tcp://', '')
    db_user = 'user'
    db_pass = 'password'
    db_name = 'db'
    connection_string = f'mysql+pymysql://{db_user}:{db_pass}@{db_host}/{db_name}?charset=utf8mb4'
    return connection_string

session = None

def connect_db():
    try:
        global session
        engine = create_engine(get_db_conn_str(), echo=True)
        Session = sessionmaker(bind=engine)
        session = Session()
    except Exception as e:
        print(e)
        time.sleep(5)
        connect_db()
        
if DEBUG == False:
    connect_db()

def process_new_file(filename):
    global session
    print(filename)
    if 'crashes/' in filename and '/crash-' in filename:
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
        harnesses = cp_info["harnesses"]
        harness_id = filename.split("crashes/")[1].split("/crash-")[0]
        harness = harnesses[harness_id]
        new_vds = FuzzResult(
            cp_name = cp_info["cp_name"],
            harness_id = harness_id,
            path_to_crash = filename,
            sanitizer_report = ""
        )
        if DEBUG == False:
            try:
                session.add(new_vds)
                session.commit()
            except Exception as e:
                print(e)
                session.close()
                time.sleep(5)
                connect_db()
                process_new_file(filename)
        else:
            print(new_vds)
    else:
        return

def run():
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
        while not os.path.exists(cp_work_dir+"/out/crashes/"):
            time.sleep(2)

        print("watching: " + cp_work_dir+"/out/crashes/")
        watch_folder(cp_work_dir+"/out/crashes/", process_new_file)
    except Exception as e:
        print(e)
        run()

run()