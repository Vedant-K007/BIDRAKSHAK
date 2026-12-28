# BidRakshak AI — Two-Page Technical Write-Up

## 1. Problem & Track 3 Alignment (Zero Silent Errors)
Indian MSMEs frequently lose public procurement bids due to avoidable technical disqualifications: missed corrigenda, expired certificates, mismatched turnover figures across documents, or misunderstood "similar-work" aggregation rules. Standard LLM/OCR wrappers introduce **silent errors**—hallucinating missing fields, trusting model agreement without page evidence, or keeping stale `ACCEPT` decisions after an amendment changes a threshold.

BidRakshak AI enforces **Zero Silent Errors** by separating visual reading (`bharatgenai/Patram1.5-7B`) from deterministic verification, requiring page-level verbatim evidence for every non-null claim, and restricting all decisions to `ACCEPT`, `SEND_FOR_REVIEW`, or `ABSTAIN`.

## 2. Core Technical Architecture
1. **Patram 1.5 Integration (`src/patram/`)**: Implements the exact Hugging Face model card interfaces (`AutoProcessor` + `AutoModelForImageTextToText` with `trust_remote_code=True`, and `vLLM` `/v1/chat/completions`). Raw outputs are persisted unmodified. When local hardware (e.g., 6 GB VRAM) or gated `HF_TOKEN` access prevents execution, the system fails honestly (`PatramUnavailableError`) and never substitutes another model.
2. **Tender Intelligence Engine (`src/extraction/`)**: Extracts 6 structured categories into strict Pydantic models. Every `EXTRACTED` field requires `source_document`, `page_number`, and `source_text`. Original Indian currency (`INR 2,50,000`, `INR 1.50 Crore`) and date strings are preserved verbatim alongside separate normalized values.
3. **Zero Silent Errors Engine (`src/reliability/`)**: Runs two independent extraction prompts, detects field-level disagreements, triggers targeted page re-reads verified against original quotes, screens for document-embedded prompt injections, and enforces that model agreement alone never produces `ACCEPT`.
4. **ProofGraph (`src/proofgraph/`)**: Maps each requirement to bidder evidence in SQLite while explicitly separating `requirement_exists`, `evidence_found`, `evidence_relevant`, `evidence_sufficient`, and `evidence_verified`.
5. **ClauseDrift (`src/clausedrift/`)**: Compares original clauses against corrigenda, determines precedence strictly from explicit instructions/numbering (routing unclear precedence to `SEND_FOR_REVIEW`), and re-evaluates all dependent decisions so no stale `ACCEPT` survives.
6. **Similar-Work Solver & Risk Intelligence (`src/similar_work/`, `src/risk_intelligence/`)**: Evaluates project certificates without assuming aggregation, detects cross-document contradictions while ignoring harmless formatting variations, checks certificate expiry against tender deadlines, validates EMD exemptions from exact wording, runs OpenCV page-quality checks, and surfaces risks in a Knockout-First screen.

## 3. Evaluation Summary (`eval.py` on 10 Held-Out Synthetic Cases)
- **Patram Alone**: `0.40` decision accuracy, `2` unsupported `ACCEPT` decisions, `0.60` silent error rate, `2` stale `ACCEPT`s after amendments.
- **Patram + Deterministic Rules**: `0.80` decision accuracy, `0` unsupported `ACCEPT`s, `0.20` silent error rate, `2` stale `ACCEPT`s after amendments.
- **Full BidRakshak System**: `1.00` decision accuracy, `0` unsupported `ACCEPT`s, `0.00` silent error rate, `0` stale `ACCEPT`s after amendments, `1.00` contradiction detection, and `1.00` similar-work correctness.
*(Note: Evaluated on explicitly labelled synthetic fixtures `dataset/test_cases.json`; live Patram GPU evaluation requires a >=16 GB VRAM host with `HF_TOKEN`.)*

