# Extraction Schema (`docs/EXTRACTION_SCHEMA.md`)

- **`RawInferenceOutput`**: `id`, `document_page_id`, `job_id`, `attempt_index`, `model_id`, `revision`, `backend`, `is_synthetic_fixture`, `config_snapshot`, `prompt_text`, `raw_output`, `status`, `error_type`, `error_message`, `latency_ms`, `created_at`.
- **`TenderRequirement`**: `id`, `analysis_id`, `requirement_key`, `category`, `requirement_name`, `extracted_value`, `normalized_value`, `source_document_id`, `raw_inference_id`, `source_page`, `source_text`, `extraction_status`, `evidence_type`, `model_version`, `validation_status`, `review_flag`, `user_correction_note`.

