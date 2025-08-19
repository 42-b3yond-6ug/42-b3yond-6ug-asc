all: kcovfuzzer

kcovfuzzer:
	clang++ -c -DAIXCC_PROTO_FUZZ -DAIXCC_DLSYM_MODE -o kcovfuzzer.o kcovfuzzer.cpp

clean:
	-rm -f kcovfuzzer.o
