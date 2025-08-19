# This is just a sample Dockerfile
# Competitors: You MUST implement your own Dockerfile here so that your container/s can be built
# and published to your CRS repo

# Build Instruction:
# docker build --label "org.opencontainers.image.source=https://github.com/tbd-aixcc/asc-crs-42-b3yond-6ug"  --label "org.opencontainers.image.description=CRS"  --label "org.opencontainers.image.licenses=MIT" -t ghcr.io/tbd-aixcc/asc-crs-42-b3yond-6ug/crs:v0.0.3 -f crs/src/Dockerfile .



FROM ubuntu:22.04

WORKDIR /app

RUN chmod 1777 /tmp

RUN apt-get update && apt-get -y install software-properties-common curl jq git wget rsync && add-apt-repository -y ppa:git-core/ppa && apt-get update && apt-get install git -y && apt-get clean && rm -rf /var/lib/{apt,dpkg,cache,log}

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
        containerd.io \
        docker-ce \
        docker-ce-cli \
        docker-buildx-plugin; \
    DEBIAN_FRONTEND=noninteractive apt-get install -y gdb wget build-essential python3 net-tools python3-pip python3.10-venv  git ; \
    apt-get autoremove -y; \
    rm -rf /var/lib/apt/lists/* ; \
    python3 -m venv /opt/venv

ENV PATH="/opt/venv/bin:$PATH"

# Copy your source code
COPY crs/src/run.sh .
COPY crs/src/admin/ ./admin
COPY crs/src/admin/requirements.txt .

RUN python3 -m pip install -r requirements.txt
# Run the command to start your CRS, this is just a placeholder
CMD ["./run.sh"]