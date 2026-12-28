# BidRakshak AI — Milestone 1 Repository Audit (`docs/PROJECT_AUDIT.md`)

**Audit Date:** 2026-12-28  
**Repository Root:** `d:\BIDRAKSHAK`

---

## 1. Actual Directory Structure Observed

- Root files: `app.py`, `eval.py`, `pytest.ini`, `requirements.txt`, `.env.example`, `.gitignore`, `README.md`, `FAILURES.md`, `SECURITY_REVIEW.md`, `PROJECT_AUDIT.md` (note: `.env` is absent; `database/` at root does not exist—persistence is in `data/bidrakshak.db` and `src/proofgraph/persistence.py`).
- Legacy Streamlit & Domain Packages: `src/{patram, ingestion, extraction, reliability, proofgraph, clausedrift, similar_work, risk_intelligence, pipeline, ui, bidrakshak}/`
- Target Monorepo Scaffold (created in Milestone 1 prep): `backend/{app, tests, alembic, requirements.txt}`, `frontend/{public, src}`, `storage/{uploads, page_images, reports, raw_outputs}`
- Fixtures, Dataset & Scripts: `fixtures/`, `dataset/`, `scripts/`, `artifacts/`, `tests/`, `docs/`

---

## 2. Per-Module Classification

| File / Module | Purpose | Status | Dependencies | Executes / Connected | Model / Fixture | Tests | Reusable in FastAPI? |
|---|---|---|---|---|---|---|---|
| `src/patram/config.py` | Validated `PatramConfig` (`bharatgenai/Patram1.5-7B`, `trust_remote_code=True`, `SecretStr`) | **FUNCTIONAL** | `pydantic`, `python-dotenv` | Yes; connected to `loader.py`, `inference.py`, `app.py` | Config only | `test_phase1.py` | **Yes** (migrated to `backend/app/patram/config.py`) |
| `src/patram/exceptions.py` | Shared exception hierarchy (`PatramUnavailableError`, `PatramLoadError`, `PatramAccessError`, `PatramMemoryError`, `PatramInferenceError`) | **FUNCTIONAL** | Stdlib | Yes; connected across `patram/` and `app.py` | N/A | `test_startup.py` | **Yes** |
| `src/patram/loader.py` | Official `AutoProcessor` + `AutoModelForImageTextToText` loader & error classifier | **PARTIALLY_FUNCTIONAL** | `torch`, `transformers`, `accelerate` | Code executes, but live load fails locally (401 gated / no CUDA / 6 GB VRAM) | Real Patram interface | `test_phase1.py` (mocked) | **Yes** |
| `src/patram/inference.py` | Transformers & vLLM inference + raw JSON artifact saver | **PARTIALLY_FUNCTIONAL** | `requests`, `PIL`, `torch` | `vllm` & `transformers` paths tested; live execution blocked locally | Real Patram interface | `test_phase1.py` | **Yes** |
| `src/bidrakshak/inference/*` | Legacy Phase 1 Patram client & env check | **PARTIALLY_FUNCTIONAL** | `transformers`, `requests` | Duplicate of `src/patram/` | Real + `fixture_dev` | `test_phase1_patram.py` | Retire after migration |
| `src/ingestion/pdf_renderer.py` | PyMuPDF (`fitz`) 1-indexed PDF-to-PNG renderer | **FUNCTIONAL** | `PyMuPDF`, `pydantic` | Yes; connected to `tender_extractor.py` & `orchestrator.py` | Real PDFs | `test_phase1.py` | **Yes** |
| `src/extraction/*` (`schemas.py`, `normalizers.py`, `validators.py`, `tender_extractor.py`) | 6-category tender schemas, Indian currency/date normalizers, multi-page extractor | **FUNCTIONAL** | `fitz`, `pydantic`, `patram` | Yes; connected to `orchestrator.py` | Synthetic runner in tests | `test_extraction.py`, `test_audit_improvements.py` | **Yes** |
| `src/reliability/*` (`decision_engine.py`, `disagreement.py`, `re_read.py`, `audit.py`) | Zero Silent Errors dual-attempt engine, prompt-injection screen, targeted re-read | **FUNCTIONAL** | `pydantic`, `patram`, `extraction` | Yes; connected to `orchestrator.py` | Synthetic in tests | `test_decision_engine.py` | **Yes** |
| `src/proofgraph/*` (`schemas.py`, `classifier.py`, `service.py`, `persistence.py`) | 5-stage evidence mapping, doc classifier, SQLite `proof_graphs` store | **FUNCTIONAL** | `pydantic`, `sqlite3` | Yes; `persistence.py` is SQLite-only | Synthetic in tests | `test_proofgraph.py` | Logic **Yes** (`backend/app/evidence/`); DB replaced by PostgreSQL |
| `src/clausedrift/*` (`schemas.py`, `engine.py`) | Corrigendum diff, explicit precedence, stale-`ACCEPT` prevention | **FUNCTIONAL** | `pydantic`, `extraction`, `reliability` | Yes; connected to `orchestrator.py` | Synthetic in tests | `test_clausedrift.py` | **Yes** |
| `src/similar_work/*` (`schemas.py`, `solver.py`) | Certificate-by-certificate qualification & aggregation rules | **FUNCTIONAL** | `pydantic`, `extraction` | Yes; wired in demo mode | Synthetic in tests | `test_similar_work.py` | **Yes** |
| `src/risk_intelligence/*` (`prebid.py`, `contradiction_radar.py`, `expiry_checker.py`, `emd_validator.py`, `knockout_screen.py`, `quality_and_injection.py`) | Pre-Bid queries, Contradiction Radar, Expiry, EMD, Knockout Screen, OpenCV quality | **FUNCTIONAL** | `cv2`, `numpy`, `pydantic` | Yes; OpenCV runs on real PNGs | Synthetic in tests | `test_risk_intelligence.py` | **Yes** |
| `src/pipeline/report_generator.py` | Markdown & JSON Tender Readiness Report generator | **FUNCTIONAL** | `pydantic` | Yes; connected to `app.py` | Real/demo bundles | `test_pipeline_e2e.py` | **Yes** |
| `src/pipeline/orchestrator.py` | End-to-end orchestrator + SQLite `analysis_runs` store + `load_synthetic_demo_bundle` | **PARTIALLY_FUNCTIONAL** | All `src/` modules, `sqlite3` | Works for demo & mocked runs; live Patram blocked locally; SQLite JSON blobs only | Both | `test_pipeline_e2e.py`, `test_audit_improvements.py` | Orchestration **Yes**; DB replaced by PostgreSQL |
| `app.py` & `src/ui/styles.py` | 12-view Streamlit application | **FUNCTIONAL** (Streamlit) | `streamlit`, `pandas`, `PIL` | Starts cleanly (`AppTest`), connected to `orchestrator.py` | Demo + live upload | `test_startup.py` | **No** (replaced by React frontend) |
| `eval.py` & `dataset/*` | 3-mode evaluation harness on 10 held-out synthetic cases | **SYNTHETIC_ONLY** | `pandas` | Executes cleanly (`artifacts/eval_results.csv`) | Synthetic fixtures | Verified via CLI | **Yes** (keep at root) |
| `backend/app/{api,core,database,models,schemas,services,main.py}` | FastAPI + PostgreSQL + Alembic layer | **NOT_IMPLEMENTED** | `fastapi`, `sqlalchemy`, `alembic` | Directory scaffolded only | N/A | `test_milestone1_migration.py` | Target architecture |
| `frontend/` | React + TypeScript + Vite + Tailwind + shadcn/ui | **NOT_IMPLEMENTED** | `node`, `npm`, `vite` | Directory scaffolded only | N/A | None yet | Target architecture |

---

## 3. Patram 1.5 Audit (`bharatgenai/Patram1.5-7B`)

- **Model Identifier:** `bharatgenai/Patram1.5-7B` (enforced by `PatramConfig._validate_model_id`; revision `02bef1fe7f87ee19288aacca852a7314567e3d96` observed via `HfApi().model_info`).
- **Official Loading:** Uses `AutoProcessor.from_pretrained(..., trust_remote_code=True)` and `AutoModelForImageTextToText.from_pretrained(..., trust_remote_code=True, torch_dtype=..., device_map="auto")`.
- **Image Processing & Inference:** PyMuPDF renders PDF pages to RGB PNGs; `processor.tokenizer.apply_chat_template` + `model.generate(..., do_sample=False)` + `processor.post_process_image_text_to_text` (Transformers) or base64 PNG `/v1/chat/completions` (`vLLM`).
- **Raw Output Persistence & Error Handling:** `PatramExecutionRecord` saves `raw_output` unmodified to `raw_outputs/*.json`; distinguishes `PatramAccessError`, `PatramMemoryError`, `PatramLoadError`, and `PatramInferenceError` under base `PatramUnavailableError`.
- **Hardware & Access Reality:** Local machine has `torch 2.11.0+cpu` (`cuda_available: false`), `NVIDIA GeForce RTX 3050 6GB Laptop GPU` (`6144 MiB` VRAM, insufficient for ~14–16 GB 7B weights), `accelerate` missing, and no `HF_TOKEN`. Live execution (`scripts/run_patram_test.py`) honestly failed with `PatramAccessError` (HTTP `401` gated repo). **No other model was substituted.**

