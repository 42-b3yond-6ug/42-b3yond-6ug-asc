FROM ubuntu:22.04

ENV JAVA_HOME /usr/lib/jvm/java-15-openjdk-amd64

RUN sed -i 's@//.*archive.ubuntu.com@//mirrors.ustc.edu.cn@g' /etc/apt/sources.list && \
    sed -i 's/security.ubuntu.com/mirrors.ustc.edu.cn/g' /etc/apt/sources.list && \
    apt update && apt install -y maven python3 wget curl && \
    wget https://github.com/bazelbuild/bazelisk/releases/download/v1.19.0/bazelisk-linux-amd64 -O /usr/local/bin/bazel && \
    chmod a+x /usr/local/bin/bazel

RUN curl -L -O https://download.java.net/java/GA/jdk15.0.2/0d1cfde4252546c6931946de8db48ee2/7/GPL/openjdk-15.0.2_linux-x64_bin.tar.gz
RUN mkdir -p $JAVA_HOME
RUN tar -xz --strip-components=1 -f openjdk-15.0.2_linux-x64_bin.tar.gz --directory $JAVA_HOME
RUN rm -f openjdk-15.0.2_linux-x64_bin.tar.gz
RUN rm -rf $JAVA_HOME/jmods $JAVA_HOME/lib/src.zip

COPY . /build

WORKDIR /build

RUN ./build_jazzer.sh && ./build_harness.sh

RUN mkdir /work && \
    mv out/ /work/out && \
    mv data/ /work/data && \
    mv benchmark.py /work/benchmark.py && \
    rm -rf /build

WORKDIR /work

ENTRYPOINT [ "python3", "benchmark.py" ]
