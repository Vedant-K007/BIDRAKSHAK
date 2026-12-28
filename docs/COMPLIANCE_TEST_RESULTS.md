# Compliance Test Results (`docs/COMPLIANCE_TEST_RESULTS.md`)

- **Backend (`backend/tests/test_milestone6_compliance.py`):** Verified synthetic bidder evidence extraction, turnover threshold pass (`ACCEPT`), Udyam MSE EMD exemption (`ACCEPT`), low project value (`SEND_FOR_REVIEW` / `PROJECT_VALUE_BELOW_THRESHOLD`), missing net worth (`ABSTAIN`), manual review preserving historical decision, and cross-user `403` isolation.
- **Frontend (`frontend/src/test/ComplianceMatrix.test.tsx`):** Verified summary cards, matrix row rendering, bidder document page reference, and non-guarantee disclaimer.
- **Limitation:** Executed with synthetic fixture mode due to local GPU/token absence for live `bharatgenai/Patram1.5-7B`.

