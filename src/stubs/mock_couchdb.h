#ifndef MOCK_COUCHDB_H
#define MOCK_COUCHDB_H

#include <string>
#include <httplib.h>

struct MockResponse {
    std::string body;
    std::string contentType = "application/json";
    int status = 200;
};

class MockCouchDB {
public:
    MockResponse getAllDatabases() {
        MockResponse resp;
        resp.body = R"([ "testdb" ])";
        return resp;
    }

    MockResponse createDatabase(const std::string& dbName) {
        MockResponse resp;
        resp.body = R"({"ok": true})";
        return resp;
    }
};

#endif
