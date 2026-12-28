"""Downloadable Tender Readiness Report generator from actual AnalysisBundle data."""

from __future__ import annotations

from pipeline.orchestrator import AnalysisBundle


def generate_markdown_report(bundle: AnalysisBundle) -> str:
    """Render a structured Markdown Tender Readiness Report from real analysis data."""
    counts = bundle.decision_summary.counts()
    ext = bundle.extraction
    lines: list[str] = [
        f"# BidRakshak AI — Tender Readiness Report",
        "",
        f"- **Run ID:** `{bundle.run_id}`",
        f"- **Generated (UTC):** {bundle.created_at_utc}",
        f"- **Mode:** {'SYNTHETIC DEMO FIXTURE (Not live Patram)' if bundle.is_synthetic_fixture else f'Patram 1.5 ({bundle.patram_backend_used})'}",
        f"- **Tender Title:** {bundle.title}",
        f"- **Tender Reference:** {ext.identity.tender_reference_number.value or 'Not found'}",
        f"- **Department:** {ext.identity.department.value or 'Not found'}",
        "",
        "## 1. Important Deadlines",
        f"- **Clarification / Pre-Bid Query Deadline:** {ext.timeline.clarification_deadline.value or 'Not stated'}",
        f"- **Submission Deadline:** {ext.timeline.submission_deadline.value or 'Not stated'}",
        f"- **Opening Date:** {ext.timeline.opening_date.value or 'Not stated'}",
        "",
        "## 2. Compliance Summary",
        f"- **ACCEPT:** {counts['ACCEPT']}",
        f"- **SEND_FOR_REVIEW:** {counts['SEND_FOR_REVIEW']}",
        f"- **ABSTAIN:** {counts['ABSTAIN']}",
        "",
        "## 3. Knockout-First Key Risks",
    ]
    if not bundle.knockout_screen.findings:
        lines.append("- No knockout risks flagged.")
    else:
        for f in bundle.knockout_screen.findings:
            loc = f" ({f.source_document} p.{f.source_page})" if f.source_document else ""
            lines.append(f"- **[{f.category}] {f.title}**{loc}: {f.explanation} *Action:* {f.recommended_action}")

    lines.extend(["", "## 4. Missing Supporting Documents"])
    if not bundle.proof_graph.missing_evidence_requirements:
        lines.append("- None flagged.")
    else:
        for req_id in bundle.proof_graph.missing_evidence_requirements:
            node = bundle.proof_graph.get_node(req_id)
            if node:
                lines.append(f"- **{node.requirement_name}** (`{req_id}`): Requires {node.satisfying_document_type}")

    lines.extend(["", "## 5. Evidence References & Unresolved Issues"])
    for dec in bundle.decision_summary.decisions:
        if dec.source_document or dec.unresolved_issues:
            src = f"{dec.source_document} p.{dec.source_page}" if dec.source_document else "N/A"
            sup = f"{dec.supporting_document} p.{dec.supporting_page}" if dec.supporting_document else "None"
            lines.append(f"- **{dec.requirement_name}** -> `{dec.decision}` | Source: {src} | Supporting: {sup} | {dec.reason}")

    return "\n".join(lines) + "\n"


def generate_json_report(bundle: AnalysisBundle) -> str:
    """Export the full AnalysisBundle as formatted JSON."""
    return bundle.model_dump_json(indent=2)

