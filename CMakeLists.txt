cmake_minimum_required(VERSION 3.20)
project(cppfort LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

find_program(CPPFRONT cppfront)
if(NOT CPPFRONT)
  message(FATAL_ERROR "cppfront not found. Please install cppfront.")
endif()

# Function to transpile .cpp2 to .cpp
function(transpile_cpp2 source dest)
  add_custom_command(
    OUTPUT ${dest}
    COMMAND ${CPPFRONT} ${source} -o ${dest}
    DEPENDS ${source}
    COMMENT "Transpiling ${source} to ${dest}"
  )
endfunction()

# Transpile core
transpile_cpp2(src/core/AsyncCore.cpp2 src/core/AsyncCore.cpp)
transpile_cpp2(src/core/AsyncChannel.cpp2 src/core/AsyncChannel.cpp)
transpile_cpp2(src/network/NetworkService.cpp2 src/network/NetworkService.cpp)

# Create the core library
add_library(core SHARED
    src/core/AsyncCore.cpp
    src/core/AsyncChannel.cpp
)

target_include_directories(core PUBLIC src/core src/network)

# Transpile main (assume src/main.cpp2 if exists, or adjust)
transpile_cpp2(src/main.cpp2 src/main.cpp)

# Main executable
add_executable(cppfort src/main.cpp)
target_link_libraries(cppfort core)

# Add src/trikeshed/quic subdirectory
add_subdirectory(src/trikeshed/quic)

# Add src/trikeshed/ipfs subdirectory
add_subdirectory(src/trikeshed/ipfs)

# Add src/trikeshed/http subdirectory
add_subdirectory(src/trikeshed/http)

# Link new libraries to main executable
target_link_libraries(cppfort trikeshed_quic trikeshed_ipfs trikeshed_http)