# ProofGraph Test Results

Automated tests in `backend/tests/test_milestone8_clausedrift_proofgraph.py` and `frontend/src/test/Milestone8ClauseDriftProofGraph.test.tsx` verify:
- Graph construction strictly from persisted `Document`, `TenderClause`, `TenderRequirement`, `SupportingEvidence`, `EvidenceRequirementMatch`, `ComplianceDecision`, `ReliabilityValidationRecord`, and `ClauseDiff` records.
- `AMENDED_BY` and `PRODUCED_DECISION` edge generation.
- Requirement-specific and evidence-specific subgraph queries.
- Cross-user `403` isolation and `PROOFGRAPH_GENERATED` audit logging.
- Frontend graph/list rendering and Evidence Inspection Panel with source page links.

