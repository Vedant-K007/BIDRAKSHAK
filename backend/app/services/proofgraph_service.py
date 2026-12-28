"""ProofGraph service: build and query persisted evidence traceability graphs."""

from __future__ import annotations

import uuid
from collections import Counter

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_event import AuditEvent
from app.models.clause_diff import ClauseDiff
from app.models.compliance_decision import ComplianceDecision
from app.models.document import Document, DocumentRole
from app.models.evidence_match import EvidenceRequirementMatch
from app.models.proofgraph_edge import ProofGraphEdge
from app.models.proofgraph_node import ProofGraphNode
from app.models.reliability_finding import ReliabilityFinding
from app.models.reliability_validation import ReliabilityValidationRecord
from app.models.supporting_evidence import SupportingEvidence
from app.models.tender_clause import TenderClause
from app.models.tender_requirement import TenderRequirement
from app.schemas.proofgraph import (
    ProofGraphEdgeResponse,
    ProofGraphNodeResponse,
    ProofGraphResponse,
)


async def build_or_refresh_proofgraph(
    db: AsyncSession,
    *,
    analysis_id: uuid.UUID,
    user_id: uuid.UUID,
) -> ProofGraphResponse:
    """Construct ProofGraph strictly from actual persisted DB records."""
    await db.execute(delete(ProofGraphEdge).where(ProofGraphEdge.analysis_id == analysis_id))
    await db.execute(delete(ProofGraphNode).where(ProofGraphNode.analysis_id == analysis_id))
    await db.flush()

    docs = (
        await db.execute(select(Document).where(Document.analysis_id == analysis_id))
    ).scalars().all()
    clauses = (
        await db.execute(select(TenderClause).where(TenderClause.analysis_id == analysis_id))
    ).scalars().all()
    reqs = (
        await db.execute(select(TenderRequirement).where(TenderRequirement.analysis_id == analysis_id))
    ).scalars().all()
    evs = (
        await db.execute(select(SupportingEvidence).where(SupportingEvidence.analysis_id == analysis_id))
    ).scalars().all()
    matches = (
        await db.execute(
            select(EvidenceRequirementMatch).where(EvidenceRequirementMatch.analysis_id == analysis_id)
        )
    ).scalars().all()
    decs = (
        await db.execute(
            select(ComplianceDecision).where(
                ComplianceDecision.analysis_id == analysis_id,
                ComplianceDecision.is_current.is_(True),
            )
        )
    ).scalars().all()
    vals = (
        await db.execute(
            select(ReliabilityValidationRecord).where(ReliabilityValidationRecord.analysis_id == analysis_id)
        )
    ).scalars().all()
    findings = (
        await db.execute(select(ReliabilityFinding).where(ReliabilityFinding.analysis_id == analysis_id))
    ).scalars().all()
    diffs = (
        await db.execute(select(ClauseDiff).where(ClauseDiff.analysis_id == analysis_id))
    ).scalars().all()

    doc_map = {d.id: d for d in docs}
    nodes: list[ProofGraphNode] = []
    edges: list[ProofGraphEdge] = []
    node_by_key: dict[tuple[str, uuid.UUID], ProofGraphNode] = {}

    def _add_node(
        node_type: str,
        record_id: uuid.UUID,
        label: str,
        *,
        doc_id: uuid.UUID | None = None,
        page_number: int | None = None,
        status: str = "ACTIVE",
        metadata: dict | None = None,
    ) -> ProofGraphNode:
        key = (node_type, record_id)
        if key in node_by_key:
            return node_by_key[key]
        doc_obj = doc_map.get(doc_id) if doc_id else None
        n = ProofGraphNode(
            id=uuid.uuid4(),
            analysis_id=analysis_id,
            node_type=node_type,
            record_id=record_id,
            label=label[:250],
            source_document_id=doc_id,
            source_document_name=doc_obj.original_filename if doc_obj else None,
            page_number=page_number,
            status=status,
            metadata_json=metadata or {},
        )
        db.add(n)
        nodes.append(n)
        node_by_key[key] = n
        return n

    def _add_edge(
        src: ProofGraphNode,
        tgt: ProofGraphNode,
        rel_type: str,
        ref: str | None = None,
    ) -> None:
        e = ProofGraphEdge(
            analysis_id=analysis_id,
            source_node_id=src.id,
            target_node_id=tgt.id,
            relationship_type=rel_type,
            supporting_reference=ref,
        )
        db.add(e)
        edges.append(e)

    # 1. Documents
    for d in docs:
        is_tender = d.doc_role in (DocumentRole.TENDER, DocumentRole.CORRIGENDUM)
        _add_node(
            "TENDER_DOCUMENT" if is_tender else "SUPPORTING_DOCUMENT",
            d.id,
            d.original_filename,
            doc_id=d.id,
            status=d.processing_status,
            metadata={"doc_role": d.doc_role.value, "page_count": d.page_count},
        )

    # 2. Tender Clauses
    for c in clauses:
        cn = _add_node(
            "TENDER_CLAUSE",
            c.id,
            f"Clause {c.clause_number or '?'}: {c.clause_heading or c.original_text[:60]}",
            doc_id=c.document_id,
            page_number=c.source_page,
            status=c.extraction_status,
            metadata={"original_text": c.original_text, "clause_number": c.clause_number},
        )
        doc_node = node_by_key.get(("TENDER_DOCUMENT", c.document_id))
        if doc_node:
            _add_edge(doc_node, cn, "CONTAINS_CLAUSE", f"p.{c.source_page}")

    await db.flush()

    # 3. Requirements
    for r in reqs:
        rn = _add_node(
            "REQUIREMENT",
            r.id,
            r.requirement_name,
            doc_id=r.source_document_id,
            page_number=r.source_page,
            status=r.extraction_status,
            metadata={
                "category": r.category,
                "extracted_value": r.extracted_value,
                "source_text": r.source_text,
            },
        )
        linked_clause = next((c for c in clauses if c.linked_requirement_id == r.id), None)
        if linked_clause:
            cn = node_by_key.get(("TENDER_CLAUSE", linked_clause.id))
            if cn:
                _add_edge(cn, rn, "DEFINES_REQUIREMENT", f"p.{linked_clause.source_page}")
        elif r.source_document_id:
            doc_node = node_by_key.get(("TENDER_DOCUMENT", r.source_document_id))
            if doc_node:
                _add_edge(doc_node, rn, "DEFINES_REQUIREMENT", f"p.{r.source_page or '?'}")

    # 4. Supporting Evidence
    for ev in evs:
        en = _add_node(
            "EVIDENCE",
            ev.id,
            f"{ev.doc_category or 'Evidence'} (p.{ev.page_number})",
            doc_id=ev.document_id,
            page_number=ev.page_number,
            status=ev.validation_status,
            metadata={"extracted_text": ev.extracted_text, "extracted_fields": ev.extracted_fields},
        )
        sdoc_node = node_by_key.get(("SUPPORTING_DOCUMENT", ev.document_id))
        if sdoc_node:
            _add_edge(sdoc_node, en, "EXTRACTED_EVIDENCE", f"p.{ev.page_number}")

    await db.flush()

    # 5. Evidence Matches
    for m in matches:
        mn = _add_node(
            "EVIDENCE_MATCH",
            m.id,
            f"Match: {'Relevant' if m.is_relevant else 'Not Relevant'}",
            status="RELEVANT" if m.is_relevant else "IRRELEVANT",
            metadata={"match_reason": m.match_reason},
        )
        en = node_by_key.get(("EVIDENCE", m.supporting_evidence_id))
        rn = node_by_key.get(("REQUIREMENT", m.requirement_id))
        if en:
            _add_edge(en, mn, "MATCHES_REQUIREMENT", m.match_reason[:120])
        if rn:
            _add_edge(mn, rn, "MATCHES_REQUIREMENT", m.match_reason[:120])

    # 6. Compliance Decisions
    for dec in decs:
        dn = _add_node(
            "COMPLIANCE_DECISION",
            dec.id,
            f"Decision: {dec.decision}",
            status=dec.decision,
            metadata={"reason": dec.reason, "verification_result": dec.verification_result},
        )
        rn = node_by_key.get(("REQUIREMENT", dec.requirement_id))
        if rn:
            _add_edge(rn, dn, "PRODUCED_DECISION", dec.verification_result)
        if dec.supporting_evidence_id:
            en = node_by_key.get(("EVIDENCE", dec.supporting_evidence_id))
            if en:
                _add_edge(en, dn, "PRODUCED_DECISION", dec.reason[:120])

    # 7. Reliability Validations & Findings
    await db.flush()
    for v in vals:
        vn = _add_node(
            "RELIABILITY_VALIDATION",
            v.id,
            f"Validated: {v.validated_decision}",
            status="DOWNGRADED" if v.was_downgraded else "VERIFIED",
            metadata={"proposed": v.proposed_decision, "downgrade_reason": v.downgrade_reason},
        )
        dn = node_by_key.get(("COMPLIANCE_DECISION", v.decision_id))
        if dn:
            _add_edge(dn, vn, "VALIDATED_BY", f"rule v{v.rule_version}")

    for f in findings:
        fn = _add_node(
            "RELIABILITY_FINDING",
            f.id,
            f"{f.reason_code} ({f.severity})",
            status=f.resolution_status,
            metadata={"explanation": f.explanation, "recommended_action": f.recommended_action},
        )
        if f.decision_id:
            dn = node_by_key.get(("COMPLIANCE_DECISION", f.decision_id))
            if dn:
                _add_edge(dn, fn, "FLAGGED_FINDING", f.reason_code)
        elif f.requirement_id:
            rn = node_by_key.get(("REQUIREMENT", f.requirement_id))
            if rn:
                _add_edge(rn, fn, "FLAGGED_FINDING", f.reason_code)

    # 8. ClauseDrift Amendments
    for df in diffs:
        if df.change_classification in {"MODIFIED", "REMOVED", "AMBIGUOUS", "ADDED"}:
            prev_cn = node_by_key.get(("TENDER_CLAUSE", df.previous_clause_id)) if df.previous_clause_id else None
            new_cn = node_by_key.get(("TENDER_CLAUSE", df.new_clause_id)) if df.new_clause_id else None
            if prev_cn and new_cn:
                _add_edge(prev_cn, new_cn, "AMENDED_BY", df.change_classification)

    # Flush so all nodes/edges have IDs before building response
    await db.flush()
    db.add(
        AuditEvent(
            user_id=user_id,
            analysis_id=analysis_id,
            event_type="PROOFGRAPH_GENERATED",
            details={"node_count": len(nodes), "edge_count": len(edges)},
        )
    )
    await db.commit()
    return await get_proofgraph(db, analysis_id=analysis_id)


async def get_proofgraph(
    db: AsyncSession,
    *,
    analysis_id: uuid.UUID,
    node_type: str | None = None,
    relationship_type: str | None = None,
    search: str | None = None,
    focus_record_id: uuid.UUID | None = None,
) -> ProofGraphResponse:
    nodes = (
        await db.execute(select(ProofGraphNode).where(ProofGraphNode.analysis_id == analysis_id))
    ).scalars().all()
    edges = (
        await db.execute(select(ProofGraphEdge).where(ProofGraphEdge.analysis_id == analysis_id))
    ).scalars().all()

    if focus_record_id is not None:
        seed_ids = {n.id for n in nodes if n.record_id == focus_record_id or n.id == focus_record_id}
        frontier = set(seed_ids)
        for _ in range(3):
            next_ids = set(frontier)
            for e in edges:
                if e.source_node_id in frontier:
                    next_ids.add(e.target_node_id)
                if e.target_node_id in frontier:
                    next_ids.add(e.source_node_id)
            frontier = next_ids
        nodes = [n for n in nodes if n.id in frontier]
        edges = [e for e in edges if e.source_node_id in frontier and e.target_node_id in frontier]

    if node_type:
        nodes = [n for n in nodes if n.node_type == node_type]
    if search:
        q = search.lower()
        nodes = [n for n in nodes if q in n.label.lower() or q in n.node_type.lower()]

    valid_ids = {n.id for n in nodes}
    edges = [e for e in edges if e.source_node_id in valid_ids and e.target_node_id in valid_ids]
    if relationship_type:
        edges = [e for e in edges if e.relationship_type == relationship_type]

    counts = dict(Counter(n.node_type for n in nodes))
    return ProofGraphResponse(
        analysis_id=analysis_id,
        nodes=[ProofGraphNodeResponse.model_validate(n) for n in nodes],
        edges=[ProofGraphEdgeResponse.model_validate(e) for e in edges],
        node_count=len(nodes),
        edge_count=len(edges),
        node_counts_by_type=counts,
    )

