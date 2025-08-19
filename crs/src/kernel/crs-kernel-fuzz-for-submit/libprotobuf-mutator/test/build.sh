clang++ -c test.cpp -o test.o
clang++ -fsanitize=fuzzer-no-link test.o libaixcc.a -o test