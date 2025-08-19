#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ipc.h>
#include <sys/shm.h>
#include <sys/types.h>

uint8_t* hcRegion;

uint32_t* reward;
uint32_t* prev_guard;

#define ERROR(fmt, ...) fprintf(stderr, "\033[31m[BF ERROR] " fmt "\033[0m\n", ##__VA_ARGS__)
#define INFO(fmt, ...) fprintf(stderr, "\033[34m[BF_INFO] " fmt "\033[0m\n", ##__VA_ARGS__)

// This function will be called at least once before each DSO.
void __sanitizer_cov_trace_pc_guard_init(uint32_t* start, uint32_t* stop)
{
    if (getenv("BANDFUZZ_COMPILETIME") != NULL) {
        return; // avoid compiler checking failure
    }

    if (getenv("ARGUS_DEBUG") != NULL) {
        for (uint32_t* ptr = start; ptr < stop; ptr++)
            fprintf(stderr, "DEBUG: %p\n", (void*)ptr);
        INFO("ARGUS_DEBUG is set, skipping initialization.");
        return;
    }

    if (start == stop || *start)
        return; // Initialize only once.

    if (!hcRegion) {
        char* env_var = getenv("BF_HCRID");
        if (env_var == NULL) {
            ERROR("Environment variable BF_HCRID is not set.");
            return;
        }
        int shm_id = atoi(env_var);
        void* shm;
        if ((shm = shmat(shm_id, NULL, 0)) == (void*)-1) {
            ERROR("Failed to attach to shared memory id=%d.", shm_id);
            return;
        }
        hcRegion = (uint8_t*)shm;
        *hcRegion = 69;
        hcRegion[1] = 0;
    }

    static unsigned int N = 0;
    for (uint32_t* ptr = start; ptr < stop; ptr++)
        *ptr = N++ + 10; // Guards should start from 10.

    INFO("Initialized %ld guards.", stop - start);
    // hcRegion byte 4-7 is the total number of guards.
    uint32_t* blockCnt = (uint32_t*)hcRegion;
    blockCnt[1] += stop - start;
}

void __sanitizer_cov_trace_pc_guard(uint32_t* guard)
{
    if (!hcRegion)
        return;
    hcRegion[*guard]++;
}

void __sanitizer_cov_trace_pc_guard_loc_init(uint64_t* start, uint64_t* stop)
{
    // only work when debug mode is enabled
    if (getenv("ARGUS_DEBUG") == NULL) {
        return;
    }

    fprintf(stderr,
        "DEBUG: Running __sanitizer_cov_trace_pc_guard_loc_init: %p-%p "
        "(%lu locations) "
        "*start=%s\n",
        (void*)start, (void*)stop, (unsigned long)(stop - start),
        *(char**)start);

    for (; start < stop; start += 4) {
        char* filename = *(char**)start;
        uint64_t line = start[1];
        uint32_t* guard = ((uint32_t**)start)[2];
        uint32_t* guard_end = ((uint32_t**)start)[3];

        char loc[1024];
        snprintf(loc, sizeof(loc), "%s:%lu", filename, line);

        fprintf(stderr, "DEBUG: %s: %p-%p\n", loc, (void*)guard, (void*)guard_end);
    }
}

void __ttr_reach()
{
    if (getenv("BANDFUZZ_COMPILETIME") != NULL) {
        return; // avoid compiler checking failure
    }
    if (getenv("ARGUS_DEBUG") != NULL) {
        INFO("REACHED");
        return;
    }
    hcRegion[1] = 114;
}