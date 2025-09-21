# AGPL Compliance Guide for CppFort Trustless Compiler

## Overview

The CppFort Trustless Compiler is licensed under the **GNU Affero General Public License v3 (AGPL-3.0-or-later)**. This ensures that all software built with this compiler ecosystem remains free and open source, preventing proprietary capture of trustless compilation infrastructure.

## Why AGPL for Trustless Infrastructure?

The AGPL is specifically chosen because:

1. **Network Service Protection**: The AGPL's Section 13 prevents proprietary "compilation-as-a-service" offerings
2. **Trustless Preservation**: Ensures decentralized infrastructure cannot be centralized and captured
3. **Economic Alignment**: Betanet economic incentives remain aligned with software freedom
4. **Future-Proofing**: Prevents quantum computing or other advances from enabling proprietary capture

## AGPL Compliance Requirements

### For All Users

**Basic Usage**: Using the compiler to build your own software does NOT make your software AGPL. The compiler license only affects the compiler itself and its direct derivatives.

**Distribution**: If you distribute the compiler or modified versions:
- Include complete source code
- Preserve AGPL license notices
- Provide access to CAS-DAG verification

### For Network Service Operators

**Compilation-as-a-Service**: If you run a compilation service using this software:
- **MUST** provide complete source code to service users
- **MUST** include prominent notice of user rights
- **MUST** ensure source code matches running service
- **MUST** maintain Betanet trustless characteristics

**Example Services Subject to Network Service Clause:**
- Cloud compilation services
- CI/CD systems using this compiler
- Hosted development environments
- Build system integrations

### For Betanet Integration

**Economic Participation**: Earning rewards through Betanet bounties or Cashu payments:
- Does NOT exempt from AGPL obligations
- All modifications must remain AGPL-licensed
- Economic incentives must preserve software freedom

**Content-Addressable Storage**:
- Source code MUST be available via CAS-DAG
- Betanet distribution MUST preserve source access
- No geographical or authentication restrictions

## Compliance Implementation

### Automatic Compliance Features

The compiler includes automatic AGPL compliance features:

```cpp2
// Automatic AGPL compliance verification
main: () -> int = {
    // Compiler automatically verifies AGPL compliance
    ensure_agpl_compliance<main>();

    // Your application code here
    return 0;
}
```

### Runtime Compliance Checking

```cpp2
// Check if running as network service
if (RuntimeAGPLChecker::is_running_as_network_service()) {
    // Automatically enable source disclosure
    RuntimeAGPLChecker::auto_enable_compliance_features();
}
```

### BOM-Embedded License Information

Every compilation artifact includes:
- AGPL license metadata in CAS-DAG
- Source code location references
- Network service obligations
- Betanet compliance attestations

## Source Code Disclosure Methods

### Required for Network Services

1. **HTTP/HTTPS Download**
   - No authentication required
   - No geographic restrictions
   - Available for minimum 3 years

2. **Betanet Content-Addressable Storage**
   ```
   betanet://<cas-hash>/source
   ```
   - Censorship-resistant access
   - Distributed availability
   - Cryptographic integrity

3. **Git Repository**
   - Public repository access
   - Complete history included
   - Build instructions provided

### User Rights Notification

Network services MUST display:

```
AGPL NETWORK SERVICE NOTICE

This service uses software licensed under the GNU Affero General Public License v3.
You have the right to receive the complete corresponding source code.

Source code available at: [URL/Betanet Address]
Service type: [Compilation Service/CI System/etc.]
Last modified: [Date]

For more information: https://www.gnu.org/licenses/agpl-3.0.html
```

## Betanet-Specific Compliance

### Trustless Infrastructure Requirements

- **No Centralization**: Betanet integration must preserve decentralized nature
- **Censorship Resistance**: Source code access cannot be geographically restricted
- **Identity Verification**: All modifications verified through Betanet identity system
- **Economic Freedom**: Cashu payments and bounties cannot create proprietary obligations

### Content-Addressable Compliance

```cpp2
// Store source in Betanet CAS for permanent availability
source_hash := store_source_in_betanet_cas(source_code);

// Create AGPL attestation
attestation := create_agpl_attestation(source_hash);

// Store in 2-of-3 consensus for immutability
store_in_betanet_consensus(attestation);
```

## Common Compliance Scenarios

### Scenario 1: Using Compiler Locally
**Requirement**: None (normal use)
**Action**: Use compiler normally, your compiled programs are not affected

### Scenario 2: Modifying Compiler Code
**Requirement**: Distribute modifications under AGPL
**Action**: Provide source code, maintain AGPL license

### Scenario 3: Running CI/CD Service
**Requirement**: AGPL network service compliance
**Action**: Provide source access to all service users

### Scenario 4: Commercial Compilation Service
**Requirement**: Full AGPL network service compliance
**Action**: Prominent user notification + source access + Betanet integration

### Scenario 5: Betanet Node Operation
**Requirement**: Maintain trustless characteristics
**Action**: No centralization, preserve censorship resistance

## Enforcement and Violations

### Automatic Detection

The compiler includes violation detection:
- Network service operation without source disclosure
- Centralization that compromises trustless nature
- Missing user rights notifications
- Source code unavailability

### Violation Consequences

AGPL violations result in:
- Loss of license rights (copyright infringement)
- Exclusion from Betanet economic incentives
- Community enforcement actions
- Legal enforcement by copyright holders

### Compliance Restoration

To restore compliance after violation:
1. Correct all identified violations
2. Provide complete source code access
3. Implement proper user notifications
4. Restore trustless infrastructure characteristics
5. Submit compliance attestation to Betanet consensus

## Developer Responsibilities

### For Contributors

- All contributions automatically become AGPL
- Cannot introduce proprietary dependencies
- Must maintain Betanet compatibility
- Should enhance trustless characteristics

### For Bounty Recipients

- All bounty-funded code remains AGPL
- Economic rewards do not create proprietary rights
- Must comply with network service obligations if applicable
- Should contribute to long-term sustainability

### For Service Operators

- Implement automatic compliance features
- Monitor for compliance violations
- Provide clear user communications
- Maintain audit trails for compliance verification

## Benefits of AGPL Compliance

### For the Ecosystem

- Prevents proprietary capture of trustless infrastructure
- Ensures sustainable development funding
- Maintains decentralized characteristics
- Preserves user freedoms

### For Businesses

- Clear compliance framework reduces legal risk
- Automatic compliance features reduce operational burden
- Betanet integration provides economic opportunities
- Community development reduces maintenance costs

### For Users

- Guaranteed access to source code
- Protection from vendor lock-in
- Participation in decentralized governance
- Long-term software freedom assurance

## Getting Help

### Compliance Questions

- Review this document and the AGPL license text
- Check the FAQ section below
- Consult with legal counsel for commercial scenarios
- Engage with the Betanet community for technical questions

### Technical Implementation

- Use the built-in compliance framework
- Follow the code examples in this document
- Leverage automatic compliance features
- Contribute improvements to compliance tools

## Frequently Asked Questions

### Q: Does AGPL affect my compiled programs?
**A:** No. The AGPL only affects the compiler itself. Your programs compiled with this compiler are not subject to AGPL requirements.

### Q: Can I use this commercially?
**A:** Yes. Commercial use is permitted and encouraged. You must comply with AGPL requirements if you distribute the compiler or run it as a network service.

### Q: What constitutes a "network service"?
**A:** Any use where users interact with the software over a network instead of running it locally. This includes web services, APIs, CI/CD systems, and hosted development environments.

### Q: How does Betanet economic participation affect licensing?
**A:** Economic participation (bounties, Cashu payments) does not change AGPL obligations. All code remains AGPL-licensed regardless of economic incentives received.

### Q: Can I create proprietary plugins or extensions?
**A:** No. The AGPL applies to derivative works. Proprietary extensions that depend on AGPL code become AGPL themselves.

### Q: What about linking with proprietary libraries?
**A:** The AGPL includes specific permissions for linking with cryptographic libraries and similar components. See the license text for details.

### Q: How do I provide source code for a compilation service?
**A:** Implement the automatic compliance features included in the compiler, ensure HTTP/Betanet source access, and display user rights notifications.

### Q: Is geographic source code restriction allowed?
**A:** No. AGPL requires unrestricted access to source code. Geographic restrictions violate the license.

### Q: Can I charge for source code access?
**A:** No. Source code must be provided at no charge beyond reasonable costs of distribution.

### Q: How does quantum-resistant cryptography affect compliance?
**A:** The compiler includes automatic quantum-resistant features. These do not change AGPL obligations but do future-proof compliance mechanisms.

---

This compliance guide ensures that the CppFort Trustless Compiler ecosystem remains free, open, and resistant to proprietary capture while enabling sustainable economic development through the Betanet infrastructure.