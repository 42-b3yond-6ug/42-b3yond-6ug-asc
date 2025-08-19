#!/bin/bash

set -e
set -x

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  NOTE: Need to modify the generated Python code to correctly import the seedgen.proto file. Commented out the python-related lines so the files won't be overwritten accidentally.
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

# BigBoss <-> SeedGen
protoc -I=proto --go_out=. seedgen.proto
protoc -I=proto --go-grpc_out=. seedgen.proto
# python3 -m grpc_tools.protoc -I=proto --python_out=SeedGen/seedgen-server/seedgen --grpc_python_out=SeedGen/seedgen-server/seedgen seedgen.proto

# SeedGen <-> SeedGenInj
protoc -I=proto --go_out=. seedgeninj.proto
protoc -I=proto --go-grpc_out=. seedgeninj.proto
# python3 -m grpc_tools.protoc -I=proto --python_out=SeedGen/seedgen-server/service --grpc_python_out=SeedGen/seedgen-server/service seedgeninj.proto

# BigBoss <-> Crafter
protoc -I=proto --go_out=. --go_opt=Mcrafter.proto=BigBoss/internal/crafter crafter.proto
protoc -I=proto --go-grpc_out=. --go-grpc_opt=Mcrafter.proto=BigBoss/internal/crafter crafter.proto
protoc -I=proto --go_out=. --go_opt=Mcrafter.proto=Crafter/app/internal/pb crafter.proto
protoc -I=proto --go-grpc_out=. --go-grpc_opt=Mcrafter.proto=Crafter/app/internal/pb crafter.proto

# BigBoss <-> BadAss
protoc -I=proto --go_out=. --go_opt=Mbadass.proto=BigBoss/internal/badass badass.proto
protoc -I=proto --go-grpc_out=. --go-grpc_opt=Mbadass.proto=BigBoss/internal/badass badass.proto
protoc -I=proto --go_out=. --go_opt=Mbadass.proto=BadAss/app/internal/pb badass.proto
protoc -I=proto --go-grpc_out=. --go-grpc_opt=Mbadass.proto=BadAss/app/internal/pb badass.proto