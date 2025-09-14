#ifndef CPPFORT_RUNTIME_CORO_SLSAKEYELEMENT_H
#define CPPFORT_RUNTIME_CORO_SLSAKEYELEMENT_H

#include <string>
#include <vector>
#include <cstdint>
#include <sstream>
#include <iomanip>
#include <functional>
// Use BLAKE3 for hashing
#include "../crypto/BLAKE3.h"

namespace crypto = cppfort::crypto;

// Replace sha256_hex with blake3_hex
static inline std::string hash_hex(const std::string &s) {
    return crypto::blake3_hex(s);
}

namespace cppfort::coro {

// Simple Merkle builder: pairwise hash until root. Deterministic for tests.
// Merkle tree using SHA-256 on canonical bytes (length-prefixed leaves)
static inline std::string merkle_root(const std::vector<std::string> &leaves) {
    if (leaves.empty()) return std::string();
    std::vector<std::string> level;
    // canonicalize leaves: length-prefixed
    for (auto &l : leaves) {
        std::string enc;
        uint64_t n = l.size();
        // length as decimal + ':' + content (simple canonicalization)
        enc = std::to_string(n) + ":" + l;
        level.push_back(hash_hex(enc));
    }

    while (level.size() > 1) {
        std::vector<std::string> next;
        for (size_t i = 0; i < level.size(); i += 2) {
            std::string combined = (i + 1 < level.size()) ? level[i] + level[i+1] : level[i] + level[i];
            next.push_back(hash_hex(combined));
        }
        level.swap(next);
    }
    return level[0];
}

// SLSA-like Key Element for CoroutineContext storage
struct SLSAKeyElement {
    std::string key_id;        // e.g., "slsa3:key:123"
    std::string public_key_pem; // public key material (string)

    // Compute a simple merkle over fields for testing
    std::string compute_merkle() const {
        std::vector<std::string> leaves = {key_id, public_key_pem};
        return merkle_root(leaves);
    }
};

} // namespace cppfort::coro

#endif
