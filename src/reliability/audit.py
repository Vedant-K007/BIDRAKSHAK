"""Audit trail preserving original Patram outputs and reliability decisions."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class AuditEntry(BaseModel):
    """Single immutable audit event in the Zero Silent Errors pipeline."""

    timestamp_utc: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    stage: str
    requirement_id: str | None = None
    details: dict[str, Any] = Field(default_factory=dict)


class ReliabilityAuditLog(BaseModel):
    """Complete audit log for a tender evaluation run."""

    run_id: str
    attempt_1_raw_artifacts: list[str] = Field(default_factory=list)
    attempt_2_raw_artifacts: list[str] = Field(default_factory=list)
    reread_raw_artifacts: list[str] = Field(default_factory=list)
    entries: list[AuditEntry] = Field(default_factory=list)

    def record(self, stage: str, *, requirement_id: str | None = None, **details: Any) -> None:
        self.entries.append(
            AuditEntry(stage=stage, requirement_id=requirement_id, details=details)
        )

    def save(self, path: Path) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.model_dump_json(indent=2), encoding="utf-8")
        return path

