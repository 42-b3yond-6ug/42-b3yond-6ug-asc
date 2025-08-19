FROM ubuntu:22.04

WORKDIR /root

# install dependencies
RUN apt-get update
RUN apt install -y gcc-11 cmake ninja-build clang llvm \
    wget curl git cpio flex bison bc \
    busybox-static libvirt-daemon-system libvirt-clients bridge-utils \
    zlib1g zlib1g-dev liblzma-dev libslirp0 libslirp-dev libglib2.0-0 libglib2.0-dev \
    libssl-dev libelf-dev nlohmann-json3-dev \
    python3-venv python3-pip python3-psutil

# python modules
RUN pip3 install python-dotenv pika lief sqlalchemy pymysql

# install cmake
RUN wget https://github.com/Kitware/CMake/releases/download/v3.29.3/cmake-3.29.3-linux-x86_64.sh
RUN chmod +x cmake-3.29.3-linux-x86_64.sh
RUN ./cmake-3.29.3-linux-x86_64.sh --skip-license --prefix=/usr/

# install rust
RUN curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- --default-toolchain nightly -y
ENV PATH="/root/.cargo/bin:${PATH}"
RUN cargo install cargo-fuzz

# misc tweaks
RUN git config --global --add safe.directory '*'

# add components
COPY libprotobuf-mutator /root/libprotobuf-mutator
COPY qemu /root/qemu
COPY template_extract /root/template_extract
COPY harness_enhancer /root/harness_enhancer

# build the tooling (ordering is important)
RUN cd /root/libprotobuf-mutator && \
    python3 link.py --output /root/libaixcc.a

RUN cd /root/qemu && \
    python3 eval.py build --release --libfuzzer /root/libaixcc.a

RUN cd /root/template_extract && make

# add scripts
COPY run.py /root/run.py
COPY client.py /root/client.py

# add image
# COPY jammy.img /root/jammy.img

# default entrypoint
CMD ["/bin/bash"]
