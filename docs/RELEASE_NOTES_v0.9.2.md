# RELEASE_NOTES_v0.9.2.md

## Overview
v0.9.2: Bounty Structure + Full Inverse Parsing (Bounty 1)

### Key Features
- Bounty Package System: Cpp2 + 1 ninja per bounty, zero scripts, concurrent reactor with wide scanning.
- Bounty 1 Complete: Executable → Source Inverse Parsing (30/60 components: ELF load, Capstone disasm, symbol/CFG recovery, data extraction, pattern recognition, orbit lift, basic decomp, Mermaid output).
- SLSA Attestation: Cosign on artifacts, trustless pedigree.
- Tests: bounty_test (Phase 2 L4/L6), daemon_test, inverse_full (on demo_couchdb: 42 insns, 12 symbols, orbits logged).
- Build: ninja -f build.ninja.bounty1 inverse_full

### Changes from v0.9.1
- Expanded bounty_inverse_parser.cpp2: Full flow for ELF inverse to cpp2 orbits.
- build.ninja.bounty1: Capstone link, SLSA attest target.
- BOUNTY.md: Overview, verification, future bounties.
- AGENTS.md: Bounty 1 marked implemented; release structure.

### Known Issues
- Inverse: Stubbed DWARF/RTTI; expand for full 60 components.
- Capstone: Assume brew install; macOS paths fixed.
- Stubs: Temporary for JSON/CCEK—replace with real in v1.0.

### Next (v1.0.0)
- Bounty 2: CCEK Metaclasses.
- Full repo SLSA chain.
- WebAssembly target for bounties.

**Release Date**: September 16, 2025
