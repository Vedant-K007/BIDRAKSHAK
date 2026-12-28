# Evidence Relationships in ProofGraph

## Persisted Edge Types

| Relationship Type | Source Node | Target Node | Backing Reference |
|---|---|---|---|
| `CONTAINS_CLAUSE` | `TENDER_DOCUMENT` | `TENDER_CLAUSE` | `p.<source_page>` |
| `DEFINES_REQUIREMENT` | `TENDER_CLAUSE` / `TENDER_DOCUMENT` | `REQUIREMENT` | `p.<source_page>` |
| `EXTRACTED_EVIDENCE` | `SUPPORTING_DOCUMENT` | `EVIDENCE` | `p.<page_number>` |
| `MATCHES_REQUIREMENT` | `EVIDENCE` → `EVIDENCE_MATCH` | `REQUIREMENT` | `EvidenceRequirementMatch.match_reason` |
| `PRODUCED_DECISION` | `REQUIREMENT` / `EVIDENCE` | `COMPLIANCE_DECISION` | `verification_result` / `reason` |
| `VALIDATED_BY` | `COMPLIANCE_DECISION` | `RELIABILITY_VALIDATION` | `rule v<rule_version>` |
| `FLAGGED_FINDING` | `COMPLIANCE_DECISION` / `REQUIREMENT` | `RELIABILITY_FINDING` | `reason_code` |
| `AMENDED_BY` | `TENDER_CLAUSE` (base) | `TENDER_CLAUSE` (target) | `ClauseDiff.change_classification` |

No edge or node is created without an underlying persisted record.

