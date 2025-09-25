# Epic 1: MCP Debug Loop Automation

## Status

Draft

## Epic Description

The MCP Debug Loop Automation epic establishes an end‑to‑end automated debugging workflow for the CppFort project. The workflow consists of:

1. **Capture & Parse** – The MCP server records raw compiler output and converts it into a structured JSON stack‑trace.  
2. **Self‑Hoisting** – Stage‑0 rewrites the AST so that forward references become valid, eliminating a common class of errors.  
3. **LLM‑Driven Repair** – The LLM Repair Factory consumes the structured error and suggests a minimal patch.  
4. **Validation** – The patch is applied, the code is re‑compiled, and the QA suite confirms correctness.  
5. **Pragmatist Feedback** – Metrics from each run feed back into the Meta‑Agent Pragmatist, which updates the RAG knowledge graph and refines future debugging heuristics.  
6. **Meta‑Agent Gap Analysis & Specialist Coordination** – The meta‑agent performs gap analysis and delegates tasks to specialized Pragmatist agents or task‑oriented specialists once the problem space is fully mapped.

The epic aims to reduce debugging cycle time, increase reliability of automated fixes, and continuously improve the system through data‑driven feedback.

## Acceptance Criteria

- All six components are implemented, integrated, and verified by automated tests.
- End‑to‑end CI target runs the full loop without manual intervention.
- Metrics (time‑to‑fix, patch size, success rate) are recorded and visible in the Pragmatist dashboard.
- Documentation is updated to reflect the new workflow.

## Stories

- **Story 1.2a – Capture & Parse** – `docs/stories/1.2a.capture-parse.md`
- **Story 1.2b – Self‑Hoisting** – `docs/stories/1.2b.self-hoisting.md`
- **Story 1.2c – LLM‑Driven Repair** – `docs/stories/1.2c.llm-repair.md`
- **Story 1.2d – Validation** – `docs/stories/1.2d.validation.md`
- **Story 1.2e – Pragmatist Feedback** – `docs/stories/1.2e.pragmatist-feedback.md`
- **Story 1.2f – Meta‑Agent Gap Analysis & Specialist Coordination** – `docs/stories/1.2f.meta-agent-gap-analysis.md`
- **Story 1.2g – Langraph Seminal Pragmatic Influence Design** – `docs/stories/1.2g.langraph-agent-design.md`

## Change Log

| Date | Version | Description | Author |
|------|---------|-------------|--------|
| 2025-09-25 | 1.0 | Created epic for MCP Debug Loop Automation | Sarah (Product Owner) |

## Dev Agent Record

*To be populated by the development agent during implementation.*

### Agent Model Used

*To be filled by dev agent*

### Debug Log References

*To be filled by dev agent*

### Completion Notes List

*To be filled by dev agent*

### File List

*To be filled by dev agent*

## QA Results

*Results from QA Agent review will be populated here*