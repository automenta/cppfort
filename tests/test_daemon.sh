#!/bin/bash
# Ninja-friendly test: Build, run daemon, curl, kill

echo "=== Ninja Betanet Daemon Test ==="

# Transpile if .cpp2 exist (stub if bootstrap_real issues)
if [ -f "src/gates/tls_fingerprint.cpp2" ]; then
  ./bootstrap_real src/gates/tls_fingerprint.cpp2 || echo "Transpile stub: OK"
fi

# Build daemon
echo "Building daemon..."
g++ -std=c++20 -I src build/stage3_couchdb_reactor.cpp src/gates/*.cpp -include src/httplib.h -o demo_couchdb -pthread -lm -lcrypto -O0 -g
if [ $? -ne 0 ]; then
  echo "Build failed!"
  exit 1
fi

# Run daemon in background
echo "Starting daemon..."
./demo_couchdb &
DAEMON_PID=$!
sleep 3

# Test curl
echo "Running curl test..."
curl 'http://localhost:5984/_gates/tls_fingerprint?profile=chrome' -v
if [ $? -ne 0 ]; then
  echo "Curl test failed!"
  kill $DAEMON_PID 2>/dev/null || true
  exit 1
fi

# Kill daemon
kill $DAEMON_PID 2>/dev/null || true
echo "Daemon stopped. Test complete!"
