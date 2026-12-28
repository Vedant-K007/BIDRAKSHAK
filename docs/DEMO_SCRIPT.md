# BidRakshak AI — Three-Minute Demo Script

**Preparation:** Run `streamlit run app.py` in `D:\BIDRAKSHAK`.

1. **0:00–0:20 | Home / Overview & Honest Mode Disclosure**
   - Show the **Home / Overview** page. Explain the core promise: *"Tell an Indian MSME what could get its bid rejected, prove it from the page, and say what to do before the deadline."*
   - Click **Load Synthetic Demo Case** (or upload PDFs in **New Analysis** when connected to a live Patram `vLLM` GPU server). Point out the explicit `SYNTHETIC DEMO MODE` banner.

2. **0:20–0:50 | Knockout-First Screen & Missing / Disqualifying Risk**
   - Open **Knockout-First Screen**. Show how BidRakshak surfaces the `CONFIRMED_REQUIREMENT_FAILURE` (Similar-Work threshold not met) and `MISSING_EVIDENCE` items at the top.

3. **0:50–1:25 | Two-Panel Analysis Workspace & Original Page Proof**
   - Click **Inspect synthetic_tender_sample.pdf p.1** to jump directly into the **Analysis Workspace**.
   - Show the **LEFT** panel (rendered 150-DPI PNG page image with page navigation and zoom) and the **RIGHT** panel (requirement decision badge, verbatim tender quote, supporting evidence, and next action).

4. **1:25–1:50 | ProofGraph Traceability**
   - Open **ProofGraph**. Expand `Emd Exemption Conditions` (`ACCEPT`, all 5 stages True) vs `Similar Work Definition` (`MISSING_EVIDENCE`, `evidence_found=False`).

5. **1:50–2:15 | ClauseDrift (Corrigendum Intelligence)**
   - Open **ClauseDrift**. Show `Submission Deadline` side-by-side (`15-01-2027` -> `22-01-2027` from `demo_corrigendum_1.pdf`), `stale_accepts_prevented=1`, and the automatic re-evaluation to `SEND_FOR_REVIEW`.

6. **2:15–2:35 | Similar-Work Solver & Contradiction Radar**
   - Open **Similar-Work Solver** to show certificate-by-certificate evaluation (`CERT-01` `INR 48,00,000` `QUALIFIED`, `CERT-02` `INR 32,00,000` `NOT_QUALIFIED` with aggregation not assumed).
   - Briefly show **Contradiction Radar** distinguishing harmless `Pvt. Ltd.` vs `Private Limited` formatting variations.

7. **2:35–3:00 | Abstention / Pre-Bid Queries & Downloadable Report**
   - Open **Pre-Bid Query Centre** to show drafted clarification questions with explicit deadline (`05-01-2027 at 17:00 HRS IST`).
   - Open **Reports** and click **Download Markdown Report (.md)** to export the complete Tender Readiness Report.

