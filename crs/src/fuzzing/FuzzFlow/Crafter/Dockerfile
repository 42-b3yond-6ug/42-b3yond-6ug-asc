## Build image
FROM golang:1.22 AS build
WORKDIR /app
COPY app .
RUN make

## Prebuilders image
FROM ubuntu:18.04 AS prebuilder-bionic
RUN apt-get update && export DEBIAN_FRONTEND=noninteractive \
    && apt-get -y install --no-install-recommends apt-transport-https binutils-dev build-essential cmake curl dialog gettext git gnupg gnupg2 libblocksruntime-dev libbz2-dev libcurl4-openssl-dev libedit-dev libffi-dev libgcc1 libgdbm-dev liblttng-ust0 liblzma-dev libncurses5-dev libpcre2-dev libreadline-dev libsqlite3-dev libssl-dev libunwind-dev libxml2-dev libxmlsec1-dev libz-dev locales lsb-release lsof ncdu ninja-build pkg-config python3-doc python3-pip python3-tk python3-venv software-properties-common strace tk-dev unzip wget zip && apt-get clean && rm -rf /var/lib/{apt,dpkg,cache,log}

# Install libprotobuf-dev-c from deb, needed by afl++
COPY prebuilders/aux-debs/bionic /aux-debs
RUN /aux-debs/install.sh
# Build LLVM-16
COPY prebuilders/bionic/llvm.sh /prebuilder/llvm.sh
RUN /prebuilder/llvm.sh
# Build AFL++
COPY prebuilders/fuzzer-patches /fuzzer-patches
COPY prebuilders/bionic/aflpp.sh /prebuilder/aflpp.sh
RUN /prebuilder/aflpp.sh
# Build BandFuzz
COPY prebuilders/bionic/bandfuzz.sh /prebuilder/bandfuzz.sh
RUN /prebuilder/bandfuzz.sh
# Build AFL(Darwin)
COPY prebuilders/bionic/darwin.sh /prebuilder/darwin.sh
RUN /prebuilder/darwin.sh
# Build Honggfuzz
COPY prebuilders/bionic/honggfuzz.sh /prebuilder/honggfuzz.sh
RUN /prebuilder/honggfuzz.sh

FROM ubuntu:20.04 AS prebuilder-focal
RUN apt-get update && export DEBIAN_FRONTEND=noninteractive \
    && apt-get -y install --no-install-recommends apt-transport-https binutils-dev build-essential cmake curl dialog gettext git gnupg gnupg2 libblocksruntime-dev libbz2-dev libcurl4-openssl-dev libedit-dev libffi-dev libgcc1 libgdbm-dev liblttng-ust0 liblzma-dev libncurses5-dev libpcre2-dev libprotobuf-c-dev libreadline-dev libsqlite3-dev libssl-dev libunwind-dev libxml2-dev libxmlsec1-dev libz-dev locales lsb-release lsof ncdu ninja-build pkg-config python2 python3-doc python3-pip python3-tk python3-venv software-properties-common strace tk-dev unzip wget zip && apt-get clean && rm -rf /var/lib/{apt,dpkg,cache,log}
# Build LLVM-16
COPY prebuilders/focal/llvm.sh /prebuilder/llvm.sh
RUN /prebuilder/llvm.sh
# Build AFL++
COPY prebuilders/fuzzer-patches /fuzzer-patches
COPY prebuilders/focal/aflpp.sh /prebuilder/aflpp.sh
RUN /prebuilder/aflpp.sh
# Build BandFuzz
COPY prebuilders/focal/bandfuzz.sh /prebuilder/bandfuzz.sh
RUN /prebuilder/bandfuzz.sh
# Build AFL(Darwin)
COPY prebuilders/focal/darwin.sh /prebuilder/darwin.sh
RUN /prebuilder/darwin.sh
# Build Honggfuzz
COPY prebuilders/focal/honggfuzz.sh /prebuilder/honggfuzz.sh
RUN /prebuilder/honggfuzz.sh

FROM ubuntu:22.04 AS prebuilder-jammy
RUN apt-get update && export DEBIAN_FRONTEND=noninteractive \
    && apt-get -y install --no-install-recommends apt-transport-https binutils-dev build-essential cmake curl dialog gettext git gnupg gnupg2 libblocksruntime-dev libbz2-dev libcurl4-openssl-dev libedit-dev libffi-dev libgcc1 libgdbm-dev liblttng-ust1 liblzma-dev libncurses5-dev libpcre2-dev libprotobuf-c-dev libreadline-dev libsqlite3-dev libssl-dev libunwind-dev libxml2-dev libxmlsec1-dev libz-dev locales lsb-release lsof ncdu ninja-build pkg-config python2 python3-doc python3-pip python3-tk python3-venv software-properties-common strace tk-dev unzip wget zip && apt-get clean && rm -rf /var/lib/{apt,dpkg,cache,log}
# Build LLVM-16
COPY prebuilders/jammy/llvm.sh /prebuilder/llvm.sh
RUN /prebuilder/llvm.sh
# Build AFL++
COPY prebuilders/fuzzer-patches /fuzzer-patches
COPY prebuilders/jammy/aflpp.sh /prebuilder/aflpp.sh
RUN /prebuilder/aflpp.sh
# Build BandFuzz
COPY prebuilders/jammy/bandfuzz.sh /prebuilder/bandfuzz.sh
RUN /prebuilder/bandfuzz.sh
# Build AFL(Darwin)
COPY prebuilders/jammy/darwin.sh /prebuilder/darwin.sh
RUN /prebuilder/darwin.sh
# Build Honggfuzz
COPY prebuilders/jammy/honggfuzz.sh /prebuilder/honggfuzz.sh
RUN /prebuilder/honggfuzz.sh

FROM ubuntu:24.04 AS prebuilder-noble
RUN apt-get update && export DEBIAN_FRONTEND=noninteractive \
    && apt-get -y install --no-install-recommends apt-transport-https binutils-dev build-essential cmake curl dialog gettext git gnupg gnupg2 libblocksruntime-dev libbz2-dev libcurl4-openssl-dev libedit-dev libffi-dev libgcc1 libgdbm-dev liblttng-ust1 liblzma-dev libncurses5-dev libpcre2-dev libprotobuf-c-dev libreadline-dev libsqlite3-dev libssl-dev libunwind-dev libxml2-dev libxmlsec1-dev libz-dev locales lsb-release lsof ncdu ninja-build pkg-config python3-doc python3-pip python3-tk python3-venv software-properties-common strace tk-dev unzip wget zip && apt-get clean && rm -rf /var/lib/{apt,dpkg,cache,log}
# Build LLVM-16
COPY prebuilders/noble/llvm.sh /prebuilder/llvm.sh
RUN /prebuilder/llvm.sh
# Build AFL++
COPY prebuilders/fuzzer-patches /fuzzer-patches
COPY prebuilders/noble/aflpp.sh /prebuilder/aflpp.sh
RUN /prebuilder/aflpp.sh
# Build BandFuzz
COPY prebuilders/noble/bandfuzz.sh /prebuilder/bandfuzz.sh
RUN /prebuilder/bandfuzz.sh
# Build AFL(Darwin)
COPY prebuilders/noble/darwin.sh /prebuilder/darwin.sh
RUN /prebuilder/darwin.sh
# Build Honggfuzz
COPY prebuilders/noble/honggfuzz.sh /prebuilder/honggfuzz.sh
RUN /prebuilder/honggfuzz.sh


## ARGUS and BANDLD (musl, OS-independent)
FROM ubuntu:22.04 as wrapper-builder
RUN export DEBIAN_FRONTEND=noninteractive && \
    apt-get update && apt-get install -y curl build-essential git musl-tools && \
    apt-get clean && rm -rf /var/lib/apt/lists/*
RUN curl https://sh.rustup.rs -sSf | bash -s -- -y
ENV PATH="/root/.cargo/bin:${PATH}"
RUN rustup target add x86_64-unknown-linux-musl
RUN git clone https://github.com/whexy/Argus.git /Argus
RUN cd /Argus && cargo build --release --target x86_64-unknown-linux-musl
RUN git clone https://github.com/whexy/bandld.git /bandld
RUN cd /bandld && cargo build --release --target x86_64-unknown-linux-musl


## Runtime image
FROM ubuntu:22.04 AS runtime

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get -y install \
    7zip \
    autoconf \
    automake \
    autotools-dev \
    bash \
    binutils \
    bsdextrautils \
    build-essential \
    ca-certificates \
    curl \
    file \
    git \
    git-lfs \
    gnupg2 \
    gzip \
    jq \
    libcap2 \
    ltrace \
    make \
    openssl \
    patch \
    perl-base \
    python3 \
    python3-dev \
    python3-pip \
    python3-setuptools \
    python3-venv \
    python3-wheel \
    rsync \
    software-properties-common \
    strace \
    tar \
    tzdata \
    unzip \
    vim \
    wget \
    xz-utils \
    zip \
    && apt-get clean \
    && rm -rf /var/lib/{apt,dpkg,cache,log}

ARG YQ_VERSION=4.43.1
ARG YQ_BINARY=yq_linux_amd64
RUN wget -q https://github.com/mikefarah/yq/releases/download/v${YQ_VERSION}/${YQ_BINARY} -O /usr/bin/yq && \
    chmod +x /usr/bin/yq

# Enable Docker-from-Docker support
RUN set -eux; \
    install -m 0755 -d /etc/apt/keyrings; \
    curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc; \
    chmod a+r /etc/apt/keyrings/docker.asc; \
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu \
    $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null; \
    apt-get update; \
    apt-get install -y --no-install-recommends \
    containerd.io \
    docker-ce \
    docker-ce-cli \
    docker-buildx-plugin; \
    apt-get autoremove -y; \
    rm -rf /var/lib/apt/lists/*

RUN GRPC_HEALTH_PROBE_VERSION=v0.4.27 && \
    wget -qO/bin/grpc_health_probe https://github.com/grpc-ecosystem/grpc-health-probe/releases/download/${GRPC_HEALTH_PROBE_VERSION}/grpc_health_probe-linux-amd64 && \
    chmod +x /bin/grpc_health_probe

WORKDIR /app

COPY --from=prebuilder-bionic /fuzzflow-prebuilt/bionic /fuzzflow-prebuilt/bionic
COPY --from=prebuilder-focal /fuzzflow-prebuilt/focal /fuzzflow-prebuilt/focal
COPY --from=prebuilder-jammy /fuzzflow-prebuilt/jammy /fuzzflow-prebuilt/jammy
COPY --from=prebuilder-noble /fuzzflow-prebuilt/noble /fuzzflow-prebuilt/noble

COPY --from=wrapper-builder /Argus/target/x86_64-unknown-linux-musl/release/argus /fuzzflow-prebuilt/argus
COPY --from=wrapper-builder /bandld/target/x86_64-unknown-linux-musl/release/bandld /fuzzflow-prebuilt/bandld

COPY hooks /fuzzflow-prebuilt/hooks
COPY prebuilders/aux-debs /fuzzflow-prebuilt/debs

COPY --from=build /app/bin /app/bin
ENTRYPOINT ["/app/bin/crafter"]