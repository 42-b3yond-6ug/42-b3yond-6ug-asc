CXX = clang
CXXFLAGS = $(shell llvm-config --cxxflags)
LDFLAGS = $(shell llvm-config --ldflags)

inline:
	# python3 inline.py harness.c
	python3 inline_unroll.py harness.c 10

harness:
	clang -S -emit-llvm -O3 harness_inlined.c -o harness.ll

cfg:
	opt -dot-cfg -disable-output -cfg-func-name=harness harness.ll
	dot -Tpdf .harness.dot	-o cfg.pdf

extract_trace:
	$(CXX) $(CXXFLAGS) $(LDFLAGS) -shared -fPIC extract_trace.cpp -o extract_trace.so
	mkdir execution_traces
	opt -load ./extract_trace.so -exec-trace harness.ll

clean:
	rm -rf harness_inlined.c cfg.pdf execution_traces