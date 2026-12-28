"""Copy reusable domain modules from src/ into backend/app/ cleanly."""

from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
APP = ROOT / "backend" / "app"


def main() -> None:
    for pkg in (
        "patram",
        "ingestion",
        "extraction",
        "reliability",
        "clausedrift",
        "similar_work",
        "risk_intelligence",
    ):
        for f in (SRC / pkg).glob("*.py"):
            text = f.read_text(encoding="utf-8").replace("from proofgraph.", "from evidence.")
            (APP / pkg / f.name).write_text(text, encoding="utf-8")

    for f in (SRC / "proofgraph").glob("*.py"):
        if f.name == "persistence.py":
            continue
        text = f.read_text(encoding="utf-8").replace("from proofgraph.", "from evidence.")
        text = text.replace("from evidence.persistence import ProofGraphStore\n", "")
        text = text.replace('    "ProofGraphStore",\n', "")
        (APP / "evidence" / f.name).write_text(text, encoding="utf-8")

    shutil.copy2(SRC / "pipeline" / "report_generator.py", APP / "reporting" / "report_generator.py")

    for pkg in (
        ".",
        "api",
        "api/v1",
        "api/v1/endpoints",
        "core",
        "database",
        "models",
        "schemas",
        "services",
        "reporting",
    ):
        init_p = APP / pkg / "__init__.py"
        if not init_p.exists():
            init_p.write_text('"""BidRakshak AI backend package."""\n', encoding="utf-8")

    print("MIGRATION_COPY_COMPLETE")


if __name__ == "__main__":
    main()

