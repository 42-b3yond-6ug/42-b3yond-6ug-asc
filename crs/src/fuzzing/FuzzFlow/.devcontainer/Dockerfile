FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    musl-tools \
    protobuf-compiler \
    python3 \
    python3-pip \
    python3-venv \
    unzip \
    wget

# Install Rust
RUN curl https://sh.rustup.rs -sSf | bash -s -- -y
ENV PATH="/root/.cargo/bin:${PATH}"
RUN rustup target add x86_64-unknown-linux-musl

# Install Go
COPY --from=golang:1.22 /usr/local/go /usr/local/go
ENV GOPATH="/go"
ENV PATH="/go/bin:/usr/local/go/bin:${PATH}"

# Install Go protoc plugin
RUN go install google.golang.org/protobuf/cmd/protoc-gen-go@latest \
    && go install google.golang.org/grpc/cmd/protoc-gen-go-grpc@latest

# Install Python dependencies
RUN pip3 install grpcio grpcio-tools protobuf pyyaml docker grpcio-health-checking python-dotenv GitPython langchain langchain-core langchain-experimental langchain-community langchain-openai pika meson pandas openpyxl unidiff