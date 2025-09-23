# Sprint Change Proposal: Stage1 Verification Gaps

Date: 2025-09-23  
Prepared by: Bob (Scrum Master)  
Approved by: User  

## Identified Issue Summary
Trigger: QA review of 001.001 (tokenizer parity) revealed no real evidence – simulation-only (no stage0 include/call), absent ci_test_harness.sh execution, mock JSON (5/5 vs target 65 passes/10 fails). Core problem: Verification dead-end blocks story completion/bounty (>50 passes, JSON deltas). Evidence: QA assessments detail gaps; dev logs confirm build but no harness.

## Epic Impact Summary
Current Epic 001 (Stage1 Core): Salvageable with mods (add verification subtasks/story); no abandonment. Future Epics (002 MCP+, 003 Lcel): Cascades (pause 001.002+ on evidence); partial invalidation (MCP relies on verified transpiler); new pre-epic "001.000 Verification Suite" potential; reorder to prioritize verification. Overall: Medium impact – 1-2 sprint delay, 1-2 new stories, +20% effort.

## Artifact Adjustment Needs
- PRD (test_prd.md): Add "Evidence Requirements" section: Harness/JSON deltas for bounty (>50 passes).
- Architecture (docs/architecture.md): Update "Stage1 Modularization": Include harness integration/build.ninja target.
- Stories: 001.001 – Add subtasks/AC for real evidence (harness impl/run); condition 001.002 on completion.
- Other: Create scripts/ci_test_harness.sh; reference in QA assessments (no direct changes).

## Recommended Path Forward
Option 1 (Direct Adjustment): Target verification via 001.001 mods + potential 001.001.5 story; rationale: Minimizes waste, unblocks progression, meets criteria efficiently; low risk, low-medium effort (1-2 days dev + re-review).

## PRD MVP Impact
Achievable – No scope reduction; add verification milestone to ensure Stage1 foundation before MCP (002); sustains bounty/MVP timeline with +10-20% overhead.

## High-Level Action Plan
1. Update 001.001: Add subtasks (harness create/run, real stage0); revise AC5 for evidence.
2. Create 001.001.5 (if scope >1 day): "Stage1 Verification Harness" – impl ci_test_harness.sh, run for deltas.
3. Artifact Updates: PRD/architecture as above (PO/Architect handoff).
4. Dev Impl: Assign to dev agent post-updates.
5. QA Re-review: Post-evidence for gate update.
6. Timeline: Complete verification by 2025-09-30 to unblock 001.002.

## Agent Handoff Plan
- PO: PRD update (evidence section).
- Architect: Architecture mods (harness integration).
- Dev: Story impl (harness/real integration).
- QA: Re-run review/gate post-changes.
- SM: Monitor progression, draft 001.001.5 if needed.