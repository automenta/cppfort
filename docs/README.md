# cppfort

A Cpp2 port of the Kotlin async codebase using cppfront for transpilation to C++20.

## Prerequisites

- Install [cppfront](https://github.com/hone/cppfront) (Cpp2 transpiler). Follow the installation instructions for your platform (e.g., download binary or build from source).
- Install CMake 3.20 or later.
- Install a C++20-compatible compiler (e.g., GCC 10+, Clang 10+, MSVC 2019+).
- VS Code with CMake Tools and C/C++ extensions recommended.

## Project Structure
 
## Building

1. Open the `cppfort` folder in VS Code (or your IDE).

2. Create build directory:
   ```
   mkdir build
   cd build
   ```

3. Configure with CMake (detects cppfront):
   ```
   cmake ..
   ```
   - If cppfront is not in PATH, set `CPPFRONT` environment variable to its path.

4. Build the project (transpiles .cpp2 files automatically):
   ```
   cmake --build .
   ```

5. Run the executable:
   ```
   ./cppfort
   ```
   Expected output: `Hello from async Cpp2 port!`

In VS Code with CMake Tools:
- Press Ctrl+Shift+P, run "CMake: Configure" (select kit).
- Press Ctrl+Shift+P, run "CMake: Build".
- Run with F5 or terminal.

## Key Features Ported

- `AsyncContext` and `AsyncCore`: Basic async execution using `std::future` and `std::packaged_task`.
- Factory: `createBasicAsyncContext()` for thread-based execution (fire-and-forget; extend with thread pool).

## CppFort with TrikeShed Protocols

CppFort now includes full QUIC, IPFS, and HTTP protocol implementations transcribed from Kotlin TrikeShed.

### New Features
- QUIC v1 (RFC 9000) with CCEK orchestration
- IPFS content addressing and DHT routing
- HTTP/1.1, HTTP/2, HTTP/3 over QUIC
- Integrated with OrbitScanner for event logging
- SLSA-attested builds with cosign signatures

### Usage
```cpp
#include "trikeshed/quic/QuicEngine.h"
#include "trikeshed/ipfs/IpfsCore.h"
#include "trikeshed/http/HttpClient.h"

// Example QUIC connection
QuicEngine engine(Role::CLIENT);
QuicPacket packet = engine.sendStreamData(0, data);

// Example IPFS usage
IpfsCore ipfs;
auto cid = ipfs.add(content);

// Example HTTP request
HttpClient client;
auto response = client.execute(request);
```

### Build
ninja all

### Testing
ninja quic_test ipfs_test http_test
ninja full_integration_test
````markdown

## Next Steps

- Port additional classes (e.g., `AsyncChannel` for channels, `NetworkService` for networking using sockets).
- Improve concurrency: Integrate a thread pool (e.g., via `std::async` or external lib).
- Add C++20 coroutines: Enhance `async()` with `co_await` (requires compiler flags like `-fcoroutines`).
- Full networking: Use POSIX sockets or Winsock for real async I/O.
- Tests: Add unit tests with Google Test or similar.

For expanding the port (e.g., AsyncChannel or networking stubs), provide more details from the Kotlin codebase.

## Troubleshooting

- **cppfront not found**: Ensure it's installed and in PATH. Test with `cppfront --version`.
- **Transpile errors**: Check .cpp2 syntax against [Cpp2 EBNF](https://github.com/hone/cppfront/blob/main/docs/language.md).
- **Build failures**: Verify C++20 support (`g++ --version`). Use `-DCMAKE_BUILD_TYPE=Debug` for debugging.
- **Thread issues**: Basic context detaches threads; for production, manage with a pool to avoid resource leaks.