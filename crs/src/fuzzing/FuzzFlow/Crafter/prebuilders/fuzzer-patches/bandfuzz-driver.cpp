#include <cassert>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <unistd.h>
#include <vector>

// libFuzzer interface.
extern "C" {
int LLVMFuzzerTestOneInput(const uint8_t* Data, size_t Size);
__attribute__((weak)) int LLVMFuzzerInitialize(int* argc, char*** argv);

// AFL interface. This must be a weak symbol because the driver may run without AFL runtime.
__attribute__((weak)) int __afl_persistent_loop(unsigned int);
__attribute__((weak)) void __afl_manual_init(void);
}

// include AFL signal markers
bool is_AFL_mode = false;
static volatile char PERSISTENT_MARK[] = "##SIG_AFL_PERSISTENT##";
static volatile char FORKSRV_MARK[] = "##SIG_AFL_FORKSRV##";
static const size_t kMaxAflInputSize = 1 << 20;
static std::vector<uint8_t> AflInputBuf(kMaxAflInputSize);

// Execute any files provided as parameters.
static int ExecuteFilesOneByOne(int argc, char** argv)
{
    for (int i = 1; i < argc; ++i) {
        std::ifstream in(argv[i], std::ios::binary | std::ios::ate);
        if (!in) {
            std::cerr << "Failed to open file " << argv[i] << std::endl;
            continue;
        }
        size_t length = in.tellg();
        in.seekg(0, std::ios::beg);
        std::cout << "[BANDFUZZ_DRIVER] Reading " << length << " bytes from " << argv[i] << std::endl;

        std::vector<uint8_t> bytes(length);
        if (!in.read(reinterpret_cast<char*>(bytes.data()), length)) {
            std::cerr << "[BANDFUZZ_DRIVER] Failed to read file " << argv[i] << std::endl;
            continue;
        }

        LLVMFuzzerTestOneInput(bytes.data(), bytes.size());
        std::cout << "[BANDFUZZ_DRIVER] Execution successful" << std::endl;
    }
    return 0;
}

int main(int argc, char** argv)
{
    if (LLVMFuzzerInitialize) {
        LLVMFuzzerInitialize(&argc, &argv);
    }

    if (__afl_manual_init) {
        is_AFL_mode = true;
        __afl_manual_init();
    }

    if (!is_AFL_mode) {
        return ExecuteFilesOneByOne(argc, argv);
    }

    // This is the main loop for AFL.
    int N = 1000;
    if (argc == 2 && argv[1][0] == '-') {
        N = std::stoi(argv[1] + 1);
    }

    uint8_t dummy_input[1] = { 0 };
    LLVMFuzzerTestOneInput(dummy_input, 1);

    while (__afl_persistent_loop(N)) {
        ssize_t n_read = read(0, AflInputBuf.data(), kMaxAflInputSize);
        if (n_read > 0) {
            LLVMFuzzerTestOneInput(AflInputBuf.data(), n_read);
        }
    }
}