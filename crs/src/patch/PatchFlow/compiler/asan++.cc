#include "asan.h"

int main(int argc, char** argv) {
    build(strip(getoutput("which clang++")), argc, argv);
    return 0;
}
