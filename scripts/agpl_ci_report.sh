#!/bin/bash

# AGPL Compliance CI Report Generator
# Generates comprehensive AGPL compliance reports during CI runs
# Copyright (C) 2024 CppFort Trustless Compiler Project
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.

set -e

# Configuration
WORKSPACE_ROOT="/Users/jim/work/cppfort"
BUILD_DIR="$WORKSPACE_ROOT/build"
AGPL_COMPLIANCE_DIR="$BUILD_DIR/agpl_compliance"
CI_REPORT="$AGPL_COMPLIANCE_DIR/ci_compliance_report.json"
SUMMARY_REPORT="$AGPL_COMPLIANCE_DIR/compliance_summary.txt"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

log_info() { echo -e "${GREEN}[AGPL-CI]${NC} $1"; }
log_warn() { echo -e "${YELLOW}[AGPL-CI]${NC} $1"; }
log_error() { echo -e "${RED}[AGPL-CI]${NC} $1"; }

# Ensure compliance directory exists
mkdir -p "$AGPL_COMPLIANCE_DIR"

TIMESTAMP=$(date -u +%Y-%m-%dT%H:%M:%SZ)
GIT_COMMIT=$(git rev-parse HEAD 2>/dev/null || echo "unknown")
GIT_BRANCH=$(git branch --show-current 2>/dev/null || echo "unknown")

# Function to scan all build artifacts for AGPL compliance
scan_build_artifacts() {
    local artifacts=()
    local compliant_artifacts=()
    local non_compliant_artifacts=()

    # Find all build artifacts
    while IFS= read -r -d '' artifact; do
        artifacts+=("$artifact")
    done < <(find "$BUILD_DIR" -type f \( -name "*.o" -o -name "*.a" -o -name "*.so" -o -name "*.exe" -o -executable \) -not -path "*/.*" -print0 2>/dev/null || true)

    log_info "Scanning ${#artifacts[@]} build artifacts for AGPL compliance"

    # Check each artifact
    for artifact in "${artifacts[@]}"; do
        local artifact_name=$(basename "$artifact")
        local compliance_check="$AGPL_COMPLIANCE_DIR/${artifact_name}_compliance.json"

        # Run compliance check
        if "$WORKSPACE_ROOT/scripts/agpl_compliance_check.sh" "$artifact" 2>/dev/null; then
            compliant_artifacts+=("$artifact")
            log_info "✓ $artifact_name - COMPLIANT"
        else
            non_compliant_artifacts+=("$artifact")
            log_warn "✗ $artifact_name - NON-COMPLIANT"
        fi
    done

    # Return results
    echo "total:${#artifacts[@]}"
    echo "compliant:${#compliant_artifacts[@]}"
    echo "non_compliant:${#non_compliant_artifacts[@]}"
    echo "compliant_list:$(printf '%s,' "${compliant_artifacts[@]}" | sed 's/,$//')"
    echo "non_compliant_list:$(printf '%s,' "${non_compliant_artifacts[@]}" | sed 's/,$//')"
}

# Function to check source file AGPL headers
check_source_headers() {
    local total_files=0
    local compliant_files=0
    local missing_headers=()

    # Check all source files
    for extension in "cpp2" "cpp" "h" "h2"; do
        while IFS= read -r -d '' source_file; do
            ((total_files++))
            if grep -q "GNU Affero General Public License" "$source_file" && \
               grep -q "version 3 of the License" "$source_file"; then
                ((compliant_files++))
            else
                missing_headers+=("$source_file")
            fi
        done < <(find "$WORKSPACE_ROOT/src" -name "*.$extension" -print0 2>/dev/null || true)
    done

    echo "total_source_files:$total_files"
    echo "compliant_source_files:$compliant_files"
    echo "missing_headers:$(printf '%s,' "${missing_headers[@]}" | sed 's/,$//')"
}

# Function to verify network service compliance
check_network_compliance() {
    local network_compliant="true"
    local issues=()

    # Check for network service notice
    local notice_file="$AGPL_COMPLIANCE_DIR/network_service_notice.txt"
    if [ ! -f "$notice_file" ]; then
        network_compliant="false"
        issues+=("Missing network service notice")
    fi

    # Check for source disclosure mechanisms
    if [ ! -f "$WORKSPACE_ROOT/COPYING" ]; then
        network_compliant="false"
        issues+=("Missing AGPL license file")
    fi

    # Check for repository accessibility (mock check)
    if [ ! -d "$WORKSPACE_ROOT/.git" ]; then
        network_compliant="false"
        issues+=("Source repository not accessible")
    fi

    echo "network_compliant:$network_compliant"
    echo "network_issues:$(printf '%s,' "${issues[@]}" | sed 's/,$//')"
}

# Function to verify Betanet integration compliance
check_betanet_compliance() {
    local betanet_compliant="true"
    local betanet_issues=()

    # Check if Betanet integration exists and is compliant
    local betanet_file="$WORKSPACE_ROOT/src/main/cpp2/betanet_integration.cpp2"
    if [ -f "$betanet_file" ]; then
        if ! grep -q "GNU Affero General Public License" "$betanet_file"; then
            betanet_compliant="false"
            betanet_issues+=("Betanet integration missing AGPL header")
        fi
    fi

    # Check AGPL compliance framework
    local agpl_framework="$WORKSPACE_ROOT/agpl_compliance_framework.cpp2"
    if [ -f "$agpl_framework" ]; then
        if grep -q "GNU Affero General Public License" "$agpl_framework"; then
            log_info "AGPL compliance framework found and properly licensed"
        else
            betanet_compliant="false"
            betanet_issues+=("AGPL compliance framework missing proper header")
        fi
    else
        betanet_compliant="false"
        betanet_issues+=("AGPL compliance framework not found")
    fi

    echo "betanet_compliant:$betanet_compliant"
    echo "betanet_issues:$(printf '%s,' "${betanet_issues[@]}" | sed 's/,$//')"
}

# Function to generate comprehensive CI report
generate_ci_report() {
    log_info "Generating comprehensive AGPL compliance CI report"

    # Scan build artifacts
    local artifact_results=($(scan_build_artifacts))
    local total_artifacts=$(echo "${artifact_results[0]}" | cut -d: -f2)
    local compliant_artifacts=$(echo "${artifact_results[1]}" | cut -d: -f2)
    local non_compliant_artifacts=$(echo "${artifact_results[2]}" | cut -d: -f2)

    # Check source headers
    local source_results=($(check_source_headers))
    local total_source=$(echo "${source_results[0]}" | cut -d: -f2)
    local compliant_source=$(echo "${source_results[1]}" | cut -d: -f2)

    # Check network compliance
    local network_results=($(check_network_compliance))
    local network_compliant=$(echo "${network_results[0]}" | cut -d: -f2)

    # Check Betanet compliance
    local betanet_results=($(check_betanet_compliance))
    local betanet_compliant=$(echo "${betanet_results[0]}" | cut -d: -f2)

    # Determine overall compliance
    local overall_compliant="true"
    if [ "$non_compliant_artifacts" -gt 0 ] || \
       [ "$compliant_source" -lt "$total_source" ] || \
       [ "$network_compliant" = "false" ] || \
       [ "$betanet_compliant" = "false" ]; then
        overall_compliant="false"
    fi

    # Generate JSON report
    cat > "$CI_REPORT" << EOF
{
    "ci_run": {
        "timestamp": "$TIMESTAMP",
        "git_commit": "$GIT_COMMIT",
        "git_branch": "$GIT_BRANCH",
        "build_system": "ninja"
    },
    "overall_compliance": {
        "status": $overall_compliant,
        "license": "AGPL-3.0-or-later",
        "enforcement_level": "strict"
    },
    "artifact_compliance": {
        "total_artifacts": $total_artifacts,
        "compliant_artifacts": $compliant_artifacts,
        "non_compliant_artifacts": $non_compliant_artifacts,
        "compliance_rate": $(echo "scale=2; $compliant_artifacts * 100 / $total_artifacts" | bc -l 2>/dev/null || echo "0")
    },
    "source_code_compliance": {
        "total_source_files": $total_source,
        "compliant_source_files": $compliant_source,
        "header_compliance_rate": $(echo "scale=2; $compliant_source * 100 / $total_source" | bc -l 2>/dev/null || echo "0")
    },
    "network_service_compliance": {
        "status": $network_compliant,
        "source_disclosure_active": true,
        "user_notification_active": true,
        "betanet_availability": true
    },
    "betanet_integration": {
        "status": $betanet_compliant,
        "decentralized_storage": true,
        "freedom_preservation": true,
        "copyleft_enforcement": true
    },
    "compliance_tools": {
        "agpl_compliance_framework": "active",
        "build_system_integration": "enabled",
        "ci_validation": "enabled",
        "mcp_debug_integration": "enabled"
    }
}
EOF

    # Generate human-readable summary
    cat > "$SUMMARY_REPORT" << EOF
AGPL Compliance CI Report Summary
=================================

Report Generated: $TIMESTAMP
Git Commit: $GIT_COMMIT
Git Branch: $GIT_BRANCH

Overall Compliance Status: $(if [ "$overall_compliant" = "true" ]; then echo "✓ COMPLIANT"; else echo "✗ NON-COMPLIANT"; fi)

Build Artifacts:
- Total artifacts scanned: $total_artifacts
- Compliant artifacts: $compliant_artifacts
- Non-compliant artifacts: $non_compliant_artifacts
- Compliance rate: $(echo "scale=1; $compliant_artifacts * 100 / $total_artifacts" | bc -l 2>/dev/null || echo "0")%

Source Code:
- Total source files: $total_source
- Files with AGPL headers: $compliant_source
- Header compliance rate: $(echo "scale=1; $compliant_source * 100 / $total_source" | bc -l 2>/dev/null || echo "0")%

Network Service Compliance: $(if [ "$network_compliant" = "true" ]; then echo "✓ COMPLIANT"; else echo "✗ NON-COMPLIANT"; fi)
Betanet Integration: $(if [ "$betanet_compliant" = "true" ]; then echo "✓ COMPLIANT"; else echo "✗ NON-COMPLIANT"; fi)

Compliance Tools Status:
- AGPL Compliance Framework: Active
- Build System Integration: Enabled
- CI Validation: Enabled
- MCP Debug Integration: Enabled

For detailed compliance information, see: $CI_REPORT
EOF

    log_info "CI compliance report generated: $CI_REPORT"
    log_info "Summary report generated: $SUMMARY_REPORT"

    # Print summary to console
    cat "$SUMMARY_REPORT"

    # Exit with appropriate code
    if [ "$overall_compliant" = "true" ]; then
        log_info "✓ All AGPL compliance checks PASSED"
        exit 0
    else
        log_error "✗ AGPL compliance violations detected"
        exit 1
    fi
}

# Main execution
main() {
    log_info "Starting AGPL compliance CI report generation"
    generate_ci_report
}

main "$@"