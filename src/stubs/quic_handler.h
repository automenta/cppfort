#ifndef QUIC_HANDLER_H
#define QUIC_HANDLER_H

#include <string>

class QUICHandler {
public:
    QUICHandler(const std::string& addr) {}
    void sendData(const std::string& data) {}
    std::string attestConnection() {
        return "mock_attest_hash";
    }
};

#endif
