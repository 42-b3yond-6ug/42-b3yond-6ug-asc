# This is just a sample Dockerfile
# Competitors: You MUST implement your own Dockerfile here so that your container/s can be built
# and published to your CRS repo

# Build Instruction:
# docker build --label "org.opencontainers.image.source=https://github.com/tbd-aixcc/asc-crs-42-b3yond-6ug"  --label "org.opencontainers.image.description=CRS"  --label "org.opencontainers.image.licenses=MIT" -t ghcr.io/tbd-aixcc/asc-crs-42-b3yond-6ug/crs:v0.0.3 -f crs/src/Dockerfile .



FROM ubuntu:24.04

WORKDIR /app

RUN chmod 1777 /tmp

RUN apt-get update && apt-get -y install curl jq git wget rsync universal-ctags clangd && apt-get clean && rm -rf /var/lib/{apt,dpkg,cache,log}

ARG YQ_VERSION=4.43.1
ARG YQ_BINARY=yq_linux_amd64
RUN wget -q https://github.com/mikefarah/yq/releases/download/v${YQ_VERSION}/${YQ_BINARY} -O /usr/bin/yq && \
    chmod +x /usr/bin/yq

# Install Docker for CP repo build and test
# hadolint ignore=DL3008,DL4001,DL4006,SC1091
RUN set -eux; \
    install -m 0755 -d /etc/apt/keyrings; \
    curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc; \
    chmod a+r /etc/apt/keyrings/docker.asc; \
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu \
        $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null; \
    DEBIAN_FRONTEND=noninteractive apt-get update; \
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        clang \
        clang-16 \
        containerd.io \
        docker-buildx-plugin \
        docker-ce \
        docker-ce-cli \
        g++ \
        gcc \
        golang \
        llvm \
        make \
        python3 \
        python3-pip \
        python3.12-venv \
        vim \
        xz-utils; \
    apt-get autoremove -y; \
    rm -rf /var/lib/apt/lists/*

RUN python3 -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

RUN pip install --upgrade pip && \
    pip install \
        clang==16.0.1 \
        docker \
        GitPython \
        ipdb \
        langchain==0.2.5 \
        langchain-community==0.2.5 \
        langchain-core==0.2.9 \
        langchain-experimental==0.0.61 \
        langchain-openai==0.1.8 \
        openai==1.35.1 \
        pymysql \
        python-dotenv \
        sqlalchemy \
        unidiff

COPY compiler /app/crs_scratch/patch/compiler
RUN cd /app/crs_scratch/patch/compiler && make

RUN cd /app/crs_scratch/patch/ && \
    git clone https://github.com/google/syzkaller.git && \
    cd syzkaller && \
    git checkout 34889ee3b09e7b4d381828377aa6173bfcc36cc7 && \
    git apply ../compiler/syzkaller.patch && \
    make && \
    make symbolize

COPY pagt /app/pagt
COPY test /app/test
COPY start.py /app/start.py
COPY run.sh /app/run.sh
