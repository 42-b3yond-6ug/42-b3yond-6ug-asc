## Build image
FROM golang:1.22 AS build
WORKDIR /app
COPY . .
RUN make

## Runtime image
FROM ubuntu:22.04 AS runtime

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get -y install curl wget rsync && apt-get clean && rm -rf /var/lib/{apt,dpkg,cache,log}

WORKDIR /app
COPY --from=build /app/bin /app/bin
ENTRYPOINT ["/app/bin/bigboss"]
