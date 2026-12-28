"""Actionable Reporting & Export Engine: snapshot builder, ReportLab PDF, and formula-safe CSV."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import AppHTTPException
from app.models.analysis import Analysis
from app.models.audit_event import AuditEvent
from app.models.clause_diff import ClauseDiff
from app.models.compliance_decision import ComplianceDecision
from app.models.contradiction import Contradiction
from app.models.document import Document
from app.models.document_page import DocumentPage
from app.models.experience_evaluation import ExperienceEvaluation
from app.models.experience_project import ExperienceProject
from app.models.generated_report import GeneratedReport
from app.models.inference_output import RawInferenceOutput
from app.models.knockout_finding import KnockoutFinding
from app.models.prebid_query import PreBidQuery
from app.models.proofgraph_edge import ProofGraphEdge
from app.models.proofgraph_node import ProofGraphNode
from app.models.reliability_finding import ReliabilityFinding
from app.models.supporting_evidence import SupportingEvidence
from app.models.tender_requirement import TenderRequirement
from app.models.tender_version import TenderVersion

DISCLAIMER_TEXT = (
    "BidRakshak AI provides document-based compliance assistance and preliminary risk analysis. "
    "Its findings are advisory and do not guarantee tender eligibility, acceptance or award. "
    "Final decisions remain with the procuring authority. Users must independently verify tender "
    "conditions, corrigendums and supporting documents before submission."
)

_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def sanitize_csv_cell(value: object) -> str:
    """Protect exported CSV cells against spreadsheet formula injection without mutating DB values."""
    if value is None:
        return ""
    text = str(value)
    if text and text[0] in _FORMULA_PREFIXES:
        return "'" + text
    return text


async def build_report_snapshot(db: AsyncSession, *, analysis_id: uuid.UUID) -> dict:
    analysis = (await db.execute(select(Analysis).where(Analysis.id == analysis_id))).scalar_one_or_none()
    if analysis is None:
        raise AppHTTPException(status_code=404, detail="Analysis not found.", error_code="ANALYSIS_NOT_FOUND")

    docs = (await db.execute(select(Document).where(Document.analysis_id == analysis_id))).scalars().all()
    versions = (await db.execute(select(TenderVersion).where(TenderVersion.analysis_id == analysis_id))).scalars().all()
    reqs = (await db.execute(select(TenderRequirement).where(TenderRequirement.analysis_id == analysis_id))).scalars().all()
    decs = (
        await db.execute(
            select(ComplianceDecision).where(
                ComplianceDecision.analysis_id == analysis_id,
                ComplianceDecision.is_current.is_(True),
            )
        )
    ).scalars().all()
    evs = (await db.execute(select(SupportingEvidence).where(SupportingEvidence.analysis_id == analysis_id))).scalars().all()
    knockouts = (
        await db.execute(
            select(KnockoutFinding)
            .where(KnockoutFinding.analysis_id == analysis_id)
            .order_by(KnockoutFinding.priority_rank.asc())
        )
    ).scalars().all()
    pg_nodes = (await db.execute(select(ProofGraphNode).where(ProofGraphNode.analysis_id == analysis_id))).scalars().all()
    pg_edges = (await db.execute(select(ProofGraphEdge).where(ProofGraphEdge.analysis_id == analysis_id))).scalars().all()
    projects = (await db.execute(select(ExperienceProject).where(ExperienceProject.analysis_id == analysis_id))).scalars().all()
    exp_evals = (await db.execute(select(ExperienceEvaluation).where(ExperienceEvaluation.analysis_id == analysis_id))).scalars().all()
    contradictions = (await db.execute(select(Contradiction).where(Contradiction.analysis_id == analysis_id))).scalars().all()
    diffs = (await db.execute(select(ClauseDiff).where(ClauseDiff.analysis_id == analysis_id))).scalars().all()
    queries = (await db.execute(select(PreBidQuery).where(PreBidQuery.analysis_id == analysis_id))).scalars().all()
    rel_findings = (await db.execute(select(ReliabilityFinding).where(ReliabilityFinding.analysis_id == analysis_id))).scalars().all()
    pages = (
        await db.execute(
            select(DocumentPage)
            .join(Document, DocumentPage.document_id == Document.id)
            .where(Document.analysis_id == analysis_id)
        )
    ).scalars().all()
    raws = (
        await db.execute(
            select(RawInferenceOutput)
            .join(DocumentPage, RawInferenceOutput.document_page_id == DocumentPage.id)
            .join(Document, DocumentPage.document_id == Document.id)
            .where(Document.analysis_id == analysis_id)
        )
    ).scalars().all()

    doc_map = {d.id: d for d in docs}
    req_map = {r.id: r for r in reqs}
    ev_map = {e.id: e for e in evs}

    deadline = next(
        (
            r.extracted_value
            for r in reqs
            if r.extraction_status == "EXTRACTED"
            and r.extracted_value
            and "deadline" in f"{r.requirement_key} {r.requirement_name}".lower()
        ),
        None,
    )

    matrix_rows = []
    for d in decs:
        r = req_map.get(d.requirement_id)
        ev = ev_map.get(d.supporting_evidence_id) if d.supporting_evidence_id else None
        src_doc = doc_map.get(r.source_document_id) if r and r.source_document_id else None
        ev_doc = doc_map.get(ev.document_id) if ev else None
        matrix_rows.append(
            {
                "requirement": r.requirement_name if r else str(d.requirement_id),
                "tender_source": f"{src_doc.original_filename if src_doc else 'Tender'} (p.{r.source_page if r else '?'})",
                "bidder_evidence": f"{ev_doc.original_filename if ev_doc else 'None'} (p.{ev.page_number if ev else '-'})",
                "decision": d.decision,
                "explanation": d.reason,
                "required_action": d.recommended_action or "None",
            }
        )

    actions = [
        {
            "title": f.category,
            "priority": f.severity,
            "explanation": f.reason_for_criticality,
            "required_action": f.corrective_action,
            "status": f.action_status,
            "source_reference": f"p.{f.source_page}" if f.source_page else "N/A",
        }
        for f in knockouts
    ]

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "executive_summary": {
            "tender_title": analysis.name,
            "tender_reference": analysis.tender_reference,
            "procuring_department": analysis.procuring_department,
            "analysis_id": str(analysis.id),
            "analysis_status": analysis.status.value if hasattr(analysis.status, "value") else str(analysis.status),
            "tender_deadline": deadline,
            "decision_counts": {
                "ACCEPT": sum(1 for d in decs if d.decision == "ACCEPT"),
                "SEND_FOR_REVIEW": sum(1 for d in decs if d.decision == "SEND_FOR_REVIEW"),
                "ABSTAIN": sum(1 for d in decs if d.decision == "ABSTAIN"),
            },
            "critical_findings_count": sum(1 for k in knockouts if k.severity == "CRITICAL")
            + sum(1 for rf in rel_findings if rf.severity == "CRITICAL" and rf.resolution_status == "OPEN"),
        },
        "tender_overview": {
            "documents_count": len(docs),
            "documents": [
                {
                    "filename": d.original_filename,
                    "role": d.doc_role.value if hasattr(d.doc_role, "value") else str(d.doc_role),
                    "page_count": d.page_count,
                    "status": d.processing_status,
                }
                for d in docs
            ],
            "versions": [
                {
                    "version_identifier": v.version_identifier,
                    "version_type": v.version_type,
                    "precedence_status": v.precedence_status,
                }
                for v in versions
            ],
        },
        "knockout_risk_assessment": [
            {
                "priority_rank": k.priority_rank,
                "category": k.category,
                "severity": k.severity,
                "tender_clause": k.tender_clause,
                "source_page": k.source_page,
                "decision": k.compliance_decision,
                "explanation": k.reason_for_criticality,
                "corrective_action": k.corrective_action,
            }
            for k in knockouts
        ],
        "compliance_matrix": matrix_rows,
        "proofgraph_summary": {
            "node_count": len(pg_nodes),
            "edge_count": len(pg_edges),
            "missing_evidence_count": sum(1 for d in decs if d.supporting_evidence_id is None),
        },
        "similar_work_evaluation": {
            "project_count": len(projects),
            "evaluations": [
                {
                    "status": e.qualification_status,
                    "reason": e.reason,
                }
                for e in exp_evals
            ],
        },
        "contradiction_radar": [
            {
                "field_category": c.field_category,
                "field_key": c.field_key,
                "severity": c.severity,
                "value_a": c.value_a,
                "page_a": c.page_a,
                "value_b": c.value_b,
                "page_b": c.page_b,
                "status": c.resolution_status,
            }
            for c in contradictions
        ],
        "clausedrift_impact": [
            {
                "classification": df.change_classification,
                "summary": df.change_summary,
                "stale_flagged": df.stale_decision_flagged,
                "review_status": df.review_status,
            }
            for df in diffs
        ],
        "pre_bid_queries": [
            {
                "category": q.issue_category,
                "source": f"{q.source_document or 'Tender'} (p.{q.source_page or '?'})",
                "question": q.edited_question or q.draft_question,
                "status": q.review_status,
            }
            for q in queries
        ],
        "corrective_action_plan": actions,
        "reliability_and_limitations": {
            "model_state": analysis.model_state,
            "documents_completed": sum(1 for d in docs if d.processing_status == "COMPLETED"),
            "documents_failed": sum(1 for d in docs if d.processing_status == "FAILED"),
            "unreadable_pages": sum(1 for p in pages if not p.is_readable),
            "failed_inference_outputs": sum(1 for r in raws if r.status != "success"),
            "open_reliability_findings": sum(1 for rf in rel_findings if rf.resolution_status == "OPEN"),
        },
        "disclaimer": DISCLAIMER_TEXT,
    }


def _render_pdf_bytes(snapshot: dict, report_id: uuid.UUID, version: int) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title="BidRakshak AI Tender Compliance Report",
    )
    styles = getSampleStyleSheet()
    navy = colors.HexColor("#10243A")
    blue = colors.HexColor("#2563EB")
    light_bg = colors.HexColor("#F5F7FA")

    h1 = ParagraphStyle("H1", parent=styles["Heading1"], textColor=navy, fontSize=16, spaceAfter=8)
    h2 = ParagraphStyle("H2", parent=styles["Heading2"], textColor=blue, fontSize=12, spaceBefore=10, spaceAfter=6)
    body = ParagraphStyle("Body", parent=styles["BodyText"], fontSize=9, leading=12)
    cell = ParagraphStyle("Cell", parent=styles["BodyText"], fontSize=8, leading=10)

    story: list = []
    es = snapshot["executive_summary"]

    story.append(Paragraph("BidRakshak AI — Tender Compliance & Rejection Risk Report", h1))
    story.append(Paragraph(f"Report ID: {report_id} · Version: v{version} · Generated: {snapshot['generated_at']}", body))
    story.append(Spacer(1, 8))

    story.append(Paragraph("1. Executive Summary", h2))
    story.append(
        Paragraph(
            f"<b>Tender:</b> {es['tender_title']} ({es['tender_reference'] or 'N/A'})<br/>"
            f"<b>Department:</b> {es['procuring_department'] or 'N/A'}<br/>"
            f"<b>Deadline:</b> {es['tender_deadline'] or 'Not explicitly extracted'}<br/>"
            f"<b>Decisions:</b> ACCEPT={es['decision_counts']['ACCEPT']}, "
            f"SEND_FOR_REVIEW={es['decision_counts']['SEND_FOR_REVIEW']}, "
            f"ABSTAIN={es['decision_counts']['ABSTAIN']}<br/>"
            f"<b>Critical Findings:</b> {es['critical_findings_count']}",
            body,
        )
    )
    story.append(Spacer(1, 6))

    story.append(Paragraph("2. Detailed Compliance Matrix", h2))
    matrix = snapshot["compliance_matrix"]
    if matrix:
        rows = [[
            Paragraph("<b>Requirement</b>", cell),
            Paragraph("<b>Tender Source</b>", cell),
            Paragraph("<b>Bidder Evidence</b>", cell),
            Paragraph("<b>Decision</b>", cell),
            Paragraph("<b>Explanation</b>", cell),
        ]]
        for m in matrix:
            rows.append([
                Paragraph(str(m["requirement"]), cell),
                Paragraph(str(m["tender_source"]), cell),
                Paragraph(str(m["bidder_evidence"]), cell),
                Paragraph(str(m["decision"]), cell),
                Paragraph(str(m["explanation"]), cell),
            ])
        tbl = Table(rows, colWidths=[34 * mm, 28 * mm, 28 * mm, 24 * mm, 64 * mm], repeatRows=1)
        tbl.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), navy),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("BACKGROUND", (0, 1), (-1, -1), light_bg),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ])
        )
        story.append(tbl)
    else:
        story.append(Paragraph("No compliance decisions recorded yet.", body))

    story.append(Spacer(1, 8))
    story.append(Paragraph("3. Knockout Risks & Corrective Actions", h2))
    for k in snapshot["knockout_risk_assessment"]:
        story.append(
            Paragraph(
                f"• <b>[P{k['priority_rank']} - {k['severity']}] {k['category']}</b> "
                f"(p.{k['source_page'] or '?'}): {k['explanation']} — <i>Action:</i> {k['corrective_action']}",
                body,
            )
        )

    story.append(Spacer(1, 8))
    story.append(Paragraph("4. Pre-Bid Clarification Questions", h2))
    for q in snapshot["pre_bid_queries"]:
        story.append(
            Paragraph(
                f"• <b>[{q['status']}] {q['category']}</b> ({q['source']}): {q['question']}",
                body,
            )
        )

    story.append(Spacer(1, 8))
    lim = snapshot["reliability_and_limitations"]
    story.append(Paragraph("5. Reliability & Processing Limitations", h2))
    story.append(
        Paragraph(
            f"Model State: {lim['model_state']} · Docs Completed: {lim['documents_completed']} · "
            f"Docs Failed: {lim['documents_failed']} · Unreadable Pages: {lim['unreadable_pages']} · "
            f"Open Reliability Findings: {lim['open_reliability_findings']}",
            body,
        )
    )

    story.append(Spacer(1, 10))
    story.append(Paragraph("6. Important Disclaimer", h2))
    story.append(Paragraph(snapshot["disclaimer"], body))

    def _footer(canvas, doc_obj):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#64748B"))
        canvas.drawString(16 * mm, 10 * mm, "BidRakshak AI — Track 3: Zero Silent Errors")
        canvas.drawRightString(A4[0] - 16 * mm, 10 * mm, f"Page {doc_obj.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return buf.getvalue()


async def generate_report(
    db: AsyncSession,
    *,
    analysis_id: uuid.UUID,
    user_id: uuid.UUID,
    report_format: str = "PDF",
    report_type: str = "TENDER_READINESS",
) -> GeneratedReport:
    settings = get_settings()
    snapshot = await build_report_snapshot(db, analysis_id=analysis_id)

    max_ver = (
        await db.execute(
            select(func.max(GeneratedReport.report_version)).where(GeneratedReport.analysis_id == analysis_id)
        )
    ).scalar_one()
    next_ver = (max_ver or 0) + 1
    report_id = uuid.uuid4()

    report_dir = Path(settings.storage_path) / "reports" / str(analysis_id)
    report_dir.mkdir(parents=True, exist_ok=True)
    ext = "pdf" if report_format == "PDF" else ("json" if report_format == "JSON" else "md")
    file_path = report_dir / f"{report_id}_v{next_ver}.{ext}"

    if report_format == "PDF":
        content_bytes = _render_pdf_bytes(snapshot, report_id, next_ver)
    elif report_format == "JSON":
        content_bytes = json.dumps(snapshot, indent=2).encode("utf-8")
    else:
        md = (
            f"# BidRakshak AI Compliance Report (v{next_ver})\n\n"
            f"- Tender: {snapshot['executive_summary']['tender_title']}\n"
            f"- Decisions: {snapshot['executive_summary']['decision_counts']}\n\n"
            f"## Disclaimer\n{snapshot['disclaimer']}\n"
        )
        content_bytes = md.encode("utf-8")

    file_path.write_bytes(content_bytes)
    checksum = hashlib.sha256(content_bytes).hexdigest()

    rec = GeneratedReport(
        id=report_id,
        analysis_id=analysis_id,
        created_by_user_id=user_id,
        report_type=report_type,
        report_format=report_format,
        report_version=next_ver,
        generation_status="COMPLETED",
        storage_path=str(file_path),
        file_checksum=checksum,
        snapshot_json=snapshot,
    )
    db.add(rec)
    db.add(
        AuditEvent(
            user_id=user_id,
            analysis_id=analysis_id,
            event_type="REPORT_GENERATED",
            details={"report_id": str(report_id), "version": next_ver, "format": report_format},
        )
    )
    await db.commit()
    await db.refresh(rec)
    return rec


async def export_csv_bytes(
    db: AsyncSession,
    *,
    analysis_id: uuid.UUID,
    kind: str,
) -> bytes:
    snapshot = await build_report_snapshot(db, analysis_id=analysis_id)
    buf = io.StringIO()
    writer = csv.writer(buf)

    if kind == "compliance":
        writer.writerow(["Requirement", "Tender Source", "Bidder Evidence", "Decision", "Explanation", "Required Action"])
        for r in snapshot["compliance_matrix"]:
            writer.writerow([
                sanitize_csv_cell(r["requirement"]),
                sanitize_csv_cell(r["tender_source"]),
                sanitize_csv_cell(r["bidder_evidence"]),
                sanitize_csv_cell(r["decision"]),
                sanitize_csv_cell(r["explanation"]),
                sanitize_csv_cell(r["required_action"]),
            ])
    elif kind == "findings":
        writer.writerow(["Priority", "Category", "Severity", "Source Page", "Decision", "Explanation", "Corrective Action"])
        for k in snapshot["knockout_risk_assessment"]:
            writer.writerow([
                sanitize_csv_cell(k["priority_rank"]),
                sanitize_csv_cell(k["category"]),
                sanitize_csv_cell(k["severity"]),
                sanitize_csv_cell(k["source_page"]),
                sanitize_csv_cell(k["decision"]),
                sanitize_csv_cell(k["explanation"]),
                sanitize_csv_cell(k["corrective_action"]),
            ])
    else:
        writer.writerow(["Category", "Source", "Question", "Status"])
        for q in snapshot["pre_bid_queries"]:
            writer.writerow([
                sanitize_csv_cell(q["category"]),
                sanitize_csv_cell(q["source"]),
                sanitize_csv_cell(q["question"]),
                sanitize_csv_cell(q["status"]),
            ])

    return buf.getvalue().encode("utf-8")

