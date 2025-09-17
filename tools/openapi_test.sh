#!/bin/bash
# OpenAPI Testing Orchestrator: Starts orbit_server (QUIC/HTTP), runs curl --quic/REST checklists, shuts down.

set -e

echo "Building project..."
cd /Users/jim/work/cppfort
ninja orbit_server  # Builds OpenAPI server

echo "Starting OpenAPI server in background (port 8080, QUIC on 4433)..."
./build/orbit_server &  # Assume server listens on 8080 HTTP, enables QUIC on 4433
SERVER_PID=$!
sleep 5  # Wait for startup

echo "Running REST/QUIC tests (checklists: health, orbits, auth)..."

# REST tests (HTTP/1.1 or 2)
curl -v http://localhost:8080/health  # Health check
curl -v http://localhost:8080/api/orbits  # List orbits
curl -v -X POST http://localhost:8080/api/orbit -d '{"kind":"L1","name":"test","params":[]}'  # Create orbit

# QUIC tests (curl --http3 or --quic)
curl --http3 -v http://localhost:4433/health  # QUIC health
curl --http3 -v http://localhost:4433/api/orbits  # QUIC orbits
curl --http3 -v -X POST http://localhost:4433/api/orbit -d '{"kind":"L1","name":"quic_test","params":[]}'  # QUIC create

echo "Tests completed. Shutting down server..."
kill $SERVER_PID
wait $SERVER_PID

echo "OpenAPI testing done. Check outputs for 200 OK on all endpoints."