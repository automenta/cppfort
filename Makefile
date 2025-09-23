# Makefile for selector server example

CXX = g++
CXXFLAGS = -std=c++17 -Wall -Wextra -O2
LDFLAGS =

# Source files
SOURCES = selector_server_example.cpp
HEADERS = selector_server.hpp

# Output
TARGET = selector_server_example

# Build rules
$(TARGET): $(SOURCES) $(HEADERS)
	$(CXX) $(CXXFLAGS) $(SOURCES) -o $(TARGET) $(LDFLAGS)

# Clean rule
clean:
	rm -f $(TARGET)

# Check for disallowed mock/demo/TODO patterns
check-no-mocks:
	python3 tools/enforce_no_mocks.py

# Aggregate check target for CI
check: check-no-mocks

# Run rule
run: $(TARGET)
	./$(TARGET)

.PHONY: clean run check-no-mocks check