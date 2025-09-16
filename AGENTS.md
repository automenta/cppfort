Implement each bounty as a cpp2 package with 1 ninja file and zero scripts `BOUNTY.md` runnning concurrently from the same reactor instance with discover wide scanning while posessing trustless compiler pedigree

/**
 * @file AGENTS.md
 *
 * Consolidated Guide: Minimal Deterministic C++ Runtime for Orbits & SLSA-Attested Transitions
 *
 * Summary: Framework for OrbitScanner (event capture) → ReactorTransition (attestation) → WAMBlock/ISAMCursor (atomic log). Supports CCEK metaclasses for lazy coroutines, MLIR/ORC JIT for schema evolution, and Betanet L1-L7 (decentralized network with HTX cover transport, Nym privacy, Cashu payments).
 *
 * Architecture:
 * - OrbitScanner: Deterministic graph scans, Merkle traces for verification.
 * - ReactorTransition: SLSA-attested state changes, dynamic ORC loading.
 * - ISAMCursor: Append-only schema log for op persistence.
 * - CCEKMeta: Suspend/resume handlers (C++20 coroutines or C++11 lambdas).
 * - SLSA/Merkle: Hashing gates, pinned roots per artifact.
 *
 * Unified Orbits (C/C++/Cpp2): Isomorphic struct for cross-lang provenance (extern "C" linking). Log semantic events (kind, name, params, verbatim) for SLSA4tron quorum.
 *
 * Build Flows:
 * - Transpile: ./bootstrap_real src/**/*.cpp2 -o build/
 * - Lower: mlir-opt -o0 build/*.mlir -o build/orc_ir.ll
 * - ORC ELF: llc -O0 build/orc_ir.ll -o build/orc_ir.s; g++ -O0 -g -c build/orc_ir.s -o build/orc_ir.o
 * - Formats: ar rcs build/orbit_lib.a build/orc_ir.o; g++ -O0 -g -shared -fPIC build/orc_ir.o -o build/orbit_module.so
 * - Round-Trip: ninja orc_roundtrip_test (verifies .o/.a/.so preservation).
 * - TableGen: mlir-tblgen build/ccek_dialect.td -gen-op-defs -o build/ccek_ops.cpp; ninja mlir_tblgen_format_test.
 * - Test: ninja ccek_test (SLSA logs, suspend/resume, jthread async).
 *
 * Runtime: CouchDBReactor::run() loads .so dialects, attests via SHA-256 Merkle, appends to ISAM. Kotlin JNI bridge for coroutines. QUIC/HTTP/IPFS/SSH handlers with orbit logging.
 *
 * Betanet v1.1 (Abridged Spec):
 * - Cryptography: SHA-256, ChaCha20-Poly1305, HKDF-SHA256, Ed25519, X25519 (PQ hybrid post-2027).
 * - Layers: L0 (media), L1 (SCION/HTX), L2 (HTX over TLS/QUIC-443, Noise XK), L3 (libp2p), L4 (Nym hops), L5 (self-cert IDs, 2-of-3 ledger), L6 (FROST-Cashu vouchers), L7 (governance).
 * - HTX (L2): Origin-mirrored TLS, access tickets (X25519-HKDF), inner Noise *XK* with rekey (8GiB/1h), AEAD frames.
 * - Bootstrap (L3): Rotating DHT + mDNS/BLE/Onion/DNS, PoW ≥22 bits.
 * - Mixnet (L4): BeaconSet VRF for hops, balanced mode ≥2 hops.
 * - Naming (L5): betanet://SHA256(pubkey), finality-bound ledger with emergency quorum (≥67% weight).
 * - Payments (L6): 128B vouchers (keyset32||secret32||aggSig64), Lightning settlement.
 * - Governance (L7): Uptime + stake weights, caps (20% AS, 25% Org), ≥67% quorum with diversity.
 * - Compliance: Reproducible SLSA3 builds, no legacy headers on public nets.
 *
 * Integration: Self-host Betanet on IPFS/CouchDB/Git; LLVM/MLIR/ORC/TableGen for compiler/JIT. Power Rangers (multi-instances) form SLSA4tron quorum. Wide scanner for RFC parsing/mixing in HTX/Nym.
 *
 * Commands:
 * - Compile: g++ -std=c++20 build/stage3_couchdb_reactor.cpp -I src -o demo_couchdb -lcrypto -lssl -pthread
 * - Run: ./demo_couchdb (logs CCEK/SLSA/orbits)
 * - Report: build/scan_report.mmd (Mermaid graphs).
 *
 * Notes: Immutable classes for resets; deterministic hashing. PhD-value: Semantic Merkle trees across langs for reproducible builds (Gentoo stage2 + orbits).
 */

# Unified Orbits Example (C/Cpp2)
```c
typedef struct {
    const char* kind; const char* name; const char** params; int num_params; const char* verbatim; const char* level;
} OrbitEvent;

extern "C" void log_orbit(OrbitEvent* event);  // Logs [ORBIT L2] kind.name: verbatim (params...)
```
- Cpp2 transpile links to C log for SLSA chain.
- Test: ninja c_orbit_test (curl /gates/c_orbit → attested event).

Design: Follow for error-free progress; update via PR.