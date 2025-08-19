# kernel_fuzz_pipeline
Pipeline for AIxCC Kernel Fuzzing


# Docker Usage

```shell
$ docker build -t kernel-fuzzer-base .
# to be safe, use the following two commands:
#   docker pull ubuntu:22.04
#   docker build --no-cache -t kernel-fuzzer-base .
```

# Step 0: Prepare Syzkaller Information
**THIS SHOULD BE DONE OFFLINE**
- Input: -
- Output: protobuf for Syzkaller
- **TODO:**
  - Some syscall variants still failing to process (~200/4000)

# Step 0.5 for In-process Fuzzing: Harness Patching
- **TODO:**
  - Current solution is a bit ad-hoc (just based on regex & fixed `void harness()`), need a more smart way, AI?

# Step 1 Option 1: Static Harness Analysis
- Input: harness.c, syzkaller info (with commits info?)
- Output: fuzzinput.proto 
- Usage: 
  - See the README of `template_extract`
- **TODO:**
  - *Enhancement*: Data field combination, with syzkaller information matching 
  - *Enhancement*: Subsystem detection

# Step 1 Option 2: AI Harness Analysis
- **TODO:**
  - Improve prompts

# Step 2: LibAixccFuzzer Generation
- Input: fuzzinput.proto
- Output: A static library `libaixcc.a` for linking to the qemu fuzzer
- Usage: 
  - See the README of `libprotobuf-mutator`
- **TODO:**
  - 5% of the syzkaller types still cannot be correctly serialized

# Step 3 Option 1: Snapshot Fuzz
- Input: `libaixcc.a`
- Output: Fuzz result, including seeds and crash reports
- Usage:
  - See the README of `qemu`
  - Currently only support debug mode
  - Command: 
    - In one shell session:
    `python3 run.py linux_debug --kvm --verbose --kernel path/to/bzImage --harness path/to/linux_test_harness.c`

      You will get a message 
      `Temp Directory: /tmp/xxxxyyyy`
    - In another shell session:
    `export AIXCC_KERNEL_FUZZ_TMP=/tmp/xxxxyyyy`

      Then execute the fuzzer
      `CUSTOM_LIBFUZZER_PATH=path/to/libaixcc.a  cargo fuzz run fuzz_target_1`
      
- **TODO**:
  - Fix minor bugs (LLVM Fuzzer Crossover support)
  - *Enhancement:* Execution performance improvement

# Step 3 Option 2: In-process fuzzing
- **TODO**:
  - Test on more targets, to avoid compatibility issues
  - *Enhancement:* Improve the performance of seed storage & crash capture
  - *Enhancement:* Use prebuilt disk image
