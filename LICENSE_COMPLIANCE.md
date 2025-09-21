# AGPL Compliance Guide

This document summarizes obligations under the GNU Affero General Public License v3 for this repository.

Source of license: [`LICENSE`](LICENSE:1).

## Summary (short)

- Running a modified copy as a network service triggers AGPL obligations.
- You must make corresponding source available to service users by one of the methods below.

## When the AGPL applies

- If you run a network-accessible service using this code (compilation-as-a-service, CAS‑DAG access, MCP debugging, Betanet nodes), you must provide the complete corresponding source for the exact deployed version.

## What to provide

Provide the complete corresponding source code including:

- All modified or added source files.
- Build scripts, deployment manifests, and configuration files required to build and run the service.
- Any additional components you distribute or link that are necessary for the service.

## Acceptable distribution methods

1. HTTP/HTTPS download URL with unrestricted access (no auth).
2. Persistent content‑addressable hash with public retrieval (e.g., IPFS/CAS) and the hash published.
3. Betanet self‑certifying identifier (if applicable).
4. Any other method ensuring persistent, unrestricted access.

Example published statement (deployment README):

```text
Source for this service (AGPL v3) is available at:
https://example.org/releases/myservice-2025-09-20-src.tar.gz
SHA256: <hex>
```

## Recommended developer workflow

1. Branch from main; make changes with clear commits and co‑author metadata.
2. Update CHANGELOG.md and include the build manifest and exact commit hash.
3. Tag releases (annotated tag) and attach source tarball to release assets or publish to CAS with a stable hash.
4. In deployment documentation include a public URL or CAS hash that points to the corresponding source.

Example release steps:

```bash
git tag -a v1.2.3 -m "Release v1.2.3"
git push origin v1.2.3
tar czf myservice-1.2.3-src.tar.gz .
# upload tarball to public URL or publish to CAS, then record hash/URL in release notes
```

## Recommended CI checks (informational)

- Ensure [`LICENSE`](LICENSE:1) exists and contains AGPL text.
- Verify release artifacts include a source tarball or published CAS hash.
- Optionally fail releases if release metadata lacks a public source URL.

A minimal `ninja` rule (informational) could check for `LICENSE` presence before release; see [`build.ninja`](build.ninja:1) for integration points.

## Service operator notice (to place on service)

- "This service uses Cppfort (AGPL v3). The corresponding source for the deployed version is available at: <URL or CAS hash>."

## Questions & next steps

- I can add an automated check to [`build.ninja`](build.ninja:1) to require a release source URL, or produce a release template and a small `publish-src.sh` helper.

End.