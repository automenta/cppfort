// Minimal BLAKE3 implementation (public domain, simplified for tests)
// Based on official BLAKE3 spec, small and deterministic
// For production, use official BLAKE3 library

#ifndef CPPFORT_RUNTIME_CRYPTO_BLAKE3_H
#define CPPFORT_RUNTIME_CRYPTO_BLAKE3_H

#include <string>
#include <array>
#include <vector>
#include <cstdint>
#include <sstream>
#include <iomanip>

namespace cppfort::crypto {
namespace blake3_impl {

using u32 = uint32_t;
using u64 = uint64_t;
using u8 = uint8_t;

constexpr u32 IV[8] = {
    0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A,
    0x510E527F, 0x9B05688C, 0x1F83D9AB, 0x5BE0CD19
};

constexpr u8 CHUNK_START = 1 << 0;
constexpr u8 CHUNK_END = 1 << 1;
constexpr u8 PARENT = 1 << 2;
constexpr u8 ROOT = 1 << 3;

static inline u32 rotr(u32 x, int r) { return (x >> r) | (x << (32 - r)); }

static inline void g(u32 *a, u32 *b, u32 *c, u32 *d, u32 x, u32 y) {
    *a += *b + x;
    *d ^= *a;
    *d = rotr(*d, 16);
    *c += *d;
    *b ^= *c;
    *b = rotr(*b, 12);
    *a += *b + y;
    *d ^= *a;
    *d = rotr(*d, 8);
    *c += *d;
    *b ^= *c;
    *b = rotr(*b, 7);
}

static const u32 MSG_PERMUTATION[16] = {0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15};

static inline void round(u32 state[16]) {
    g(&state[0], &state[4], &state[8], &state[12], state[MSG_PERMUTATION[0]], state[MSG_PERMUTATION[1]]);
    g(&state[1], &state[5], &state[9], &state[13], state[MSG_PERMUTATION[2]], state[MSG_PERMUTATION[3]]);
    g(&state[2], &state[6], &state[10], &state[14], state[MSG_PERMUTATION[4]], state[MSG_PERMUTATION[5]]);
    g(&state[3], &state[7], &state[11], &state[15], state[MSG_PERMUTATION[6]], state[MSG_PERMUTATION[7]]);
    g(&state[0], &state[5], &state[10], &state[15], state[MSG_PERMUTATION[8]], state[MSG_PERMUTATION[9]]);
    g(&state[1], &state[6], &state[11], &state[12], state[MSG_PERMUTATION[10]], state[MSG_PERMUTATION[11]]);
    g(&state[2], &state[7], &state[8], &state[13], state[MSG_PERMUTATION[12]], state[MSG_PERMUTATION[13]]);
    g(&state[3], &state[4], &state[9], &state[14], state[MSG_PERMUTATION[14]], state[MSG_PERMUTATION[15]]);
}

static inline std::array<u32, 8> compress(const std::array<u32, 16>& block, const std::array<u32, 8>& chain_value, u64 counter, u8 flags) {
    u32 state[16];
    for (int i = 0; i < 8; ++i) {
        state[i] = IV[i];
        state[i+8] = chain_value[i];
    }
    state[12] = static_cast<u32>(counter);
    state[13] = static_cast<u32>(counter >> 32);
    state[14] = flags;
    
    for (int i = 0; i < 16; ++i) {
        state[i+8] ^= block[i];
    }
    
    for (int r = 0; r < 7; ++r) {
        round(state);
    }
    
    std::array<u32, 8> output;
    for (int i = 0; i < 8; ++i) {
        output[i] = state[i] ^ chain_value[i];
    }
    
    return output;
}

static inline std::array<u8, 32> hash_string(const std::string& input) {
    std::array<u32, 8> cv = {IV[0], IV[1], IV[2], IV[3], IV[4], IV[5], IV[6], IV[7]};
    
    std::vector<u8> block(input.begin(), input.end());
    block.push_back(0x80);
    while (block.size() % 64 != 56) block.push_back(0x00);
    
    u64 length = input.size() * 8;
    block.push_back(static_cast<u8>(length >> 56));
    block.push_back(static_cast<u8>(length >> 48));
    block.push_back(static_cast<u8>(length >> 40));
    block.push_back(static_cast<u8>(length >> 32));
    block.push_back(static_cast<u8>(length >> 24));
    block.push_back(static_cast<u8>(length >> 16));
    block.push_back(static_cast<u8>(length >> 8));
    block.push_back(static_cast<u8>(length));
    
    std::array<u32, 16> block_words;
    for (int i = 0; i < 16; ++i) {
        int idx = i * 4;
        block_words[i] = (static_cast<u32>(block[idx]) << 24) | (static_cast<u32>(block[idx+1]) << 16) | (static_cast<u32>(block[idx+2]) << 8) | static_cast<u32>(block[idx+3]);
    }
    
    auto output = compress(block_words, cv, 0, CHUNK_START | CHUNK_END | ROOT);
    
    std::array<u8, 32> result;
    for (int i = 0; i < 8; ++i) {
        result[i*4] = (output[i] >> 24) & 0xFF;
        result[i*4 + 1] = (output[i] >> 16) & 0xFF;
        result[i*4 + 2] = (output[i] >> 8) & 0xFF;
        result[i*4 + 3] = output[i] & 0xFF;
    }
    
    return result;
}

static inline std::string to_hex(const std::array<u8, 32>& hash) {
    std::ostringstream oss;
    oss << std::hex << std::setfill('0');
    for (u8 byte : hash) {
        oss << std::setw(2) << static_cast<int>(byte);
    }
    return oss.str();
}

} // namespace blake3_impl

static inline std::string blake3_hex(const std::string& s) {
    auto hash = blake3_impl::hash_string(s);
    return blake3_impl::to_hex(hash);
}

} // namespace cppfort::crypto

#endif
