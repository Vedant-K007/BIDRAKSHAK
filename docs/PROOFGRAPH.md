# ProofGraph — Evidence Traceability System

## Overview

ProofGraph (`backend/app/services/proofgraph_service.py`) constructs a persisted directed graph (`ProofGraphNode`, `ProofGraphEdge`) strictly from real database records in PostgreSQL/SQLite.

## Node Types
- `TENDER_DOCUMENT` (`Document` with role `TENDER` or `CORRIGENDUM`)
- `TENDER_CLAUSE` (`TenderClause`)
- `REQUIREMENT` (`TenderRequirement`)
- `SUPPORTING_DOCUMENT` (`Document` for bidder uploads)
- `EVIDENCE` (`SupportingEvidence`)
- `EVIDENCE_MATCH` (`EvidenceRequirementMatch`)
- `COMPLIANCE_DECISION` (`ComplianceDecision`)
- `RELIABILITY_VALIDATION` (`ReliabilityValidationRecord`)
- `RELIABILITY_FINDING` (`ReliabilityFinding`)

## APIs (`backend/app/api/v1/endpoints/proofgraph.py`)
- `POST /api/v1/analyses/{analysis_id}/proofgraph/build`
- `GET /api/v1/analyses/{analysis_id}/proofgraph`
- `GET /api/v1/analyses/{analysis_id}/proofgraph/requirements/{requirement_id}`
- `GET /api/v1/analyses/{analysis_id}/proofgraph/evidence/{evidence_id}`
- `GET /api/v1/analyses/{analysis_id}/proofgraph/decisions/{decision_id}`
- `GET /api/v1/proofgraph/nodes/{node_id}`
- `GET /api/v1/proofgraph/edges/{edge_id}`

