FROM ubuntu:22.04

RUN apt update && apt install gcc gcc-multilib python3 python3-pip flex bison libelf-dev bc libssl-dev build-essential git -y

RUN pip3 install docker pyyaml sqlalchemy pymysql regex pika requests

COPY run.py /root/run.py

# for test
COPY sample_solve.bin /root/sample_solve.bin

CMD ["python3", "/root/run.py", "/crs_scratch/linux_kernel/"]