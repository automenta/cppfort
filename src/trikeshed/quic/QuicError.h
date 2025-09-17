#pragma once

#include &lt;exception&gt;
#include &lt;string&gt;
#include "taxonomical_aliases.h"

namespace trikeshed {
namespace net {
namespace quic {

enum class QuicErrorCode : i32 {
    NO_ERROR = 0,
    INTERNAL_ERROR = 1,
    CONNECTION_REFUSED = 2,
    FLOW_CONTROL_ERROR = 3,
    STREAM_LIMIT_ERROR = 4,
    STREAM_STATE_ERROR = 5,
    FINAL_SIZE_ERROR = 6,
    FRAME_ENCODING_ERROR = 7,
    TRANSPORT_PARAMETER_ERROR = 8,
    CONNECTION_ID_LIMIT_ERROR = 9,
    PROTOCOL_VIOLATION = 10,
    INVALID_TOKEN = 11,
    APPLICATION_ERROR = 12,
    CRYPTO_BUFFER_EXCEEDED = 13,
    KEY_UPDATE_ERROR = 14,
    AEAD_LIMIT_REACHED = 15,
    NO_VIABLE_PATH = 16
};

class QuicError : public std::exception {
public:
    explicit QuicError(const std::string&amp; message) : message_(message) {}
    const char* what() const noexcept override { return message_.c_str(); }

private:
    std::string message_;
};

} // namespace quic
} // namespace net
} // namespace trikeshed
