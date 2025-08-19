FROM ubuntu:22.04
# COPY source.list /etc/apt/sources.list
RUN apt-get update && \
    apt install -y clang && \
    apt install -y llvm && apt-get -y install make && apt-get -y install cmake && apt-get install -y vim && apt-get -y install git && \
    git clone https://github.com/nlohmann/json.git && \
    cd json && \
    mkdir build && cd build && cmake ../ && make && make install

CMD [ "/bin/sh" ]