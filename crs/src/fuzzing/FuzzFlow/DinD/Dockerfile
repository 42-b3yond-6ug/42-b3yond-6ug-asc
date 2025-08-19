FROM docker:24-dind

ENV DOCKER_TLS_CERTDIR=""

CMD ["dockerd", "-H", "tcp://0.0.0.0:2375", "--tls=false", "--storage-driver=overlay2"]