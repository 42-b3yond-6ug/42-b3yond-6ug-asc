#define _GNU_SOURCE

#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/mount.h>
#include <sys/signalfd.h>
#include <sys/stat.h>
#include <unistd.h>
#ifdef AIXCC_DLSYM_MODE
#include <dlfcn.h>
#endif

void fail_aixcc_fuzz(const char *msg, ...) {
  int e = errno;
  va_list args;
  va_start(args, msg);
  vfprintf(stderr, msg, args);
  va_end(args);
  fprintf(stderr, " (errno %d)\n", e);
  _exit(1);
}

/*
 * kcov tracking
 */

__attribute__((section("__libfuzzer_extra_counters"))) unsigned char
    libfuzzer_coverage_aixcc_fuzz[32 << 10];
uint64_t *kcov_data_aixcc_fuzz = NULL;

#define KCOV_COVER_SIZE (256 << 10)
#define KCOV_TRACE_PC 0
#define KCOV_INIT_TRACE64 _IOR('c', 1, uint64_t)
#define KCOV_ENABLE _IO('c', 100)

/*
 * resource tracking
 */

int global_fd_map_aixcc_fuzz[65536 + 256];

/*
 * seed saving
 */

int fuzz_last_seed_fd_aixcc_fuzz = -1;

#define LAST_SEED_FILE_PATH "/mnt/shared/last_seed"

#ifdef AIXCC_DLSYM_MODE
typedef int (*aixcc_main_t)(int, char **);
aixcc_main_t main_AIXCC = nullptr;
#else
extern "C" int main_AIXCC(int argc, char *argv[]);
#endif

extern "C" int nullsub_AIXCC(int argc, char *argv[]) { return 0; }

extern "C" size_t LLVMFuzzerInitialize(int *argc, char ***argv) {
  // setup kcov
  int kcov = open("/sys/kernel/debug/kcov", O_RDWR);
  if (kcov == -1) {
    fail_aixcc_fuzz("open of /sys/kernel/debug/kcov failed");
  }
  if (ioctl(kcov, KCOV_INIT_TRACE64, KCOV_COVER_SIZE)) {
    fail_aixcc_fuzz("ioctl init kcov failed");
  }

  kcov_data_aixcc_fuzz =
      (uint64_t *)mmap(NULL, KCOV_COVER_SIZE * sizeof(kcov_data_aixcc_fuzz[0]),
                       PROT_READ | PROT_WRITE, MAP_SHARED, kcov, 0);
  if (kcov_data_aixcc_fuzz == MAP_FAILED) {
    fail_aixcc_fuzz("mmap of kcov failed");
  }

  if (ioctl(kcov, KCOV_ENABLE, KCOV_TRACE_PC)) {
    fail_aixcc_fuzz("ioctl enable kcov failed");
  }
  close(kcov);

  // fd pre-opened for seed saving
  fuzz_last_seed_fd_aixcc_fuzz =
      open(LAST_SEED_FILE_PATH, O_RDWR | O_CREAT, 0666);
  if (fuzz_last_seed_fd_aixcc_fuzz == -1) {
    fail_aixcc_fuzz("open of " LAST_SEED_FILE_PATH " failed");
  }

#ifdef AIXCC_DLSYM_MODE
  // dlsym data
  void *handler = dlopen("/root/harness.so", RTLD_LAZY);
  if (!handler) {
    fail_aixcc_fuzz("dlopen failed");
  }
  aixcc_main_t main_aixcc = (aixcc_main_t)dlsym(handler, "main_AIXCC");
  if (!main_aixcc) {
    fail_aixcc_fuzz("dlsym failed");
  }
  main_AIXCC = main_aixcc;
#endif

  // done with initialization
  return 0;
}

static void kcov_start() {
  __atomic_store_n(&kcov_data_aixcc_fuzz[0], 0, __ATOMIC_RELAXED);
}

static void kcov_stop() {
  uint64_t ncov = __atomic_load_n(&kcov_data_aixcc_fuzz[0], __ATOMIC_RELAXED);
  if (ncov >= KCOV_COVER_SIZE)
    fail_aixcc_fuzz("too much coverage: %llu", ncov);
  for (uint64_t i = 0; i < ncov; i++) {
    uint64_t pc =
        __atomic_load_n(&kcov_data_aixcc_fuzz[i + 1], __ATOMIC_RELAXED);
    libfuzzer_coverage_aixcc_fuzz[pc % sizeof(libfuzzer_coverage_aixcc_fuzz)]++;
  }
}

#ifdef AIXCC_PROTO_FUZZ
extern "C" size_t ProtoFuzzerInputOne(const uint8_t *data, size_t size,
                                      uint8_t *out, size_t max_out_size);
extern "C" size_t ProtoFuzzerCustomMutator(uint8_t *data, size_t size,
                                           size_t max_size, unsigned int seed);
extern "C" size_t ProtoFuzzerCustomCrossover(const uint8_t *data1, size_t size1,
                                             const uint8_t *data2, size_t size2,
                                             uint8_t *out, size_t max_out_size,
                                             unsigned int seed);

extern "C" int LLVMFuzzerCustomMutator(uint8_t *Data, size_t Size,
                                       size_t MaxSize, unsigned int Seed) {
  return ProtoFuzzerCustomMutator(Data, Size, MaxSize, Seed);
}

extern "C" int LLVMFuzzerCustomCrossOver(const uint8_t *Data1, size_t Size1,
                                         const uint8_t *Data2, size_t Size2,
                                         uint8_t *Out, size_t MaxOutSize,
                                         unsigned int Seed) {
  return ProtoFuzzerCustomCrossover(Data1, Size1, Data2, Size2, Out, MaxOutSize,
                                    Seed);
}

// holder of protobuf serialized result
uint8_t aixcc_fuzz_out[1048576];
#endif

static int list_open_fds(int *fds) {
  DIR *self_fd_dir = opendir("/proc/self/fd");
  if (self_fd_dir == NULL) {
    return 0;
  }
  int self_fd_dir_fd = dirfd(self_fd_dir);

  int count = 0;
  struct dirent *entry;
  while ((entry = readdir(self_fd_dir)) != NULL) {
    int fd = atoi(entry->d_name);
    if (fd > 0 && fd != self_fd_dir_fd) {
      // skip non-numeric entries, fd 0 (stdin), and current dirfd
      fds[count++] = fd;
    }
  }

  closedir(self_fd_dir);
  return count;
}

extern "C" size_t LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
#ifdef AIXCC_PROTO_FUZZ
  size_t out_size = ProtoFuzzerInputOne(data, size, aixcc_fuzz_out, 1048576);
  if (out_size == 0) {
    return 0;
  }
#endif

  // save seed before execution
  ftruncate(fuzz_last_seed_fd_aixcc_fuzz, 0);
  lseek(fuzz_last_seed_fd_aixcc_fuzz, 0, SEEK_SET);
#ifdef AIXCC_PROTO_FUZZ
  write(fuzz_last_seed_fd_aixcc_fuzz, aixcc_fuzz_out, out_size);
#else
  write(fuzz_last_seed_fd_aixcc_fuzz, data, size);
#endif
  fsync(fuzz_last_seed_fd_aixcc_fuzz);

  // track opened resources
  int fds_before[65536], fds_after[65536];

  int count_before = list_open_fds(fds_before);
  for (int i = 0; i < count_before; i++) {
    global_fd_map_aixcc_fuzz[fds_before[i]] = 1;
  }

  // actually execute the harness
  kcov_start();
  char *wrapped_argv[] = {"harness", LAST_SEED_FILE_PATH};
  main_AIXCC(2, wrapped_argv);
  kcov_stop();

  // release resources
  int count_after = list_open_fds(fds_after);
  for (int i = 0; i < count_after; i++) {
    if (global_fd_map_aixcc_fuzz[fds_after[i]] == 0) {
      if (close(fds_after[i]) == -1) {
        perror("Failed to close FD");
      }
    }
  }

  return 0;
}
