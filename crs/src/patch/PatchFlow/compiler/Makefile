# Compiler settings - Set default compiler or override from command line
CXX = clang++

# Compiler flags
CXXFLAGS = -Wall -Wextra -g -static
CFLAGS = -Wall -Wextra -g -static

# Linker flags
LDFLAGS = -static

# Target executables
all: asan++ asancc

asan++: asan++.o
	$(CXX) $(LDFLAGS) -o $@ $^

asancc: asancc.o
	$(CXX) $(LDFLAGS) -o $@ $^

# To obtain object files
%.o: %.cc
	$(CXX) $(CXXFLAGS) -c $<

clean:
	rm -f asan++ asancc *.o asan.inc

# Include dependencies
-include $(wildcard *.d)
