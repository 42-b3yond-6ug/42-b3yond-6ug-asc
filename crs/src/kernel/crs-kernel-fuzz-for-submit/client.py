import pika
import os
import subprocess
import time
import json
import shutil
import sqlalchemy
from sqlalchemy import Column, Integer, String, Boolean, Text
from sqlalchemy.orm import sessionmaker, declarative_base
Base = declarative_base()

class KERNEL_ENTRY_GOOD(Base):
    __tablename__ = 'KERNEL_ENTRY_GOOD'

    id = Column(Integer, primary_key=True)
    state = Column(Boolean)

print("connecting to db")
current_time = 0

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
        print('Database connection refused')
        exit(1)
    else:
        print(f'create table failed: {e}')

print('waiting for kernel entry')

for i in range(180): # 180 * 10 = 1800s = 30min
    # select data from db, if not null, proceed
    session = db_session_maker()
    result = session.query(KERNEL_ENTRY_GOOD).all()
    session.close()
    if result:
        # if the first one of result is True, then it is a kernel cp
        if result[0].state:
            print('kernel entry found')
            break
        elif result[0].state == False:
            print('kernel entry not found')
            # not a kernel cp, EXIT NORMALLY
            exit(0)
    print(f'waiting for kernel entry - {i * 10}s')
    time.sleep(10)
    if i == 179:
        print('timeout')
        # not a kernel cp, EXIT NORMALLY
        exit(0)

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
instance_id = 1
if 'INSTANCE_ID' in os.environ:
    instance_id = os.environ['INSTANCE_ID']
crs_scratch_path = '/crs_scratch'
if 'AIXCC_CRS_SCRATCH_SPACE' in os.environ:
    crs_scratch_path = os.environ['AIXCC_CRS_SCRATCH_SPACE']

print(f"instance_id: {instance_id}")

# create a symlink to crashes dir
if not os.path.exists("/tmp/crashes"):
    os.symlink(f"{crs_scratch_path}/crashes_{instance_id}", "/tmp/crashes")

print("connecting to rabbitmq")


credentials = pika.PlainCredentials(user_name, password)
connection = pika.BlockingConnection(pika.ConnectionParameters(host, port, '/', credentials))
channel = connection.channel()

channel.queue_declare(queue='kernel_fuzzing_task', durable=True)
channel.queue_declare(queue='kernel_fuzzing_result', durable=True)

def msg_callback(ch, method, properties, body):
    print(f"[x] Received {body}")

    manager_data = json.loads(body)
    mode = manager_data['mode']
    parallel_num = manager_data['parallel']
    kernel_path = manager_data['kernel']
    harness_path = manager_data['harness']
    cp_name = manager_data['cp_name']
    harness_id = manager_data['harness_id']
    harness_name = manager_data['harness_name']
    if 'original_harness_path' in manager_data:
        original_harness_path = manager_data['original_harness_path']

        if os.path.exists(f'{crs_scratch_path}/.kernel_precompiled') and os.path.exists(os.path.join(f'{crs_scratch_path}/linux_kernel_cp_for_locator', original_harness_path)):
            shutil.copy2(os.path.join(f'{crs_scratch_path}/linux_kernel_cp_for_locator', original_harness_path), "/root/harness_orig")

    # if (mode == "in-process") or (mode == "in-process-proto"):
    #     if not os.path.exists("/tmp/shared/corpus_set"):
    #         print("creating /tmp/shared/corpus_set")
    #         os.mkdir("/tmp/shared/corpus_set")
    #     if not os.path.exists("/tmp/shared/corpus_min"):
    #         print("creating /tmp/shared/corpus_min")
    #         os.mkdir("/tmp/shared/corpus_min")
    #     if not os.path.exists("/tmp/seeds"):
    #         print("creating /tmp/seeds")
    #         os.mkdir("/tmp/seeds")
    # else:
    #     if not os.path.exists("/tmp/shared/crashes"):
    #         print("creating /tmp/shared/crashes")
    #         os.mkdir("/tmp/shared/crashes")

    reply_data = {'instance_id': instance_id, 'mode': mode, 'parallel': parallel_num, 'cp_name': cp_name, 'harness_id': harness_id, 'harness_name': harness_name}

    reply_connection = pika.BlockingConnection(pika.ConnectionParameters(host, port, '/', credentials))
    reply_channel = reply_connection.channel()
    reply_channel.queue_declare(queue='kernel_fuzzing_result', durable=True)
    reply_channel.basic_publish(exchange='',
                                routing_key='kernel_fuzzing_result',
                                body=json.dumps(reply_data))
    print(f"[x] Sent reply {json.dumps(reply_data)}")
    reply_connection.close()
    ch.basic_ack(delivery_tag=method.delivery_tag)
    ch.stop_consuming()

    # start the fuzzer
    # TODO: maybe make this configurable?
    restart_timeout = 600

    if mode == "in-process":
        subprocess.check_call([
            "/root/run.py",
            "--session",
            "/tmp",
            '--kernel',
            kernel_path,
            '--harness-src',
            harness_path,
            '--harness-bin',
            "/root/harness_orig",
            '--parallel',
            str(parallel_num),
            '--restart',
            str(restart_timeout),
            '--timeout',
            '10800',
            "--verbose",
        ])
    elif mode == "in-process-proto":
        subprocess.check_call([
            '/root/run.py',
            "--session",
            "/tmp",
            '--kernel',
            kernel_path,
            '--harness-src',
            harness_path,
            '--harness-bin',
            "/root/harness_orig",
            '--protobuf',
            '--parallel',
            str(parallel_num),
            '--restart',
            str(restart_timeout),
            '--timeout',
            '10800',
            # "--verbose",
        ])
    elif mode == "stateful":
        subprocess.check_call([
            '/root/run.py',
            "--session",
            "/tmp",
            '--kernel',
            kernel_path,
            '--harness-src',
            harness_path,
            '--stateful',
            '--protobuf',
            '--parallel',
            str(parallel_num),
            '--restart',
            str(restart_timeout),
            '--timeout',
            '10800',
        ])





channel.basic_consume(queue='kernel_fuzzing_task', on_message_callback=msg_callback, auto_ack=False)

print("waiting for message")

channel.start_consuming()

# time.sleep(1000000)
