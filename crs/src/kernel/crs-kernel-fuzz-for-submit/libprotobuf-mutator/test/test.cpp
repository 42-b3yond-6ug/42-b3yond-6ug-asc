#include <stdint.h>
#include <stddef.h>
#include <stdio.h>

extern "C" size_t ProtoFuzzerInputOne(const uint8_t *Data, size_t Size, uint8_t *Out, size_t maxsize);
extern "C" size_t ProtoFuzzerCustomMutator(uint8_t *Data, size_t Size, size_t MaxSize, unsigned int Seed);
extern "C" size_t ProtoFuzzerCustomCrossover(const uint8_t *Data1, size_t Size1, const uint8_t *Data2, size_t Size2, uint8_t *Out, size_t MaxOutSize, unsigned int Seed);

bool FuzzMe(const uint8_t *Data, size_t DataSize) {
  return DataSize >= 3 &&
      Data[0] == 'F' &&
      Data[1] == 'U' &&
      Data[2] == 'Z' &&
      Data[3] == 'Z';  // :‑<
}

unsigned char out[1048576];

extern "C" int LLVMFuzzerRunDriver(int *argc, char ***argv,
                  int (*UserCb)(const uint8_t *Data, size_t Size));

extern "C" int LLVMFuzzerTestOneInput(const uint8_t *Data, size_t Size) {
  ProtoFuzzerInputOne(Data, Size, out, 1048576);
  // hexdump input 
  for (size_t i = 0; i < Size; i++) {
    printf("%02x", out[i]);
  } 
  printf("\n");

  return 0;
}

extern "C" int LLVMFuzzerCustomMutator(uint8_t *Data, size_t Size, size_t MaxSize, unsigned int Seed) {
  return ProtoFuzzerCustomMutator(Data, Size, MaxSize, Seed);
}

extern "C" int LLVMFuzzerCustomCrossOver(const uint8_t *Data1, size_t Size1, const uint8_t *Data2, size_t Size2, uint8_t *Out, size_t MaxOutSize, unsigned int Seed) {
  return ProtoFuzzerCustomCrossover(Data1, Size1, Data2, Size2, Out, MaxOutSize, Seed);
}

// int main(int argc, char** argv) {
//     return LLVMFuzzerRunDriver(&argc, &argv, LLVMFuzzerTestOneInput);
// }