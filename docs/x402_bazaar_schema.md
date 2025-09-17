# X.402 Bazaar Schema Specification

## Overview

The X.402 Bazaar Schema defines the data exchange protocol and marketplace architecture for the cppfort transpiler ecosystem. This schema enables decentralized exchange of compiled artifacts, MLIR modules, and orbit events through channelized mediation.

## Schema Version: 1.0.0

### Base Message Format (ASN.1 Notation)

```asn1
BazaarMessage ::= SEQUENCE {
    messageId         OCTET STRING (SIZE(32)),     -- SHA-256 hash
    timestamp         GeneralizedTime,
    channelLayer      INTEGER (1..7),              -- L1-L7 layers
    messageType       MessageType,
    payload          CHOICE {
        orbitEvent    OrbitEventPayload,
        mlirModule    MLIRModulePayload,
        artifact      CompiledArtifact,
        attestation   SLSAAttestation,
        transaction   MarketTransaction
    },
    signature        OCTET STRING OPTIONAL
}

MessageType ::= ENUMERATED {
    orbit-event(0),
    mlir-module(1),
    compiled-artifact(2),
    slsa-attestation(3),
    market-transaction(4),
    channel-mediation(5)
}
```

## Channel Layer Definitions

### L1: AST Events (Grammar Layer)
```yaml
L1_ast:
  type: "grammar_events"
  schema:
    - event_type: ["open_orbit", "close_orbit", "assign", "return", "struct", "func"]
    - position: integer
    - verbatim: string
    - parent_hash: sha256
  mediation: "push_only"
  capacity: 10000
```

### L2: Parse Events (Semantic Layer)
```yaml
L2_parse:
  type: "semantic_analysis"
  schema:
    - construct: ["alias_def", "struct_def", "func_def", "template_param"]
    - identifier: string
    - params: array<string>
    - merkle_leaf: sha256
  mediation: "bidirectional"
```

### L3: Orbit Roots (Verification Layer)
```yaml
L3_orbit:
  type: "merkle_verification"
  schema:
    - orbit_root: sha256
    - parent_chain: sha256
    - events_count: integer
    - attestation: optional<slsa_attestation>
  mediation: "pull_verify"
```

### L4: MLIR Lowering (Transformation Layer)
```yaml
L4_mlir:
  type: "intermediate_representation"
  schema:
    - module_name: string
    - dialect: ["ccek", "async", "func", "arith"]
    - operations: array<mlir_op>
    - lowering_pass: string
  mediation: "transform_queue"
```

### L5: Reactor Events (Execution Layer)
```yaml
L5_couch:
  type: "reactor_execution"
  schema:
    - symbol: string
    - orc_address: pointer
    - execution_result: variant
    - reactor_state: ["loaded", "executing", "complete", "failed"]
  mediation: "async_callback"
```

### L6: Marketplace (Exchange Layer)
```yaml
L6_bazaar:
  type: "artifact_exchange"
  schema:
    - artifact_id: uuid
    - producer: public_key
    - consumer: public_key
    - price: decimal
    - license: ["MIT", "Apache2", "GPL3", "proprietary"]
    - artifact_hash: sha256
  mediation: "atomic_swap"
```

### L7: Governance (Consensus Layer)
```yaml
L7_governance:
  type: "protocol_consensus"
  schema:
    - proposal_id: uuid
    - vote_weight: decimal
    - quorum_threshold: decimal
    - execution_block: integer
  mediation: "consensus_broadcast"
```

## Orbit Event Structure

```json
{
  "kind": "string",
  "name": "string",
  "params": ["string"],
  "pos": "uint64",
  "verbatim": "string",
  "level": "L1-L7",
  "parentHash": "sha256",
  "merkleProof": {
    "root": "sha256",
    "siblings": ["sha256"],
    "index": "integer"
  }
}
```

## Market Transaction Protocol

### Offer Message
```json
{
  "type": "offer",
  "artifact": {
    "type": "mlir_module",
    "dialect": "ccek",
    "hash": "sha256",
    "size": 102400,
    "operations": 256
  },
  "terms": {
    "price": "0.001",
    "currency": "cycles",
    "expiry": "2025-01-01T00:00:00Z",
    "license": "MIT"
  },
  "producer": {
    "id": "ed25519_public_key",
    "reputation": 0.95,
    "attestation": "slsa_level_3"
  }
}
```

### Accept Message
```json
{
  "type": "accept",
  "offer_id": "uuid",
  "payment": {
    "amount": "0.001",
    "currency": "cycles",
    "proof": "payment_hash"
  },
  "consumer": {
    "id": "ed25519_public_key",
    "delivery_channel": "L5_couch"
  }
}
```

## ISAM Integration

### Append-Only Log Entry
```
BAZAAR:<timestamp>:<channel>:<message_id>:<hash>
```

### Query Format
```sql
SELECT * FROM isam_log
WHERE kind = 'BAZAAR'
  AND level = 'L6'
  AND timestamp > '2025-01-01'
ORDER BY timestamp DESC
LIMIT 100;
```

## Channelized Mediation Flow

```mermaid
graph TD
    A[L1: Grammar Event] -->|push| B[Channel Queue]
    B -->|pop| C[L2: Parse]
    C -->|transform| D[L3: Verify]
    D -->|queue| E[L4: MLIR Lower]
    E -->|execute| F[L5: Reactor]
    F -->|exchange| G[L6: Bazaar]
    G -->|consensus| H[L7: Governance]
    H -->|feedback| A
```

## Security Considerations

### Authentication
- All messages MUST be signed with Ed25519 keys
- Public keys registered in L7 governance layer
- Reputation scores maintained in ISAM

### Authorization
- Channel access controlled by capability tokens
- Hierarchical permissions (read/write/execute)
- Rate limiting per producer

### Attestation
- SLSA Level 3 required for critical artifacts
- Cosign signatures for all binary artifacts
- Merkle proofs for all orbit events

## Implementation Notes

### Channel Capacity
- L1-L3: 10,000 events buffered
- L4-L5: 1,000 operations queued
- L6-L7: 100 transactions pending

### Timeout Values
- Channel pop: 10ms
- Transform operation: 100ms
- Reactor execution: 1000ms
- Market transaction: 30s
- Governance vote: 24h

### Error Handling
- Failed mediation: retry with exponential backoff
- Channel overflow: spill to ISAM
- Invalid attestation: reject and log
- Timeout: cancel and refund

## Example Usage

### Producer Registration
```cpp
BazaarProducer producer("ed25519_private_key");
producer.register(L6_channel);
producer.offer(mlir_module, terms);
```

### Consumer Purchase
```cpp
BazaarConsumer consumer("ed25519_private_key");
auto offers = consumer.search("ccek_dialect", L6_channel);
consumer.accept(offers[0], payment_proof);
auto artifact = consumer.receive(L5_channel);
```

### Channel Mediation
```cpp
scanner.pushToL1(orbit_event);
// Automatic mediation through L2-L5
if (scanner.popFromL6(bazaar_event)) {
    process_market_transaction(bazaar_event);
}
```

## Compliance

This schema complies with:
- ITU-T X.402 Message Handling Systems
- SLSA Framework v1.0
- Cosmos SDK IBC Protocol
- IPFS Content Addressing
- OpenAPI 3.0 Specification

## Version History

- **1.0.0** (2025-01): Initial X.402 Bazaar Schema
- **0.9.0** (2024-12): Channel mediation protocol
- **0.8.0** (2024-11): MLIR integration layer

## References

- [ITU-T X.402](https://www.itu.int/rec/T-REC-X.402)
- [SLSA Framework](https://slsa.dev)
- [MLIR Dialects](https://mlir.llvm.org/docs/Dialects/)
- [Cosmos IBC](https://docs.cosmos.network/main/ibc)