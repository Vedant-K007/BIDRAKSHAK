# Patram 1.5 Integration (`docs/PATRAM_INTEGRATION.md`)

- **Model:** `bharatgenai/Patram1.5-7B` (`AutoProcessor` + `AutoModelForImageTextToText` with `trust_remote_code=True`, or `vllm serve "bharatgenai/Patram1.5-7B"`).
- **Singleton & Concurrency:** `backend/app/services/patram_service.py` uses a thread-safe singleton (`_MODEL_LOCK`) so the model is never reloaded per page, and an `asyncio.Semaphore(1)` to prevent concurrent GPU OOM.
- **No Silent Fallback:** Live mode (`use_synthetic_fixture=False`) never falls back to another model or synthetic data. Synthetic fixture mode is strictly opt-in and labelled `SYNTHETIC_FIXTURE_NOT_PATRAM`.

