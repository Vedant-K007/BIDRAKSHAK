"""Phase 4 tests for ProofGraph evidence traceability and persistence."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest
from pydantic import ValidationError

from extraction.schemas import ExtractedField, StructuredTenderExtraction
from patram.config import PatramConfig
from proofgraph.persistence import ProofGraphStore
from proofgraph.schemas import BidderEvidenceItem, ProofNode
from proofgraph.service import ProofGraphService
from reliability.decision_engine import SupportingEvidence, ZeroSilentErrorsEngine


def _make_sample_extraction() -> StructuredTenderExtraction:
    ext = StructuredTenderExtraction(
        is_synthetic_fixture=True,
        model_id="SYNTHETIC_FIXTURE_NOT_PATRAM",
        documents_processed=["tender.pdf"],
    )
    ext.financial.emd_exemption_conditions = ExtractedField(
        value="Exempted for valid MSE / Udyam Registered Bidders",
        source_document="tender.pdf",
        page_number=1,
        source_text="EMD Amount: INR 2,50,000 (Exempted for valid MSE / Udyam Registered Bidders)",
        extraction_status="EXTRACTED",
    )
    ext.financial.minimum_annual_turnover = ExtractedField(
        value="INR 1.50 Crore",
        source_document="tender.pdf",
        page_number=1,
        source_text="Minimum Average Annual Turnover: INR 1.50 Crore",
        extraction_status="EXTRACTED",
    )
    ext.technical.similar_work_definition = ExtractedField(
        value="IT hardware supply orders",
        source_document="tender.pdf",
        page_number=2,
        source_text="Similar Work Experience: IT hardware supply orders",
        extraction_status="EXTRACTED",
    )
    return ext


def test_proofgraph_five_stage_distinction_and_unlinked_evidence() -> None:
    ext = _make_sample_extraction()
    sup_map = {
        "financial.emd_exemption_conditions": SupportingEvidence(
            requirement_id="financial.emd_exemption_conditions",
            supporting_document="udyam_cert.pdf",
            supporting_page=1,
            supporting_text="Udyam Registration Certificate - Micro Enterprise",
            evidence_status="FOUND",
        ),
        "financial.minimum_annual_turnover": SupportingEvidence(
            requirement_id="financial.minimum_annual_turnover",
            supporting_document="turnover_cert.pdf",
            supporting_page=1,
            supporting_text="CA-certified turnover INR 1.80 Crore",
            evidence_status="FOUND",
        ),
    }

    engine = ZeroSilentErrorsEngine(PatramConfig())
    dec_summary = engine.evaluate(
        ext,
        ext.model_copy(deep=True),
        supporting_evidence=sup_map,
        require_supporting_evidence=False,
    )

    bidder_items = [
        BidderEvidenceItem(
            evidence_id="ev-udyam",
            document_name="udyam_cert.pdf",
            page_number=1,
            extracted_text="Udyam Registration Certificate - Micro Enterprise",
            mapped_requirement_ids=["financial.emd_exemption_conditions"],
            valid_until_raw="31-12-2027",
        ),
        BidderEvidenceItem(
            evidence_id="ev-expired-turnover",
            document_name="turnover_cert.pdf",
            page_number=1,
            extracted_text="CA-certified Annual Turnover Certificate: INR 1.80 Crore",
            mapped_requirement_ids=["financial.minimum_annual_turnover"],
            valid_until_raw="01-01-2026",  # Expired relative to 2026-12-28
        ),
        BidderEvidenceItem(
            evidence_id="ev-unlinked",
            document_name="company_brochure.pdf",
            page_number=3,
            extracted_text="Product brochure for desktop systems",
            mapped_requirement_ids=[],
        ),
    ]

    graph = ProofGraphService().build(
        ext,
        dec_summary,
        bidder_items,
        reference_date=date(2026, 12, 28),
    )

    # 1. Valid Udyam -> all 5 stages True
    udyam_node = graph.get_node("financial.emd_exemption_conditions")
    assert udyam_node is not None
    assert udyam_node.requirement_exists is True
    assert udyam_node.evidence_found is True
    assert udyam_node.evidence_relevant is True
    assert udyam_node.evidence_sufficient is True
    assert udyam_node.evidence_verified is True
    assert udyam_node.currency_status == "CURRENT"
    assert udyam_node.supporting_document == "udyam_cert.pdf"
    assert udyam_node.supporting_page == 1

    # 2. Expired Turnover -> found & relevant, but NOT sufficient & NOT verified
    turnover_node = graph.get_node("financial.minimum_annual_turnover")
    assert turnover_node is not None
    assert turnover_node.evidence_found is True
    assert turnover_node.evidence_relevant is True
    assert turnover_node.currency_status == "EXPIRED"
    assert turnover_node.evidence_sufficient is False
    assert turnover_node.evidence_verified is False
    assert "financial.minimum_annual_turnover" in graph.contradictory_requirements

    # 3. Missing evidence for similar_work_definition
    assert "technical.similar_work_definition" in graph.missing_evidence_requirements

    # 4. Unlinked evidence tracked
    assert len(graph.unlinked_evidence) == 1
    assert graph.unlinked_evidence[0].evidence_id == "ev-unlinked"


def test_proof_node_rejects_fabricated_references() -> None:
    with pytest.raises(ValidationError):
        ProofNode(
            requirement_id="financial.emd_amount",
            requirement_name="Emd Amount",
            requirement_exists=True,
            evidence_found=True,
            evidence_relevant=True,
            evidence_sufficient=False,
            evidence_verified=False,
            sufficiency_status="INSUFFICIENT",
            currency_status="UNKNOWN",
            final_decision="SEND_FOR_REVIEW",
            what_tender_demands="EMD INR 2,50,000",
            satisfying_document_type="EMD Proof",
            evidence_found_summary="Missing",
            is_sufficient=False,
            decision_explanation="Missing supporting doc",
            supporting_document=None,
            supporting_page=None,
            supporting_text=None,
        )


def test_proofgraph_sqlite_and_json_persistence(tmp_path: Path) -> None:
    ext = _make_sample_extraction()
    engine = ZeroSilentErrorsEngine(PatramConfig())
    dec_summary = engine.evaluate(ext, ext.model_copy(deep=True))
    graph = ProofGraphService().build(ext, dec_summary, [])

    store = ProofGraphStore(db_path=tmp_path / "test.db")
    json_out = tmp_path / "graph.json"
    store.save(graph, json_path=json_out)

    assert json_out.exists()
    assert graph.graph_id in store.list_ids()
    loaded = store.load(graph.graph_id)
    assert loaded is not None
    assert loaded.graph_id == graph.graph_id
    assert len(loaded.nodes) == len(graph.nodes)

