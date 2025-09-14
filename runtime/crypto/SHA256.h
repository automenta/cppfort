#ifndef CPPFORT_RUNTIME_CRYPTO_SHA256_H
#define CPPFORT_RUNTIME_CRYPTO_SHA256_H

#include <string>
#include <vector>
#include <array>
#include <cstdint>
#include <sstream>
#include <iomanip>

namespace cppfort::crypto {
namespace sha256_impl {
using u32 = uint32_t; using u64 = uint64_t;
static inline u32 rotr(u32 x, unsigned n) { return (x >> n) | (x << (32 - n)); }
static inline void to_bytes(u32 val, unsigned char *out) {
    out[0] = (val >> 24) & 0xff;
    out[1] = (val >> 16) & 0xff;
    out[2] = (val >> 8) & 0xff;
    out[3] = val & 0xff;
}

static inline std::array<unsigned char,32> hash_string(const std::string &msg) {
    const u32 k[64] = {
        0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
        0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
        0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
        0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
        0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
        0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
        0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
        0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2
    };

    u32 h0 = 0x6a09e667, h1 = 0xbb67ae85, h2 = 0x3c6ef372, h3 = 0xa54ff53a;
    u32 h4 = 0x510e527f, h5 = 0x9b05688c, h6 = 0x1f83d9ab, h7 = 0x5be0cd19;

    std::vector<unsigned char> data(msg.begin(), msg.end());
    data.push_back(0x80);
    while ((data.size() % 64) != 56) data.push_back(0x00);

    u64 bitlen = (u64)msg.size() * 8;
    unsigned char lenbuf[8];
    for (int i = 0; i < 8; ++i) lenbuf[7 - i] = (bitlen >> (i * 8)) & 0xff;
    for (int i = 0; i < 8; ++i) data.push_back(lenbuf[i]);

    for (size_t chunk = 0; chunk < data.size(); chunk += 64) {
        u32 w[64];
        for (int i = 0; i < 16; ++i) {
            size_t idx = chunk + i*4;
            w[i] = (data[idx] << 24) | (data[idx+1] << 16) | (data[idx+2] << 8) | (data[idx+3]);
        }
        for (int i = 16; i < 64; ++i) {
            u32 s0 = rotr(w[i-15],7) ^ rotr(w[i-15],18) ^ (w[i-15] >> 3);
            u32 s1 = rotr(w[i-2],17) ^ rotr(w[i-2],19) ^ (w[i-2] >> 10);
            w[i] = w[i-16] + s0 + w[i-7] + s1;
        }

        u32 a=h0,b=h1,c=h2,d=h3,e=h4,f=h5,g=h6,h=h7;
        for (int i = 0; i < 64; ++i) {
            u32 S1 = rotr(e,6) ^ rotr(e,11) ^ rotr(e,25);
            u32 ch = (e & f) ^ ((~e) & g);
            u32 temp1 = h + S1 + ch + k[i] + w[i];
            u32 S0 = rotr(a,2) ^ rotr(a,13) ^ rotr(a,22);
            u32 maj = (a & b) ^ (a & c) ^ (b & c);
            u32 temp2 = S0 + maj;
            h = g; g = f; f = e; e = d + temp1;
            d = c; c = b; b = a; a = temp1 + temp2;
        }

        h0 += a; h1 += b; h2 += c; h3 += d;
        h4 += e; h5 += f; h6 += g; h7 += h;
    }

    std::array<unsigned char,32> out{};
    to_bytes(h0, out.data()+0);
    to_bytes(h1, out.data()+4);
    to_bytes(h2, out.data()+8);
    to_bytes(h3, out.data()+12);
    to_bytes(h4, out.data()+16);
    to_bytes(h5, out.data()+20);
    to_bytes(h6, out.data()+24);
    to_bytes(h7, out.data()+28);
    return out;
}

static inline std::string to_hex(const std::array<unsigned char,32>& b) {
    std::ostringstream oss;
    oss << std::hex << std::setfill('0');
    for (unsigned char c : b) oss << std::setw(2) << (int)c;
    return oss.str();
}

} // namespace sha256_impl

static inline std::string sha256_hex(const std::string &s) {
    auto h = sha256_impl::hash_string(s);
    return sha256_impl::to_hex(h);
}

} // namespace cppfort::crypto

#endif
