# Merkle Manifest Generator README

## Overview
The `generate_merkle_manifest.py` tool creates a content-addressable Merkle manifest for directories, enabling trustless verification of artifacts in SLSA3+ workflows. It computes SHA-256 digests per file, builds a binary Merkle tree (pairwise hashing, duplicate last leaf if odd), and outputs canonical JSON with provenance metadata. This supports self-hosting legitimacy by attesting builds/reproducibility without external deps.

Designed for integration with the HRM harness: After training/build, generate manifests over outputs (HDF5 datasets, mlpackages, parse events) and store in Organ buffer for tamper-proof provenance.

## Usage
Run from repo root:

```bash
python3 HRM/tools/generate_merkle_manifest.py [ROOT_DIR] [OPTIONS]
```

### Core Options
- `ROOT_DIR` (default: `.`): Directory to manifest (e.g., `HRM/dataset/cpp2_harness` for artifacts).
- `--output, -o MANIFEST.json`: Output path (default: `merkle_manifest.json`).
- `--exclude PATTERN` (repeatable): Skip paths (prefix match, e.g., `--exclude .git --exclude venv`).

### Provenance & SLSA
- `--builder-id ID`: Builder (default: `$USER`, e.g., `hrm-train-v1` or GitHub Actions slug).
- `--build-type TYPE`: Type (default: `local`; e.g., `slsa3`, `github-actions`).

Manifest schema (`hrm-merkle-manifest-1.0`):
```json
{
  "schema": "hrm-merkle-manifest-1.0",
  "root_path": "/path/to/dir",
  "merkle_root": "sha256_hex",
  "files": [
    {"path": "rel/file.cpp2", "sha256": "hex_digest"}
  ],
  "provenance": {
    "builder": "user-or-id",
    "build_type": "slsa3"
  }
}
```

### Signing Workflow (SLSA3 Trustless)
The tool is signing-agnostic (no crypto deps). Use `--sign-cmd` for external signing:

```bash
# Generate manifest
python3 HRM/tools/generate_merkle_manifest.py HRM --output manifest.json --builder-id hrm-ci --build-type slsa3

# Sign with Cosign (recommended for SLSA)
cosign sign --key my-key manifest.json --output manifest.json.sig

# Or GPG
gpg --sign --output manifest.json.sig manifest.json

# Verify
cosign verify --key my-key manifest.json
gpg --verify manifest.json.sig manifest.json
```

To auto-execute: Add `--execute-sign` (caution: runs shell cmd; use in CI only).

**SLSA3 Best Practices**:
1. **Reproducibility**: Run in hermetic env (Docker); pin tools (e.g., `python3.11`, cppfront v0.5).
2. **Materials**: Include inputs (e.g., `--exclude` skips; add commit hash to provenance via env).
3. **Invocation**: Log cmdline/env in sibling `build.log`; reference in manifest.
4. **Attestation**: Store signed manifest + .sig in IPFS/CAS; anchor CID to GitHub release.
5. **Verification**: Downstream: Recreate env, run tool, compare merkle_root + verify sig.

Example CI (GitHub Actions):
```yaml
- name: Generate Merkle
  run: python3 HRM/tools/generate_merkle_manifest.py . --output manifest.json --builder-id ${{ github.run_id }} --build-type github-actions
- name: Sign
  run: cosign sign --key cosign.key manifest.json
- name: Upload
  uses: actions/upload-artifact@v3
  with: {name: manifest, path: manifest.json*}
```

## Integration with HRM Harness
In `train_hrm_cpp2.py` (after training):
```python
# Generate manifest over outputs
subprocess.run([
    "python3", "HRM/tools/generate_merkle_manifest.py",
    "dataset/cpp2_harness", "--output", "artifacts/manifest.json",
    "--builder-id", f"train-{run_id}", "--build-type", "local"
])

# Optional: Sign and append to Organ buffer
# organ.append(serde_graph(manifest_bytes + sig_bytes))
```

For continuous mode (`--daemon`): Run post-epoch; store in ring buffer with timestamp/orbit tags (4-bit per AGENTS.md).

**HRM Yield**: Manifests enable training on provenance (e.g., verify artifacts before HDF5 ingest). Tie to SLSA in wiki concepts: Fetch "SLSA provenance" summaries.

## Examples
- Full workspace (exclude noise):
  ```
  python3 HRM/tools/generate_merkle_manifest.py . --exclude .git --exclude venv --exclude target --output full_manifest.json
  ```
- Artifacts only:
  ```
  python3 HRM/tools/generate_merkle_manifest.py HRM/dataset --output artifacts.json --builder-id hrm-artifacts
  ```
- Verify:
  ```python
  import json
  with open("manifest.json") as f:
      m = json.load(f)
  assert m["merkle_root"] == "expected_hex"  # From trusted source
  ```

## Limitations & Next
- Excludes: Prefix-only (add glob via fnmatch if needed).
- Merkle: Simple pairwise (no proofs; add for audits).
- Signing: Placeholder (integrate cosign SDK?).
- Deps: Stdlib only (hashlib, json, os); no external (e.g., cryptography).

For SLSA4: Add materials/invocation fields. Questions? Extend via pull request.

*Generated: Aligns with AGENTS.md (trustless, SLSA3, deterministic Merkle for CAS).*
