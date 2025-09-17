# 150 Checkpoints for Launching Orbit Reactor Fed by OpenAPI Config YAML with Petshop Demo

This document outlines 150 detailed checkpoints for setting up, launching, and verifying an Orbit Reactor (integrated stage3_couchdb_reactor.cpp2 with OrbitScanner and ReactorTransition) driven by an OpenAPI 3.1 configuration YAML file. The reactor emulates a wide-scanning CouchDB instance using raw inbuilt trustless protocols: SLSA-attested builds, Merkle-traced graph scans via OrbitScanner, append-only ISAMCursor for schema logs, and no external dependencies (pure C++20/cpp2 with httplib server on port 8080). Admin party mode (no auth), Futon-like CRUD via OpenAPI routes, viewserver emulation via ISAM queries, tiny petshop demo database (sample JSON docs for pets/orders in ISAM), all turn-key and trustless. The OpenAPI YAML (specs/openapi_config.yaml) defines routes, schemas, and scanning endpoints, loaded at runtime for dynamic protocol enforcement.

Checkpoints are grouped into phases:

- **Phase 1: Environment & Build Setup (1-30)**
- **Phase 2: OpenAPI YAML Configuration (31-50)**
- **Phase 3: Orbit Reactor Build & Trustless Attestation (51-70)**
- **Phase 4: Petshop Demo DB in ISAM (71-90)**
- **Phase 5: OpenAPI Routes & Protocol Integration (91-110)**
- **Phase 6: Viewserver Emulation & CRUD Operations (111-130)**
- **Phase 7: Wide Scanning & Raw Trustless Protocols (131-145)**
- **Phase 8: Launch, Verification & Teardown (146-150)**

Assumes Unix-like environment (macOS/Linux), project base /Users/jim/work/cppfort. No external CouchDB; all via reactor's inbuilt emulation.

## Phase 1: Environment & Build Setup (1-30)

1. Verify workspace: cd /Users/jim/work/cppfort && ls src/ mlir/ specs/ docs/.
2. Check OS: uname -s returns Darwin or Linux.
3. Install compiler: brew install gcc (for g++-13 with C++20).
4. Verify g++: g++-13 --version supports -std=c++20.
5. Install Ninja: brew install ninja.
6. Install httplib: Ensure src/ includes httplib header (git submodule or download).
7. Install nlohmann/json: Download single-header to src/.
8. Install cosign for SLSA: brew install sigstore/cosign/cosign.
9. Verify cosign: cosign version.
10. Install cppfront: Download latest to tools/cppfront.
11. Verify cppfront: ./tools/cppfront --version.
12. Set up build.ninja: Ensure targets for reactor, scanner (SLSA deps with .hash files).
13. Create specs/ dir: mkdir -p specs.
14. Git init if needed: git init && git add . for Merkle baseline.
15. Check ports: lsof -i :8080 (free for reactor).
16. Environment vars: export CPP20_STD=20.
17. Log dir: mkdir -p logs.
18. Data dir for ISAM: mkdir -p data/isam.
19. Backup src/: cp -r src/ src.backup.
20. Verify Merkle rules in build.ninja: grep -q sha256 build.ninja.
21. Install jthread support: C++20 native.
22. Clean build: rm -f src/*.o src/reactor.
23. Test compile flag: g++-13 -std=c++20 -c -o /dev/null -x c++ - <<<'int main(){}'.
24. VSCode setup: Open project, ensure cpp2 syntax if extension available.
25. Baseline hash: sha256sum src/stage3_couchdb_reactor.cpp2 > docs/reactor.merkle.
26. Check ISAM deps: ls src/stage3_isam_cursor.cpp2.
27. Orbit deps: ls src/quic_orbit.cpp2 src/orbit_scanner.cpp2.
28. MLIR optional: If integrated, ls mlir/lib/Transforms/Lowering.cpp.
29. No external deps: Verify no shell scripts, pure Ninja.
30. Pre-build test: ninja -n (dry run no errors).

## Phase 2: OpenAPI YAML Configuration (31-50)

31. Create specs/openapi_config.yaml: Base template with openapi: 3.1.0.
32. Add info: title: "Orbit CouchDB Reactor", version: "1.0", description: "Trustless OpenAPI-fed reactor".
33. Servers: url: <http://localhost:8080>, description: "Local orbit reactor".
34. Paths: /health GET: summary "Health check", responses 200.
35. /_all_dbs GET: Emulate CouchDB list dbs.
36. /petshop POST: Create db, body schema for db creation.
37. /petshop/_all_docs GET: List docs, query params limit/include_docs.
38. /petshop/{docid} GET/PUT/DELETE: CRUD ops.
39. /scan POST: Trigger wide orbit scan, body for targets.
40. /_viewserver/{type} GET: Emulate viewserver info.
41. Schemas: Pet: type object, properties name string, status enum[available,pending,sold].
42. Order: petId integer, quantity integer, status enum.
43. SecuritySchemes: none (admin party).
44. Components: Add ISAM query schema for views.
45. Tags: group by db, scan, crud.
46. Validate YAML: Use online validator or python -c "import yaml; yaml.safe_load(open('specs/openapi_config.yaml'))".
47. Add trustless: Extension for Merkle root in responses.
48. Scanning endpoint: /orbit/scan with params depth, merkle_verify.
49. Futon proxy: /_utils GET redirect to OpenAPI docs or static.
50. Save & hash: sha256sum specs/openapi_config.yaml > docs/yaml.merkle.

## Phase 3: Orbit Reactor Build & Trustless Attestation (51-70)

51. cd src/.
52. Transpile cpp2: ./../tools/cppfront stage3_couchdb_reactor.cpp2 -o reactor.cpp.
53. Include YAML loader: Ensure nlohmann/json parses specs/openapi_config.yaml.
54. Build: ninja reactor (or g++-13 -std=c++20 -O0 -I. reactor.cpp src/stage3_isam_cursor.cpp src/quic_orbit.cpp -o reactor -lhttplib -lpthread -lcrypto).
55. SLSA attest: cosign sign --yes -f reactor.sha256 reactor.
56. Verify binary: file reactor (ELF x86_64).
57. Config load: Edit reactor.cpp2 if needed for YAML path: specs/openapi_config.yaml.
58. Integrate orbit: Ensure ReactorTransition links OrbitScanner for scans.
59. ISAM init: data/isam as storage, append-only mode.
60. OpenAPI flag: -DOPENAPI_YAML_CONFIG.
61. Port 8080: Hardcode or env HTTP_PORT=8080.
62. Admin party: No auth middleware in routes.
63. Trustless protocols: Enforce Merkle on all doc ops via ISAM.
64. Run dry: ./reactor --dry-run (if implemented, load YAML no start).
65. Health proxy: Routes to ISAM status.
66. Log setup: reactor.log with info level.
67. Stop build: rm reactor.
68. Clean rebuild: ninja clean && rebuild.
69. Test proxy: If run, curl localhost:8080/_all_dbs (post-build).
70. Document: Update docs/build_reactor.md with YAML steps.

## Phase 4: Petshop Demo DB in ISAM (71-90)

71. Start reactor temp: ./reactor &.
72. Create petshop: curl -X PUT <http://localhost:8080/petshop> -H "Content-Type: application/json".
73. Verify: curl <http://localhost:8080/petshop> (200 OK, ISAM init).
74. Add pet doc: curl -X POST <http://localhost:8080/petshop> -d '{"_id":"pet1","name":"Fido","status":"available"}'.
75. Add order: curl -X POST ... -d '{"_id":"order1","petId":1,"quantity":1,"status":"placed"}'.
76. Add user: curl -X POST ... -d '{"_id":"user1","username":"john","email":"<john@example.com>"}'.
77. Tiny demo: Add 7 more pets, 4 orders, 2 users via script or curls.
78. Bulk: Prepare demos/petshop_tiny.json, curl -X POST --data-binary @demos/petshop_tiny.json <http://localhost:8080/petshop/_bulk_docs>.
79. List docs: curl <http://localhost:8080/petshop/_all_docs?limit=10>.
80. Trustless log: Check data/isam/ for append entries with Merkle.
81. Replication emu: curl -X PUT <http://localhost:8080/_replicator> (stub).
82. View design: curl -X PUT <http://localhost:8080/petshop/_design/pets> -d '{"views":{"available":{"map":"function(doc){if(doc.status==\"available\")emit(doc._id,doc);}"}}}'.
83. Query view: curl <http://localhost:8080/petshop/_design/pets/_view/available>.
84. Update: curl -X PUT <http://localhost:8080/petshop/pet1> -d '{"_id":"pet1","status":"sold"}'.
85. Delete: curl -X DELETE <http://localhost:8080/petshop/pet1> -H "If-Match: rev".
86. Compact ISAM: curl -X POST <http://localhost:8080/petshop/_compact> (LSM compaction).
87. Backup: curl <http://localhost:8080/petshop/_all_docs> > docs/petshop_isam.json.
88. Restore: Delete db, curl -X PUT /petshop, bulk post backup.
89. Size: du -h data/isam/petshop (tiny <1MB).
90. Merkle trace: sha256sum data/isam/*.db > docs/isam.merkle.

## Phase 5: OpenAPI Routes & Protocol Integration (91-110)

91. Load YAML: Restart reactor, check logs for "Loaded openapi_config.yaml".
92. Generate spec: curl <http://localhost:8080/openapi.json> (matches YAML).
93. Validate: Version 3.1.0, paths as defined.
94. Pet routes: GET /pets lists from ISAM, POST creates with validation.
95. Order routes: Similar, /orders/{id}.
96. Scan route: POST /scan body {"target":"petshop"}, triggers orbit.
97. Viewserver route: GET /_viewserver/erlang/_info returns emu info.
98. Security: No schemes, all open.
99. Responses: All JSON, 2xx success, Merkle in headers.
100. Errors: 400/404 with OpenAPI-defined.
101. CORS: * enabled in reactor.
102. Rate: Inbuilt none for demo.
103. YAML update: Edit specs/openapi_config.yaml, restart reactor.
104. Lint YAML: Ensure no errors.
105. Runtime load: Reactor parses YAML for dynamic routes.
106. Test GET /pets: Returns array of pets.
107. POST /pets: 201 created, auto-rev.
108. No auth: No headers req.
109. Extend YAML: Add /trustless/verify endpoint.
110. Export: curl <http://localhost:8080/openapi.json> > docs/runtime_spec.json.

## Phase 6: Viewserver Emulation & CRUD Operations (111-130)

111. Emu viewserver: Routes to ISAM query_server stub.
112. Info: curl <http://localhost:8080/_viewserver/erlang/_info> (200).
113. Design doc: PUT /petshop/_design/views with map-reduce JS emu in reactor.
114. Query: GET /petshop/_design/views/_view/by_status?key="available".
115. Reduce: Add _count, query with group=true.
116. Futon emu: GET /_utils returns HTML or OpenAPI UI (swagger if integrated).
117. Browser: <http://localhost:8080/_utils> shows CRUD form.
118. Create UI: Form post to /petshop new doc.
119. Edit: GET /petshop/{id}, form PUT.
120. Delete UI: Button DELETE.
121. View UI: List views, run queries.
122. DB stats: GET /petshop stats disk/docs.
123. Repl UI: Form for _replicator docs.
124. No login: Direct access.
125. Export UI: Download _all_docs.
126. Import: Upload JSON to _bulk_docs.
127. Logs: tail logs/reactor.log for queries.
128. Perf: 100 queries <1s total.
129. Teardown view: DELETE /petshop/_design/views.
130. CRUD chain: Create, update, delete, verify ISAM append.

## Phase 7: Wide Scanning & Raw Trustless Protocols (131-145)

131. Orbit feed: POST /scan {"dbs":["petshop"]}, triggers OrbitScanner.
132. Config: YAML scan endpoint params for poll=5s, SHA-256.
133. Traces: ISAM appends scan events with Merkle.
134. Wide: Scans all ISAM dbs, emits graph to MLIR if integrated.
135. SLSA: cosign verify reactor.
136. Protocols: Raw inbuilt - no cosign shell, pure Ninja .hash.
137. Root compare: Pre/post Merkle on ISAM files.
138. Attest: Reactor signs doc changes with internal key.
139. Cursor: GET /isam/query for append log.
140. Threads: Concurrent scans, ISAM thread-safe.
141. Quic: If enabled in YAML, /quic/scan secure.
142. Anomaly: Scan detects schema mismatches.
143. Report: /scan returns JSON with traces.
144. YAML protocol: Define trustless in components/schemas.
145. Verify raw: All ops local, no net except localhost, attested hashes.

## Phase 8: Launch, Verification & Teardown (146-150)

146. Full launch: ninja reactor && ./reactor (loads YAML, starts 8080).
147. E2E: POST pet, scan, query view, CRUD via routes/UI.
148. Load: 100 curls to /pets concurrent.
149. Teardown: pkill reactor, rm -rf data/isam/petshop.
150. Clean: ninja clean, logs clear, no orphans, Merkle verified.
