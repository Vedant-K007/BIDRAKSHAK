# Patram Test Results (`docs/PATRAM_TEST_RESULTS.md`)

- **Live Model Execution Attempt (`scripts/run_patram_test.py`):**
  - Pages attempted: `1` (`synthetic_tender_sample_page_1.png`, 1653×2339 px).
  - Result: `failed` (`PatramAccessError`, HTTP `401` gated repo — no `HF_TOKEN`, CPU-only PyTorch, 6 GB VRAM).
- **Synthetic Fixture Extraction Test (`backend/tests/test_milestone5_extraction.py`):**
  - Pages processed in synthetic fixture mode: `2` of `2` (`is_synthetic_fixture=True`, `model_id="SYNTHETIC_FIXTURE_NOT_PATRAM"`).
  - Real Patram failure handling test: Verified `JobStatus.FAILED` and `pages_failed=2` without fabricated requirements.

