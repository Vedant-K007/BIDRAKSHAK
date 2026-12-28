# Report Snapshot Schema (`snapshot_json`)

Every `GeneratedReport` stores a deterministic JSON snapshot containing:
1. `executive_summary` (tender title, reference, department, deadline if extracted, decision counts, critical findings count)
2. `tender_overview` (uploaded documents, roles, page counts, `TenderVersion` history)
3. `knockout_risk_assessment` (prioritized `KnockoutFinding` items)
4. `compliance_matrix` (requirement, tender source, bidder evidence, `ACCEPT | SEND_FOR_REVIEW | ABSTAIN`, explanation, required action)
5. `proofgraph_summary` (node/edge counts, missing evidence count)
6. `similar_work_evaluation` (project count and `ExperienceEvaluation` outcomes)
7. `contradiction_radar` (conflicting values, pages, severities, statuses)
8. `clausedrift_impact` (classifications, stale flags, review statuses)
9. `pre_bid_queries` (categories, sources, questions, statuses)
10. `corrective_action_plan` (prioritized actions)
11. `reliability_and_limitations` (model state, failed docs, unreadable pages, open reliability findings)
12. `disclaimer` (mandatory advisory disclaimer)

