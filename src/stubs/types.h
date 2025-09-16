#ifndef TYPES_H
#define TYPES_H

#include <cstdint>
#include <vector>
#include <utility>
#include <string>

using u8 = std::uint8_t;
using u16 = std::uint16_t;
using u32 = std::uint32_t;
using u64 = std::uint64_t;

// QUIC stubs
using ConnectionId = u64;
struct IndexedByte {
    std::vector<u8> data;
};
enum QuicStreamState { OPEN, CLOSED, HALF_OPEN };
using IndexedTwinLong = std::pair<long, long>;

#endif  // TYPES_H
