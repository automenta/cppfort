# CouchDB OpenAPI Reactor Documentation

## Overview
Internal OpenAPI reactor implementation for CouchDB compatibility layer with orbit-based parsing and reactor event system.

## Architecture

### Core Components

1. **OrbitOnlyReactor** (`src/main/cpp/orbit_only_openapi_server.cpp2`)
   - Parses ALL formats through orbits (no external libraries)
   - Implements positive curl success bootstrapping criterion
   - Reactor holds ALL orbits from ALL stages
   - WE ARE PARSING ALL FORMATS AND PROTOCOLS WE USE IN ORBITS ALONE

2. **CouchDBReactor** (`src/main/cpp2/stage3_couchdb_reactor.cpp2`)
   - Full OpenAPI3-compliant facade for CouchDB 1.7.2
   - Supports docs, views, replication, MapReduce with SLSA attestation
   - Transport protocols: QUIC, HTTP/1-3, IPFS with libp2p peers
   - Integrates with OrbitReactor for channelized ops (PUT/GET/VIEW/MAPREDUCE)

### Default Petshop Demo Database

```yaml
# Default petshop database on startup
database: petshop
admin_party: true  # No auth required initially

collections:
  pets:
    - {_id: "dog-1", type: "dog", name: "Rex", breed: "German Shepherd", age: 3}
    - {_id: "cat-1", type: "cat", name: "Whiskers", breed: "Persian", age: 2}
    - {_id: "bird-1", type: "bird", name: "Tweety", species: "Canary", color: "yellow"}

  owners:
    - {_id: "owner-1", name: "Alice", pets: ["dog-1"]}
    - {_id: "owner-2", name: "Bob", pets: ["cat-1", "bird-1"]}

  inventory:
    - {_id: "food-1", product: "Dog Food", brand: "Purina", quantity: 50}
    - {_id: "food-2", product: "Cat Food", brand: "Whiskas", quantity: 30}
    - {_id: "toy-1", product: "Squeaky Bone", price: 9.99, in_stock: true}

views:
  by_type:
    map: |
      function(doc) {
        if (doc.type) {
          emit(doc.type, 1);
        }
      }
    reduce: "_count"

  pets_by_owner:
    map: |
      function(doc) {
        if (doc.pets) {
          doc.pets.forEach(function(pet) {
            emit(doc.name, pet);
          });
        }
      }
```

## Bootstrapping Process

### Positive Curl Success Criterion
- Bootstrap completes after 3 successful curl responses
- Each successful HTTP response increments `curl_success_count`
- When `curl_success_count >= 3`, `bootstrap_complete = true`

### Startup Sequence
1. Start in admin party mode (no authentication)
2. Create petshop database automatically
3. Load default demo data
4. Begin accepting requests
5. Complete bootstrap after 3 successful responses

## API Endpoints

### Core CouchDB API
- `GET /` - Welcome/status
- `GET /_all_dbs` - List all databases
- `GET /_orbits` - Orbit status (custom)
- `GET /petshop` - Database info
- `GET /petshop/_all_docs` - List all documents
- `GET /petshop/{doc_id}` - Get document
- `PUT /petshop/{doc_id}` - Create/update document
- `DELETE /petshop/{doc_id}` - Delete document
- `GET /petshop/_design/{ddoc}/_view/{view}` - Query view

### OpenAPI 3.0 Specification
```yaml
openapi: 3.0.0
info:
  title: CouchDB Orbit Reactor API
  version: 1.0.0
  description: Orbit-based CouchDB compatible API with petshop demo

servers:
  - url: http://localhost:5984
    description: Default CouchDB port

paths:
  /:
    get:
      summary: Server welcome/status
      responses:
        200:
          content:
            application/json:
              schema:
                type: object
                properties:
                  couchdb:
                    type: string
                    example: "Welcome"
                  orbit_only:
                    type: boolean
                  all_orbits_count:
                    type: integer
                  bootstrap_complete:
                    type: boolean

  /petshop:
    get:
      summary: Get petshop database info
      responses:
        200:
          content:
            application/json:
              schema:
                type: object
                properties:
                  db_name:
                    type: string
                  doc_count:
                    type: integer
                  update_seq:
                    type: string
```

## Storage Implementation

### ISAM Storage
- Block-based tail-packed ISAM for varchars
- ISAMCursor virtualization via VFS/mmap
- Backward packing relocation for cheap GC
- Moves records into deleted gaps without full reorg

### Orbit Event System
- All parsing through orbit scanner events
- No external YAML/JSON libraries
- Protocol deduction via orbit patterns
- Event logging for backward reconstruction

## Testing

### Bootstrap Test
```bash
./test_main
# Output:
# 🚀 Testing Orbit-Only Bootstrap Criterion
# WE ARE PARSING ALL FORMATS AND PROTOCOLS WE USE IN ORBITS ALONE
# Curl success #1
# Curl success #2
# Curl success #3
# ✅ BOOTSTRAP COMPLETE after 3 positive curl successes!
# ✨ Reactor holding ALL orbits from ALL stages
```

### Petshop Demo Queries
```bash
# List all pets
curl http://localhost:5984/petshop/_design/main/_view/by_type?key="pet"

# Get specific pet
curl http://localhost:5984/petshop/dog-1

# Find pets by owner
curl http://localhost:5984/petshop/_design/main/_view/pets_by_owner?key="Alice"
```

## Integration Points

### Stage3 CouchDB Reactor
- `logOrbitEvent()` - Central event logging
- `sendOrbitBytes()` - Protocol routing
- `mapOpenAPISchemaOrbits()` - YAML→OpenAPI→JSON chain
- `putDocumentOrbit()` - Document persistence
- `qualityScanner()` - Orbit deduplication

### Orbit Scanner
- Lexer-free event capture
- Pattern matching for protocols
- Wide scanner for concurrent parsing
- Integration with ISAMCursor for persistence

## Configuration

### Environment Variables
```bash
COUCHDB_ADMIN_PARTY=true  # Start without auth
COUCHDB_PORT=5984         # Default port
COUCHDB_DEMO_DB=petshop   # Auto-create demo database
ORBIT_ONLY=true           # Use orbit-only parsing
```

### Build Configuration
```ninja
# build.ninja entry for reactor
build reactor: cxx src/main/cpp/orbit_only_openapi_server.cpp2
  flags = -std=c++23 -fcoroutines
  includes = -I src/main/cpp -I src/main/cpp2
```

## Notes

- **Admin Party**: Starts with no authentication for ease of development
- **Auto-creation**: All databases, tables, ISAMs created on-demand
- **No External Deps**: All parsing through orbits, no yaml-cpp/nlohmann
- **CAS Separation**: Merkle chains separate from orbit events
- **main() Chain**: Single main() gets longest CAS chain for reconstruction