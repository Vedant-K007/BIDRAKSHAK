"""Milestone 1 verification tests for migrated backend/app modules."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

BACKEND_APP = str(Path(__file__).resolve().parents[1] / "app")


def test_migrated_backend_modules_import_without_circular_errors() -> None:
    if BACKEND_APP not in sys.path:
        sys.path.insert(0, BACKEND_APP)

    modules = [
        "patram",
        "patram.config",
        "patram.exceptions",
        "patram.loader",
        "patram.inference",
        "ingestion.pdf_renderer",
        "extraction.schemas",
        "extraction.normalizers",
        "extraction.validators",
        "extraction.tender_extractor",
        "reliability.decision_engine",
        "reliability.disagreement",
        "reliability.re_read",
        "reliability.audit",
        "evidence.schemas",
        "evidence.classifier",
        "evidence.service",
        "clausedrift.schemas",
        "clausedrift.engine",
        "similar_work.schemas",
        "similar_work.solver",
        "risk_intelligence.prebid",
        "risk_intelligence.contradiction_radar",
        "risk_intelligence.expiry_checker",
        "risk_intelligence.emd_validator",
        "risk_intelligence.knockout_screen",
        "risk_intelligence.quality_and_injection",
    ]
    for mod_name in modules:
        mod = importlib.import_module(mod_name)
        assert mod is not None

