# Inference Pipeline (`docs/INFERENCE_PIPELINE.md`)

1. `POST /api/v1/analyses/{analysis_id}/process` queues a `ProcessingJob`.
2. `run_extraction_job` iterates `DocumentPage` rows in `page_number` order.
3. Pages flagged unreadable by OpenCV are skipped and recorded as `UnreadablePageError` in `RawInferenceOutput`.
4. Each readable page PNG is sent to `infer_page_with_patram`, which persists the unmodified `RawInferenceOutput` to PostgreSQL and `storage/raw_outputs/`.
5. `retry-failed` re-runs only pages whose latest `RawInferenceOutput.status != "success"`.

