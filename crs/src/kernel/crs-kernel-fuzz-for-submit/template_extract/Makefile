CXX = clang
CXXFLAGS = $(shell llvm-config --cxxflags)
LDFLAGS = $(shell llvm-config --ldflags)
#all: template inliner blob_analyzer trace_generator
all: inliner trace_generator
clean:
	rm -rf *.o *.ll *.bc *.so *.s test proto_*.proto ./out
template:
	$(CXX) $(CXXFLAGS) $(LDFLAGS) -shared -fPIC template.cpp -o template.so
inliner:
	$(CXX) $(CXXFLAGS) $(LDFLAGS) -shared -fPIC inliner.cpp -o inliner.so
blob_analyzer:
	$(CXX) $(CXXFLAGS) $(LDFLAGS) -shared -fPIC blob_analyzer.cpp analysis_helper.cpp -o blob_analyzer.so
trace_generator:
	$(CXX) $(CXXFLAGS) $(LDFLAGS) -shared -fPIC syz-analyzer.cpp trace_generator.cpp -o trace_generator.so -lz3 -g
debug:
	$(CXX) $(CXXFLAGS) $(LDFLAGS) -shared -fPIC -DDEBUG=1 syz-analyzer.cpp trace_generator.cpp -o trace_generator.so -lz3 -g
.PHONY: all clean template inliner blob_analyzer
