# FuzzFlow - Crafters

## Prebuilders (w/ Internet)

Prebuilders are scripts executed during the Docker image build process. They serve two main purposes:

1. Install all necessary dependencies for fuzzers and compilers.
2. Build binaries for specific Ubuntu versions.

For example, `prebuilders/jammy/llvm.sh` builds LLVM-16 for Ubuntu 22.04.

All prebuilders store their artifacts in the `/fuzzflow-prebuilt` directory. This folder will be accessible to CP containers through the crafter.

## Hooks (w/o Internet)

Hooks are scripts that run inside the CP container before the main build process. They perform two key tasks:

1. Load the corresponding artifacts from the `/fuzzflow-prebuilt` directory (shared between containers by the crafter).
2. Install the target software.

At the end of each hook, the original build command is executed using `exec $@`.

## Crafter

The crafter is a service that:

1. Communicates with BigBoss using GRPC.
2. Copies prebuilt artifacts from the Docker image to the shared folder.
3. Runs build scripts with the hooks to create artifacts.
4. Reports available harness binary versions for each fuzzer.

Note: Internet access is not available during the competition, so all dependencies must be included in the prebuilders.