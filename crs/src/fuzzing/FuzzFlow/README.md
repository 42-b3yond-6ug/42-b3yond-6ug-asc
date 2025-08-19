# FuzzFlow

BugBuster userspace fuzzing pipeline. FuzzFlow is a comprehensive fuzzing pipeline designed for the AIxCC competition. It consists of four main components that work together to create an efficient and effective fuzzing process.

## Workflow

1. BigBoss initiates the fuzzing pipeline and coordinates the components.
2. SeedGen generates initial seeds for fuzzing.
3. Crafter prepares the environment, builds harnesses, and reports readiness to BigBoss.
4. Fuzzer installs necessary tools, locates binaries, and starts the fuzzing process using BandFuzz.
5. BigBoss continuously monitors the progress and updates the database with task statuses.

## Schedule

BandFuzz can schedule among different fuzzers on the same task. However, we have multiple tasks at the same time, so we need a schedule policy.

### Tasks

- General Fuzzing for each harnesses
- Selective Fuzzing with slicing for each commits, and it has both `slice` and `verbose` version.


## Components

### BigBoss

BigBoss is the central scheduling component of FuzzLoop. Its primary responsibilities include:

- Coordinating and scheduling tasks for other components
- Reporting the status of each task to the database
- Monitoring the overall progress of the fuzzing pipeline

### SeedGen

SeedGen is responsible for generating seeds for the fuzzing process. The specific details of seed generation are not covered in this documentation.

### Crafter

Crafter is a crucial component that prepares the environment for fuzzing and builds the necessary harnesses. Its workflow includes:

1. Determining the OS version
2. Installing clang-16 and the fuzzer wrapper
3. Using the wrapper to build the harness
4. Checking for harness availability and reporting available harnesses

At the end of the Crafter process, BigBoss will have information about which fuzzing version is ready to run for each harness.

Preloads:

- LLVM 16
- LLVM passes
- Compiler wrapper

Steps:

1. Identify the operating system version
2. Install clang-16 and the fuzzer wrapper
3. Build the harness using the wrapper
4. Verify harness availability
5. Report available harnesses to BigBoss

### BandFuzz

The Fuzzer component is responsible for installing and running various fuzzing tools. It includes installation scripts for different fuzzers and manages the fuzzing process.

Preloads:

- BandFuzz
- Fuzzers

Steps:

1. Locate available binary version for each fuzzer
2. Call the correct fuzzer installation scripts for each available version
3. Start BandFuzz to run the fuzzing task

### Director

The direct fuzzing component is responsible for launching libFuzzer instances for directed fuzzing with static analyis's slicing result.