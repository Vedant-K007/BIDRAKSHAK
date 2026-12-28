# ClauseDrift Test Results

Automated tests in `backend/tests/test_milestone8_clausedrift_proofgraph.py` and `frontend/src/test/Milestone8ClauseDriftProofGraph.test.tsx` verify:
- Version registration (`v1.0`, `v1.1-CORR1`, `v1.2-AMBIG`) preserving original documents.
- Detection of `MODIFIED`, `UNCHANGED`, `RENUMBERED`, `ADDED`, `REMOVED`, and `AMBIGUOUS` precedence.
- Stale decision flagging (`stale_decision_flagged == True`) on affected turnover requirements.
- Re-evaluation preserving old `ComplianceDecision` (`is_current == False`) and invoking Zero Silent Errors reliability validation.
- Cross-user `403` isolation and `AuditEvent` logging.
- Frontend side-by-side comparison and re-evaluation UI.

