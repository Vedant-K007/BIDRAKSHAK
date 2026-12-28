"""Dashboard API endpoints aggregating real PostgreSQL/SQLite records for the user."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.endpoints.analyses import _get_owned_analysis
from app.core.dependencies import get_current_user
from app.core.exceptions import ErrorResponse
from app.database.session import get_db
from app.models.analysis import Analysis, AnalysisStatus
from app.models.audit_event import AuditEvent
from app.models.compliance_decision import ComplianceDecision
from app.models.contradiction import Contradiction
from app.models.document import Document
from app.models.knockout_finding import KnockoutFinding
from app.models.processing_job import JobStatus, ProcessingJob
from app.models.reliability_finding import ReliabilityFinding
from app.models.tender_requirement import TenderRequirement
from app.models.user import User
from app.schemas.dashboard import (
    DashboardActionItem,
    DashboardActivityItem,
    DashboardAnalysisItem,
    DashboardOverviewResponse,
    DashboardReadinessResponse,
    DashboardRecentAnalysesResponse,
)

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

_SEV_RANK = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}


@router.get(
    "/overview",
    response_model=DashboardOverviewResponse,
    summary="Aggregated dashboard metrics derived from real user analyses",
    responses={401: {"model": ErrorResponse}},
)
async def get_dashboard_overview(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DashboardOverviewResponse:
    user_analyses = select(Analysis.id).where(Analysis.user_id == current_user.id)

    total_analyses = (
        await db.execute(select(func.count()).select_from(Analysis).where(Analysis.user_id == current_user.id))
    ).scalar_one()

    active_processing = (
        await db.execute(
            select(func.count())
            .select_from(ProcessingJob)
            .where(
                ProcessingJob.analysis_id.in_(user_analyses),
                ProcessingJob.status.in_([JobStatus.UPLOADED, JobStatus.VALIDATING, JobStatus.EXTRACTING_METADATA, JobStatus.PROCESSING_PAGES, JobStatus.RENDERING_PAGES]),
            )
        )
    ).scalar_one()

    completed_analyses = (
        await db.execute(
            select(func.count())
            .select_from(Analysis)
            .where(Analysis.user_id == current_user.id, Analysis.status == AnalysisStatus.COMPLETED)
        )
    ).scalar_one()

    ko_critical = (
        await db.execute(
            select(func.count())
            .select_from(KnockoutFinding)
            .where(
                KnockoutFinding.analysis_id.in_(user_analyses),
                KnockoutFinding.severity == "CRITICAL",
                KnockoutFinding.action_status != "RESOLVED",
            )
        )
    ).scalar_one()

    rel_critical = (
        await db.execute(
            select(func.count())
            .select_from(ReliabilityFinding)
            .where(
                ReliabilityFinding.analysis_id.in_(user_analyses),
                ReliabilityFinding.severity == "CRITICAL",
                ReliabilityFinding.resolution_status == "OPEN",
            )
        )
    ).scalar_one()

    pending_reviews = (
        await db.execute(
            select(func.count())
            .select_from(ComplianceDecision)
            .where(
                ComplianceDecision.analysis_id.in_(user_analyses),
                ComplianceDecision.is_current.is_(True),
                ComplianceDecision.decision == "SEND_FOR_REVIEW",
            )
        )
    ).scalar_one()

    documents_processed = (
        await db.execute(
            select(func.count())
            .select_from(Document)
            .where(
                Document.analysis_id.in_(user_analyses),
                Document.processing_status == "COMPLETED",
            )
        )
    ).scalar_one()

    return DashboardOverviewResponse(
        total_analyses=total_analyses,
        active_processing=active_processing,
        completed_analyses=completed_analyses,
        critical_risks=ko_critical + rel_critical,
        pending_reviews=pending_reviews,
        documents_processed=documents_processed,
    )


@router.get(
    "/recent-analyses",
    response_model=DashboardRecentAnalysesResponse,
    summary="List recent analyses with document, requirement, decision, and risk counts",
    responses={401: {"model": ErrorResponse}},
)
async def get_recent_analyses(
    search: str | None = Query(default=None),
    status: str | None = Query(default=None),
    days: int | None = Query(default=None, ge=1, le=365),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DashboardRecentAnalysesResponse:
    q = select(Analysis).where(Analysis.user_id == current_user.id)
    if status:
        q = q.where(Analysis.status == status)
    if search:
        like = f"%{search.strip()}%"
        q = q.where(
            Analysis.name.ilike(like)
            | Analysis.tender_reference.ilike(like)
            | Analysis.procuring_department.ilike(like)
        )
    if days:
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        q = q.where(Analysis.updated_at >= cutoff)

    all_rows = (await db.execute(q.order_by(Analysis.updated_at.desc()))).scalars().all()
    total = len(all_rows)
    paged = all_rows[skip : skip + limit]

    items: list[DashboardAnalysisItem] = []
    for a in paged:
        doc_count = (
            await db.execute(select(func.count()).select_from(Document).where(Document.analysis_id == a.id))
        ).scalar_one()
        req_count = (
            await db.execute(
                select(func.count()).select_from(TenderRequirement).where(TenderRequirement.analysis_id == a.id)
            )
        ).scalar_one()
        decs = (
            await db.execute(
                select(ComplianceDecision.decision).where(
                    ComplianceDecision.analysis_id == a.id,
                    ComplianceDecision.is_current.is_(True),
                )
            )
        ).scalars().all()
        crit_ko = (
            await db.execute(
                select(func.count())
                .select_from(KnockoutFinding)
                .where(
                    KnockoutFinding.analysis_id == a.id,
                    KnockoutFinding.severity == "CRITICAL",
                    KnockoutFinding.action_status != "RESOLVED",
                )
            )
        ).scalar_one()
        crit_rel = (
            await db.execute(
                select(func.count())
                .select_from(ReliabilityFinding)
                .where(
                    ReliabilityFinding.analysis_id == a.id,
                    ReliabilityFinding.severity == "CRITICAL",
                    ReliabilityFinding.resolution_status == "OPEN",
                )
            )
        ).scalar_one()

        items.append(
            DashboardAnalysisItem(
                id=a.id,
                name=a.name,
                tender_reference=a.tender_reference,
                procuring_department=a.procuring_department,
                status=a.status.value if hasattr(a.status, "value") else str(a.status),
                model_state=a.model_state,
                document_count=doc_count,
                requirement_count=req_count,
                critical_risk_count=crit_ko + crit_rel,
                accept_count=sum(1 for d in decs if d == "ACCEPT"),
                review_count=sum(1 for d in decs if d == "SEND_FOR_REVIEW"),
                abstain_count=sum(1 for d in decs if d == "ABSTAIN"),
                created_at=a.created_at,
                updated_at=a.updated_at,
            )
        )

    return DashboardRecentAnalysesResponse(items=items, total=total)


@router.get(
    "/action-items",
    response_model=list[DashboardActionItem],
    summary="Prioritized actionable findings across the user's analyses",
    responses={401: {"model": ErrorResponse}},
)
async def get_dashboard_action_items(
    analysis_id: uuid.UUID | None = Query(default=None),
    limit: int = Query(default=12, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[DashboardActionItem]:
    analyses = (
        await db.execute(select(Analysis).where(Analysis.user_id == current_user.id))
    ).scalars().all()
    a_map = {a.id: a.name for a in analyses}
    target_ids = [analysis_id] if analysis_id and analysis_id in a_map else list(a_map.keys())
    if not target_ids:
        return []

    items: list[DashboardActionItem] = []

    kos = (
        await db.execute(
            select(KnockoutFinding).where(
                KnockoutFinding.analysis_id.in_(target_ids),
                KnockoutFinding.action_status != "RESOLVED",
            )
        )
    ).scalars().all()
    for k in kos:
        items.append(
            DashboardActionItem(
                id=f"ko-{k.id}",
                analysis_id=k.analysis_id,
                analysis_name=a_map.get(k.analysis_id, "Tender"),
                severity=k.severity,
                title=k.category.replace("_", " ").title(),
                reason=k.reason_for_criticality,
                source_reference=f"p.{k.source_page}" if k.source_page else None,
                recommended_action=k.corrective_action,
                target_route="/knockout",
                module="Knockout Screening",
            )
        )

    rfs = (
        await db.execute(
            select(ReliabilityFinding).where(
                ReliabilityFinding.analysis_id.in_(target_ids),
                ReliabilityFinding.resolution_status == "OPEN",
            )
        )
    ).scalars().all()
    for r in rfs:
        items.append(
            DashboardActionItem(
                id=f"rf-{r.id}",
                analysis_id=r.analysis_id,
                analysis_name=a_map.get(r.analysis_id, "Tender"),
                severity=r.severity,
                title=r.reason_code.replace("_", " ").title(),
                reason=r.explanation,
                source_reference=", ".join(r.page_references) if r.page_references else None,
                recommended_action=r.recommended_action,
                target_route="/reliability",
                module="Reliability Center",
            )
        )

    cons = (
        await db.execute(
            select(Contradiction).where(
                Contradiction.analysis_id.in_(target_ids),
                Contradiction.resolution_status == "OPEN",
            )
        )
    ).scalars().all()
    for c in cons:
        items.append(
            DashboardActionItem(
                id=f"con-{c.id}",
                analysis_id=c.analysis_id,
                analysis_name=a_map.get(c.analysis_id, "Tender"),
                severity=c.severity,
                title=f"Conflict on {c.field_key}",
                reason=c.explanation,
                source_reference=f"p.{c.page_a} vs p.{c.page_b}",
                recommended_action="Resolve discrepancy in Contradiction Radar.",
                target_route="/contradictions",
                module="Contradiction Radar",
            )
        )

    items.sort(key=lambda x: _SEV_RANK.get(x.severity, 9))
    return items[:limit]


@router.get(
    "/activity",
    response_model=list[DashboardActivityItem],
    summary="Recent audit activity timeline for the authenticated user",
    responses={401: {"model": ErrorResponse}},
)
async def get_dashboard_activity(
    limit: int = Query(default=12, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[DashboardActivityItem]:
    analyses = (
        await db.execute(select(Analysis).where(Analysis.user_id == current_user.id))
    ).scalars().all()
    a_map = {a.id: a.name for a in analyses}

    events = (
        await db.execute(
            select(AuditEvent)
            .where(AuditEvent.user_id == current_user.id)
            .order_by(AuditEvent.created_at.desc())
            .limit(limit)
        )
    ).scalars().all()

    out: list[DashboardActivityItem] = []
    for ev in events:
        route = f"/analyses/{ev.analysis_id}" if ev.analysis_id else "/"
        out.append(
            DashboardActivityItem(
                id=ev.id,
                event_type=ev.event_type,
                description=ev.event_type.replace("_", " ").title(),
                analysis_id=ev.analysis_id,
                analysis_name=a_map.get(ev.analysis_id) if ev.analysis_id else None,
                target_route=route,
                created_at=ev.created_at,
            )
        )
    return out


@router.get(
    "/readiness/{analysis_id}",
    response_model=DashboardReadinessResponse,
    summary="Evidence-grounded readiness summary for a selected analysis",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def get_dashboard_readiness(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DashboardReadinessResponse:
    analysis = await _get_owned_analysis(db, analysis_id, current_user)
    req_count = (
        await db.execute(
            select(func.count()).select_from(TenderRequirement).where(TenderRequirement.analysis_id == analysis_id)
        )
    ).scalar_one()
    decs = (
        await db.execute(
            select(ComplianceDecision).where(
                ComplianceDecision.analysis_id == analysis_id,
                ComplianceDecision.is_current.is_(True),
            )
        )
    ).scalars().all()

    accept_count = sum(1 for d in decs if d.decision == "ACCEPT")
    review_count = sum(1 for d in decs if d.decision == "SEND_FOR_REVIEW")
    abstain_count = sum(1 for d in decs if d.decision == "ABSTAIN")
    missing_docs = sum(1 for d in decs if d.supporting_evidence_id is None)

    return DashboardReadinessResponse(
        analysis_id=analysis.id,
        analysis_name=analysis.name,
        total_requirements=req_count,
        accept_count=accept_count,
        send_for_review_count=review_count,
        abstain_count=abstain_count,
        unresolved_mandatory_count=review_count + abstain_count,
        missing_supporting_docs=missing_docs,
        disclaimer="Readiness indicators summarize the current evidence assessment. They do not guarantee tender acceptance.",
    )

