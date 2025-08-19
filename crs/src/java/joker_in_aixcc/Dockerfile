
FROM ubuntu:22.04

LABEL org.opencontainers.image.source="https://github.com/aixcc-sc/asc-crs-42-b3yond-6ug"
LABEL org.opencontainers.image.description="CRS"
LABEL org.opencontainers.image.licenses="MIT"

RUN chmod 1777 /tmp

RUN apt-get update && apt-get -y install curl jq git wget rsync vim git-lfs python3 python3-pip openjdk-17-jdk unzip uuid-runtime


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
        docker-buildx-plugin;

#pip install
RUN pip3 install python-dotenv openai

#we need a sudo even though we are root
COPY sudo /bin/sudo
RUN chmod +x /bin/sudo

#copy ssh key
RUN mkdir -p /root/.ssh/

#copy pipeline tools
COPY src /src/

WORKDIR /src

RUN pip3 install -r requirements.txt

RUN chmod +x run.sh 
ENTRYPOINT ["./run.sh"]
CMD ["./run.sh"]