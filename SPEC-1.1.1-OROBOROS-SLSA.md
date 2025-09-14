## SPEC 1.1.1 — Oroboros SLSA: CouchDB Cursor K/V ↔ Content-Addressed Sidechain Mapping

Summary
-------
This document defines the "Oroboros SLSA" (supply-chain, ledger, sync architecture) pattern tailored for the Spec-1.1.1 project. It describes a deterministic mapping and synchronization model between CouchDB-like key/value stores (including attachments), content-addressed systems (IPFS), and versioned sidechains using deterministic patch-based VCS (pijul) and Git. The goal is to make Git-syncable the CouchDB K/V+attachments model and to provide verifiable sidechain validation material suitable for SLSA-style provenance and reproducible builds.

Goals / Non-Goals
-----------------
- Goal: Provide a deterministic, auditable mapping from CouchDB documents + attachments into a content-addressed store and a deterministic patch stream usable as sidechain validation (pijul/Git).
- Goal: Define adapters and Cursor contract so the CouchDB cursor abstraction used in the codebase (see `src/baby_pandas.rs`, `litrebike` CouchDB cursor) can be used as the canonical K/V window over which sync is defined.
- Goal: Support multiple transport/adaptor targets: CouchDB, IPFS (m2m), eBPF view servers (userspace read-paths), and a liburing-like backing store for efficient streaming.
- Non-Goal: Implement the full runtime here. This is a spec and mapping guide with minimal deterministic algorithms and verification checks.

Contract (2–4 bullets)
----------------------
- Inputs: a sequence of CouchDB change events (doc id, revision, JSON body, [optional] attachments metadata + blob), and a Cursor interface that yields stable sorted K/V windows.
- Outputs: (1) content-addressed blobs (CID/sha256) stored in IPFS or local CAS; (2) deterministic patch stream (pijul patches) representing document edits; (3) a Git mirror for human/tooling consumption containing reconstructed trees and provenance metadata.
- Error modes: missing attachment blobs, non-deterministic serialization ordering, transient network errors on push to IPFS/Git — each must be detectable via digests and logged into an append-only local ledger (Ouroboros ring buffer).

Design Overview
---------------
1) Cursor as Canonical Window
   - The system treats a Cursor (the CouchDB cursor abstraction from the repo) as the canonical iterator over K/V state. A Cursor yields deterministic tuples: (id: String, rev: String, body: JSON-normalized-by-spec, attachments: [AttachmentMeta]).
   - Cursor must ensure stable ordering (lexicographic on id, then rev timestamp) and deterministic JSON canonicalization (see Data Encoding).

2) Attachment Handling
   - Each attachment is read as a byte stream and converted to a content-addressed blob: CID := sha256(blob) encoded (or multihash) and optionally stored on IPFS or in the local CAS.
   - Attachment metadata in the document is replaced with a small header referencing the CID and size. The original CouchDB attachment name and content-type are preserved in metadata.

3) Deterministic Serialization (Data Encoding)
   - All JSON documents are canonicalized with the following deterministic recipe:
     * Keys sorted lexicographically by codepoint.
     * Numbers normalized to minimal decimal form (no trailing zeros, consistent exponent rules).
     * Strings encoded in UTF-8; binary attachments are represented by CID placeholders only.
     * Arrays preserved order.
   - Canonicalized bytes = UTF-8 serialized canonical JSON + newline; digest = sha256(canonicalized bytes).

4) Pijul Patch Stream as Sidechain
   - Each canonicalized update to a doc is represented by a deterministic pijul patch (or an equivalent textual patch format). Pijul is chosen for its commutative/patch-theory properties enabling deterministic replay across replicas.
   - Patch identity = sha256(patch bytes) and patch ordering is established by Cursor window + doc-revision monotonicity.
   - The patch stream is stored locally as a signed append-only sequence. Each entry: {patch-id, prev-id, doc-id, rev, digest(canonical-doc), attachments:[CIDs], timestamp, origin-meta, signature}

5) Git Mirror and Sidechain Validation Material
   - A lightweight Git mirror is produced for human tooling: top-level tree represents a snapshot of documents by id, each as a file containing canonical JSON and a metadata header with the revision and attachment CIDs. Commits are deterministic conversions of patch-group windows.
   - For stronger determinism and compact validation, an optional pijul repository is produced in parallel. The pijul sidechain contains the same patches in the same deterministic order. Git serves as a compatibility view; pijul serves as authoritative patch algebra material.

6) IPFS M2M replication
   - Blobs (attachments) and canonicalized document bytes are stored on IPFS (or other CAS) as CIDs. Document records reference CIDs. IPFS provides M2M distribution and an external discoverable content-address.

7) eBPF/View Servers and Backing Store
   - Userspace eBPF JIT view servers provide high-performance read-paths over the content-addressed store. They consume the same CIDs and the patch stream to build in-memory indexed views.
   - Backing store (liburing/mmap-like) provides efficient streaming of attachment bytes into the CAS and direct zero-copy consumption for view servers.

Data model (concrete types)
---------------------------
- CanonicalDocument {
    id: String,
    rev: String,
    body: String, // canonical JSON bytes (UTF-8)
    digest: String, // sha256 of body
    attachments: [{name, cid, size, content_type}]
  }

- PatchEntry {
    patch_id: String, // sha256(patch_bytes)
    prev_patch_id: Option<String>,
    doc_id: String,
    rev: String,
    doc_digest: String,
    attachments: [String], // list of CIDs
    timestamp: u64,
    origin: String,
    signature: Option<String>
  }

API & Adapter Contracts
-----------------------
- Cursor contract (required methods)
  * fn seek(&mut self, id: &str) -> Result<(), CursorError>
  * fn next(&mut self) -> Option<CanonicalDocument>
  * fn window(&self, limit: usize) -> Vec<CanonicalDocument> // deterministic slice

- Adapter responsibilities
  * CouchDB adapter: read change feeds, download attachments, produce CanonicalDocument.
  * IPFS adapter: add blobs, return CIDs; optionally pin per policy.
  * CAS adapter: store canonical doc bytes and attachments and expose digest lookups.
  * Git adapter: convert patch windows to deterministic commits.
  * Pijul adapter: convert patches to pijul-formatted patches and append to sidechain store.

Pijul deterministic mapping (how-to)
----------------------------------
1) Patch extraction: for every Cursor document change, diff previous canonical bytes → produce a minimal JSON patch (RFC 6902-like or pijul-native textual representation). The diff algorithm must be deterministic and stable (algorithm choice documented; e.g., ordered-key JSON diff with stable chunking).
2) Patch normalization: normalize whitespace and metadata; compute patch bytes deterministically.
3) Pijul import: ingest patch bytes into a pijul repository using the deterministic importer. The importer must set author/time metadata predictably or accept the recorded timestamp as canonical. Each pijul patch yields a patch-id.
4) Sidechain validation: validators verify that applying the sequence of pijul patches to an initial baseline rebuilds the canonicalized documents and yields digests that match the recorded doc_digest values.

Security & SLSA Mapping
-----------------------
- Provenance: every produced artifact (CID, patch, commit) must be accompanied by provenance metadata: origin (hostname, CouchDB node id), timestamp, local signer (key id), and digest.
- Signing: the append-only patch ledger must be optionally signed with a repository key for non-repudiation. Signatures are small (e.g., ed25519) and stored alongside the PatchEntry.
- Build reproducibility: When artifacts are used to produce build inputs, the build system ingests canonical doc bytes and attachment CIDs. The SLSA provenance model records exact inputs (CIDs, patch IDs) and build commands to enable reproducible verification.

Verification & Validation
-------------------------
- Local validation: canonicalization and digest checks for every Cursor-output doc. Attachments validated on read by CID.
- Sidechain validation: given pijul patch stream, apply patches to baseline and assert resulting doc digests match recorded digests.
- Cross-check: Git mirror commits must map 1:1 to patch windows; compute commit-tree digest and check equality with a ledger entry.

Edge cases and resilience
------------------------
- Attachments missing from CouchDB: hold a tombstone record and mark PatchEntry with status=MISSING_ATTACHMENT. Retry logic pins to CAS/IPFS when available.
- Non-deterministic sources (timestamps, random fields): spec requires removing or canonicalizing non-deterministic fields into a separate metadata bag excluded from patch generation, or normalized into canonical form.
- Conflicts: concurrent edits map to divergent patch streams. Pijul's algebraic properties permit commutative merging; the system records merges as explicit patches with merge metadata.

Quality gates & Tests
---------------------
- Unit tests:
  * canonicalization round-trip (input JSON → canonical bytes → digest → parse back)
  * attachment CID round-trip (blob → CID → retrieve blob)
  * deterministic pijul import (same changes produce same patch-id across runs)
- Integration tests:
  * CouchDB change stream → Cursor → patch stream → pijul apply → verify doc digests
  * Git mirror generation from a patch window → deterministic commit hash

Implementation plan (phased)
----------------------------
Phase 1 — Spec + canonicalizer
  - Implement canonical JSON serializer and a Cursor adaptor wrapper.
  - Add CAS abstraction and attachment CID generator.
Phase 2 — Patch extraction + local ledger
  - Implement deterministic JSON diff → patch bytes.
  - Implement small append-only patch ledger with signing.
Phase 3 — Pijul & Git adapters
  - Add deterministic importer for pijul, and Git mirror generator.
Phase 4 — IPFS and eBPF view servers
  - Add IPFS pinning adapter; add eBPF-backed view server prototype (userspace/ebpf crate) that consumes CIDs and patch stream to build high-performance indices.

References and notes
-------------------
- The cursor abstraction documented in `src/baby_pandas.rs` and `src/indexed.rs` is the intended canonical Cursor. Museum artifacts and the `userspace/ebpf` crate provide implementation stubs for view server and backing-store integration.

Open questions / decisions
-------------------------
- Choose canonical multihash/CID encoding (sha256 vs blake3) across project; recommendation: sha256 for immediate compatibility, allow pluggable hash function in CAS adapter.
- Decide exact deterministic JSON number formatting rules; recommend strict minimal decimal formatting and canonical exponent rules.

Appendix: Example flow
----------------------
1) Cursor yields doc: {"_id":"user:42","_rev":"3-abc","name":"A","avatar": {"_attachment":"avatar.png"}}.
2) Attachment read → blob; CID=sha256(blob). Store to CAS or IPFS.
3) Create CanonicalDocument with body canonicalized and `attachments` listing `{name:"avatar.png", cid:CID, size:1234, content_type:"image/png"}`.
4) Compute digest; emit PatchEntry derived from diff(previous_body, body).
5) Append PatchEntry to patch ledger and import patch into pijul and Git mirror.

-- end
