## Build image
FROM golang:1.22 AS build
WORKDIR /app
COPY app .
RUN make

FROM ubuntu:18.04 AS prebuilder
RUN apt-get update && export DEBIAN_FRONTEND=noninteractive \
    && apt-get -y install --no-install-recommends apt-transport-https binutils-dev build-essential cmake curl dialog gettext git gnupg gnupg2 libblocksruntime-dev libbz2-dev libcurl4-openssl-dev libedit-dev libffi-dev libgcc1 libgdbm-dev liblttng-ust0 liblzma-dev libncurses5-dev libpcre2-dev libprotobuf-c-dev libreadline-dev libsqlite3-dev libssl-dev libunwind-dev libxml2-dev libxmlsec1-dev libz-dev locales lsb-release lsof ncdu ninja-build pkg-config python python3 python3-doc python3-pip python3-tk python3-venv software-properties-common strace tk-dev unzip wget zip && apt-get clean && rm -rf /var/lib/{apt,dpkg,cache,log}
# Build BandFuzz
COPY --from=golang:1.22 /usr/local/go /usr/local/go
ENV PATH="/usr/local/go/bin:${PATH}"
COPY BANDFUZZplusplus /BANDFUZZplusplus
RUN cd /BANDFUZZplusplus && make build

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
COPY --from=build /app/bin /app/bin
COPY --from=prebuilder /BANDFUZZplusplus /BANDFUZZplusplus

ENTRYPOINT ["/app/bin/badass"]

