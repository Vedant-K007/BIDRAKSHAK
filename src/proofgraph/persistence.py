"""SQLite and JSON persistence for ProofGraph and audit history."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from proofgraph.schemas import ProofGraph


class ProofGraphStore:
    """Persists ProofGraph snapshots in SQLite and optionally as JSON files."""

    def __init__(self, db_path: Path = Path("data/bidrakshak.db")) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS proof_graphs (
                    graph_id TEXT PRIMARY KEY,
                    created_at_utc TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def save(self, graph: ProofGraph, *, json_path: Path | None = None) -> None:
        """Save ProofGraph to SQLite (and optional JSON export)."""
        payload = graph.model_dump_json(indent=2)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO proof_graphs (graph_id, created_at_utc, payload_json)
                VALUES (?, ?, ?)
                """,
                (graph.graph_id, graph.created_at_utc, payload),
            )
            conn.commit()
        if json_path is not None:
            json_path.parent.mkdir(parents=True, exist_ok=True)
            json_path.write_text(payload, encoding="utf-8")

    def load(self, graph_id: str) -> ProofGraph | None:
        """Load a ProofGraph by graph_id from SQLite."""
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT payload_json FROM proof_graphs WHERE graph_id = ?",
                (graph_id,),
            ).fetchone()
        if row is None:
            return None
        return ProofGraph.model_validate_json(row[0])

    def list_ids(self) -> list[str]:
        """List stored ProofGraph IDs ordered newest first."""
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                "SELECT graph_id FROM proof_graphs ORDER BY created_at_utc DESC"
            ).fetchall()
        return [r[0] for r in rows]

