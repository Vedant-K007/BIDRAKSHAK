"""BidRakshak AI — Enterprise Tender Compliance & Rejection Risk Analyzer (Streamlit App)."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st
from PIL import Image

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from patram.config import load_patram_config
from patram.inference import PatramUnavailableError
from pipeline.orchestrator import (
    AnalysisBundle,
    AnalysisRunStore,
    load_synthetic_demo_bundle,
    run_full_analysis,
    validate_uploaded_pdf,
)
from pipeline.report_generator import generate_json_report, generate_markdown_report
from scripts.check_environment import inspect_environment
from ui.styles import decision_badge_html, inject_enterprise_css

st.set_page_config(
    page_title="BidRakshak AI — Tender Compliance & Rejection Risk Analyzer",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)
inject_enterprise_css()

DATA_DIR = ROOT / "data"
RUN_STORE = AnalysisRunStore(DATA_DIR / "bidrakshak.db")

NAV_ITEMS = [
    "Home / Overview",
    "New Analysis",
    "Analysis Workspace",
    "Knockout-First Screen",
    "Compliance Matrix",
    "ProofGraph",
    "ClauseDrift",
    "Similar-Work Solver",
    "Contradiction Radar",
    "Pre-Bid Query Centre",
    "Reports",
    "Settings",
]

if "nav_page" not in st.session_state:
    st.session_state["nav_page"] = "Home / Overview"
if "active_bundle" not in st.session_state:
    st.session_state["active_bundle"] = None
if "workspace_doc" not in st.session_state:
    st.session_state["workspace_doc"] = None
if "workspace_page" not in st.session_state:
    st.session_state["workspace_page"] = 1


def _jump_to_source(doc_name: str | None, page_num: int | None) -> None:
    if doc_name:
        st.session_state["workspace_doc"] = doc_name
    if page_num and page_num >= 1:
        st.session_state["workspace_page"] = page_num
    st.session_state["nav_page"] = "Analysis Workspace"
    st.rerun()


def _render_top_banner(bundle: AnalysisBundle | None) -> None:
    st.markdown(
        """
        <div class="br-header">
            <h2>BidRakshak AI — Tender Compliance &amp; Rejection Risk Analyzer</h2>
            <p>Track 3: Zero Silent Errors · Tell an Indian MSME what could get its bid rejected, prove it from the page, and say what to do before the deadline.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if bundle is not None and bundle.is_synthetic_fixture:
        st.markdown(
            '<div class="br-demo-banner"><strong>SYNTHETIC DEMO MODE:</strong> '
            "Displaying explicitly labelled synthetic tender &amp; certificate fixtures "
            "(<code>SYNTHETIC_FIXTURE_NOT_PATRAM</code>). Never represented as live Patram 1.5 output.</div>",
            unsafe_allow_html=True,
        )


def _require_bundle() -> AnalysisBundle | None:
    bundle: AnalysisBundle | None = st.session_state.get("active_bundle")
    if bundle is None:
        st.info("No active tender analysis loaded. Start a **New Analysis** or load the **Synthetic Demo Case** from Home / Overview.")
        return None
    return bundle


# Sidebar Navigation
with st.sidebar:
    st.markdown("### BidRakshak AI")
    st.caption("BharatGen Patram 1.5 · v0.1.0")
    selected_nav = st.radio(
        "Navigation",
        NAV_ITEMS,
        index=NAV_ITEMS.index(st.session_state["nav_page"]),
        label_visibility="collapsed",
    )
    if selected_nav != st.session_state["nav_page"]:
        st.session_state["nav_page"] = selected_nav
        st.rerun()

    st.divider()
    active: AnalysisBundle | None = st.session_state.get("active_bundle")
    if active is not None:
        st.caption(f"Active Run: `{active.run_id}`")
        st.caption(f"Backend: `{active.patram_backend_used}`")
    else:
        st.caption("No active run")

page = st.session_state["nav_page"]
bundle: AnalysisBundle | None = st.session_state.get("active_bundle")
_render_top_banner(bundle)


# 1. HOME / OVERVIEW
if page == "Home / Overview":
    col1, col2 = st.columns([2, 1])
    with col1:
        st.subheader("Product Overview")
        st.write(
            "BidRakshak AI helps Indian MSMEs verify tender requirements against supporting documents, "
            "surface potential disqualification risks before submission, and trace every compliance decision "
            "back to exact tender and certificate pages."
        )
        st.caption("Decision-support software only — not a government procurement authority or legal advisor.")
    with col2:
        st.subheader("Quick Actions")
        if st.button("Start New Tender Analysis", type="primary", use_container_width=True):
            st.session_state["nav_page"] = "New Analysis"
            st.rerun()
        if st.button("Load Synthetic Demo Case", use_container_width=True):
            demo = load_synthetic_demo_bundle(DATA_DIR)
            st.session_state["active_bundle"] = demo
            st.session_state["workspace_doc"] = demo.tender_files[0] if demo.tender_files else None
            st.session_state["workspace_page"] = 1
            st.rerun()

    st.divider()
    if bundle is not None:
        counts = bundle.decision_summary.counts()
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("ACCEPT", counts["ACCEPT"])
        c2.metric("SEND FOR REVIEW", counts["SEND_FOR_REVIEW"])
        c3.metric("ABSTAIN", counts["ABSTAIN"])
        c4.metric("Knockout Risks", len(bundle.knockout_screen.findings))
        if st.button("Open Active Analysis Workspace"):
            st.session_state["nav_page"] = "Analysis Workspace"
            st.rerun()

        deadline_val = bundle.extraction.timeline.submission_deadline.value or "Not explicitly stated"
        if bundle.knockout_screen.findings:
            with st.container(border=True):
                st.markdown(f"**What To Do Before Deadline** (`{deadline_val}`)")
                for f in bundle.knockout_screen.findings[:3]:
                    st.write(f"- **{f.title}:** {f.recommended_action}")

    st.subheader("Recent Analyses (SQLite)")
    recent = RUN_STORE.list_recent(limit=10)
    if not recent:
        st.caption("No persisted analyses yet.")
    else:
        for row in recent:
            r1, r2, r3 = st.columns([3, 2, 1])
            label = f"{row['title']} ({'SYNTHETIC DEMO' if row['is_synthetic_fixture'] else 'PATRAM'})"
            r1.write(f"**{label}**")
            r2.caption(f"Run `{row['run_id']}` · {row['created_at_utc'][:19]}Z")
            if r3.button("Load", key=f"load_{row['run_id']}"):
                loaded = RUN_STORE.load(row["run_id"])
                if loaded is not None:
                    st.session_state["active_bundle"] = loaded
                    st.session_state["workspace_doc"] = loaded.tender_files[0] if loaded.tender_files else None
                    st.session_state["workspace_page"] = 1
                    st.session_state["nav_page"] = "Analysis Workspace"
                    st.rerun()


# 2. NEW ANALYSIS
elif page == "New Analysis":
    st.subheader("New Tender Analysis")
    env = inspect_environment()
    cfg = load_patram_config()
    if not env["can_execute_locally"] and cfg.backend == "transformers":
        st.warning(
            "Local Transformers execution of `bharatgenai/Patram1.5-7B` is currently blocked on this machine "
            f"({'; '.join(env['blockers'])}). Configure a hosted vLLM endpoint in `.env` (`PATRAM_BACKEND=vllm`) "
            "or use **Load Synthetic Demo Case** on Home / Overview."
        )

    tender_uploads = st.file_uploader("1. Upload Original Tender PDF(s)", type=["pdf"], accept_multiple_files=True)
    corr_uploads = st.file_uploader("2. Upload Corrigenda / Amendments (Optional)", type=["pdf"], accept_multiple_files=True)
    sup_uploads = st.file_uploader("3. Upload Supporting Bidder Documents (Optional)", type=["pdf"], accept_multiple_files=True)

    all_valid = True
    validated_files: dict[str, list[tuple[str, bytes]]] = {"tender": [], "corr": [], "sup": []}
    for group_key, uploads in (("tender", tender_uploads), ("corr", corr_uploads), ("sup", sup_uploads)):
        for uf in uploads or []:
            raw_bytes = uf.getvalue()
            ok, msg = validate_uploaded_pdf(uf.name, raw_bytes)
            if ok:
                st.success(f"{uf.name}: {msg}")
                validated_files[group_key].append((uf.name, raw_bytes))
            else:
                st.error(msg)
                all_valid = False

    if st.button("Start Patram 1.5 Analysis", type="primary", disabled=not (validated_files["tender"] and all_valid)):
        upload_dir = DATA_DIR / "uploads"
        upload_dir.mkdir(parents=True, exist_ok=True)

        def _save_group(items: list[tuple[str, bytes]]) -> list[Path]:
            paths: list[Path] = []
            for fname, b in items:
                p = upload_dir / fname
                p.write_bytes(b)
                paths.append(p)
            return paths

        t_paths = _save_group(validated_files["tender"])
        c_paths = _save_group(validated_files["corr"])
        s_paths = _save_group(validated_files["sup"])

        prog = st.progress(0.0, text="Starting pipeline...")
        try:
            new_bundle = run_full_analysis(
                tender_pdfs=t_paths,
                corrigendum_pdfs=c_paths,
                supporting_pdfs=s_paths,
                config=cfg,
                data_dir=DATA_DIR,
                progress_cb=lambda m, p: prog.progress(p, text=m),
            )
            st.session_state["active_bundle"] = new_bundle
            st.session_state["workspace_doc"] = new_bundle.tender_files[0] if new_bundle.tender_files else None
            st.session_state["workspace_page"] = 1
            st.success(f"Analysis `{new_bundle.run_id}` complete.")
        except PatramUnavailableError as exc:
            st.error(f"Patram 1.5 execution blocked: {exc}")
        except Exception as exc:
            st.error(f"Analysis failed: {exc}")


# 3. ANALYSIS WORKSPACE
elif page == "Analysis Workspace":
    st.subheader("Analysis Workspace")
    if bundle := _require_bundle():
        left_col, right_col = st.columns([1.15, 1.0])

        with left_col:
            st.markdown("#### Document Page Viewer")
            doc_names = list(bundle.page_images_by_doc.keys())
            if not doc_names:
                st.warning("No rendered page images available.")
            else:
                default_doc = st.session_state.get("workspace_doc")
                idx = doc_names.index(default_doc) if default_doc in doc_names else 0
                selected_doc = st.selectbox("Document", doc_names, index=idx)
                st.session_state["workspace_doc"] = selected_doc

                pages = bundle.page_images_by_doc[selected_doc]
                total_p = len(pages)
                cur_p = min(max(1, int(st.session_state.get("workspace_page", 1))), total_p)

                nav1, nav2, nav3, nav4 = st.columns([1, 1, 1.5, 1.5])
                if nav1.button("Prev") and cur_p > 1:
                    cur_p -= 1
                    st.session_state["workspace_page"] = cur_p
                if nav2.button("Next") and cur_p < total_p:
                    cur_p += 1
                    st.session_state["workspace_page"] = cur_p
                cur_p = nav3.number_input("Page", min_value=1, max_value=total_p, value=cur_p, step=1)
                st.session_state["workspace_page"] = int(cur_p)
                zoom_pct = nav4.slider("Zoom (%)", min_value=50, max_value=150, value=100, step=10)

                img_path = Path(pages[cur_p - 1])
                if img_path.exists():
                    img = Image.open(img_path)
                    display_w = int(680 * (zoom_pct / 100.0))
                    st.image(img, caption=f"{selected_doc} — Page {cur_p} of {total_p}", width=display_w)
                else:
                    st.error(f"Rendered page image missing: {img_path}")

        with right_col:
            st.markdown("#### Requirement Decision & Evidence")
            decs = bundle.decision_summary.decisions
            req_options = [f"{d.requirement_name} [{d.decision}]" for d in decs]
            sel_idx = st.selectbox("Select Requirement", range(len(decs)), format_func=lambda i: req_options[i])
            dec = decs[sel_idx]
            node = bundle.proof_graph.get_node(dec.requirement_id)

            st.markdown(f"**Requirement:** {dec.requirement_name} (`{dec.requirement_id}`)")
            st.markdown(decision_badge_html(dec.decision), unsafe_allow_html=True)
            st.write(f"**Explanation:** {dec.reason}")

            st.markdown("**Tender Source Evidence**")
            if dec.source_document and dec.source_page:
                st.info(f"\"{dec.source_text}\"\n\n— *{dec.source_document}, Page {dec.source_page}*")
                if dec.source_document in bundle.page_images_by_doc:
                    if st.button("View Source Page on Left", key="ws_jump_src"):
                        _jump_to_source(dec.source_document, dec.source_page)
            else:
                st.caption("No source page evidence recorded.")

            st.markdown("**Bidder Supporting Evidence**")
            if dec.supporting_document:
                st.success(f"\"{dec.supporting_text}\"\n\n— *{dec.supporting_document}, Page {dec.supporting_page}*")
            else:
                st.warning("No supporting bidder document linked.")

            if node and node.unresolved_items:
                st.markdown("**Next Action / Unresolved Items**")
                for item in node.unresolved_items:
                    st.write(f"- {item}")

            with st.expander("Patram 1.5 Provenance & Page Processing Status"):
                st.write(f"- **Model ID:** `{bundle.extraction.model_id}`")
                st.write(f"- **Synthetic Fixture Mode:** `{bundle.is_synthetic_fixture}`")
                for ps in bundle.extraction.page_statuses:
                    st.caption(
                        f"{ps.document_name} p.{ps.page_number}: `{ps.status}` "
                        f"({ps.raw_output_artifact_path or ps.error_type or 'no artifact'})"
                    )


# 4. KNOCKOUT-FIRST SCREEN
elif page == "Knockout-First Screen":
    st.subheader("Knockout-First Rejection Risk Screen")
    if bundle := _require_bundle():
        findings = bundle.knockout_screen.findings
        if not findings:
            st.success("No knockout risks or disqualifiers flagged.")
        else:
            for idx, f in enumerate(findings):
                with st.container(border=True):
                    c1, c2 = st.columns([4, 1])
                    c1.markdown(f"**{f.title}**")
                    c2.markdown(decision_badge_html(f.category), unsafe_allow_html=True)
                    st.write(f.explanation)
                    st.caption(f"Recommended action: {f.recommended_action}")
                    if f.source_document and f.source_document in bundle.page_images_by_doc and f.source_page:
                        if st.button(f"Inspect {f.source_document} p.{f.source_page}", key=f"ko_{idx}"):
                            _jump_to_source(f.source_document, f.source_page)


# 5. COMPLIANCE MATRIX
elif page == "Compliance Matrix":
    st.subheader("Compliance Matrix")
    if bundle := _require_bundle():
        f1, f2 = st.columns(2)
        status_filter = f1.multiselect(
            "Filter by Decision",
            ["ACCEPT", "SEND_FOR_REVIEW", "ABSTAIN"],
            default=["ACCEPT", "SEND_FOR_REVIEW", "ABSTAIN"],
        )
        search_q = f2.text_input("Search requirement or evidence")

        rows = []
        for d in bundle.decision_summary.decisions:
            if d.decision not in status_filter:
                continue
            if search_q and search_q.lower() not in f"{d.requirement_name} {d.source_text or ''} {d.reason}".lower():
                continue
            rows.append(
                {
                    "Requirement": d.requirement_name,
                    "ID": d.requirement_id,
                    "Decision": d.decision,
                    "Source": f"{d.source_document} p.{d.source_page}" if d.source_document else "—",
                    "Supporting": f"{d.supporting_document} p.{d.supporting_page}" if d.supporting_document else "Missing",
                    "Reason": d.reason,
                }
            )
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


# 6. PROOFGRAPH
elif page == "ProofGraph":
    st.subheader("ProofGraph — Evidence Traceability")
    if bundle := _require_bundle():
        pg = bundle.proof_graph
        st.caption(f"Graph ID: `{pg.graph_id}` · Missing Evidence: {len(pg.missing_evidence_requirements)} · Unlinked Uploads: {len(pg.unlinked_evidence)}")
        for n in pg.nodes:
            if not n.requirement_exists and not n.evidence_found:
                continue
            with st.expander(f"{n.requirement_name} — {n.final_decision} (Sufficient: {n.is_sufficient})"):
                st.write(f"**Tender Demands:** {n.what_tender_demands}")
                st.write(f"**Satisfying Document:** {n.satisfying_document_type}")
                st.write(f"**Evidence Found:** {n.evidence_found_summary}")
                st.write(
                    f"**5-Stage Checks:** Exists={n.requirement_exists} | Found={n.evidence_found} | "
                    f"Relevant={n.evidence_relevant} | Sufficient={n.evidence_sufficient} | Verified={n.evidence_verified}"
                )
                if n.source_document in bundle.page_images_by_doc and n.source_page:
                    if st.button(f"Open Source Page ({n.source_document} p.{n.source_page})", key=f"pg_{n.requirement_id}"):
                        _jump_to_source(n.source_document, n.source_page)


# 7. CLAUSEDRIFT
elif page == "ClauseDrift":
    st.subheader("ClauseDrift — Original vs Amended Clauses")
    if bundle := _require_bundle():
        if bundle.clause_drift is None:
            st.info("No corrigenda or amendments were included in this analysis.")
        else:
            changed = [i for i in bundle.clause_drift.items if i.change_category != "UNCHANGED"]
            st.caption(f"Changed/Amended Clauses: {len(changed)} · Stale ACCEPTs Prevented: {bundle.clause_drift.stale_accepts_prevented}")
            for item in changed:
                with st.container(border=True):
                    st.markdown(f"**{item.requirement_name}** — `{item.change_category}` · Status: `{item.effective_status}`")
                    if item.highlight_tags:
                        st.caption("Highlights: " + " | ".join(item.highlight_tags))
                    c1, c2 = st.columns(2)
                    c1.text_area("Original Clause", item.original_clause or "Not present", height=90, disabled=True, key=f"cd_old_{item.requirement_id}")
                    c2.text_area("New / Amended Clause", item.new_clause or "Deleted", height=90, disabled=True, key=f"cd_new_{item.requirement_id}")
                    st.write(f"**Re-evaluation Decision:** `{item.re_evaluation_result.decision}` — {item.re_evaluation_result.reason}")


# 8. SIMILAR-WORK SOLVER
elif page == "Similar-Work Solver":
    st.subheader("Similar-Work Experience Solver")
    if bundle := _require_bundle():
        if bundle.similar_work is None:
            st.info("No project completion certificates were evaluated in this run.")
        else:
            sw = bundle.similar_work
            st.markdown(decision_badge_html(sw.overall_status), unsafe_allow_html=True)
            st.write(f"**Assessment:** {sw.reason}")
            rows = [
                {
                    "Project": e.project_name,
                    "Value": e.extracted_value or "Missing",
                    "Completion Date": e.completion_date or "Missing",
                    "Status": e.qualification_status,
                    "Page": f"{e.supporting_document} p.{e.supporting_page}",
                    "Reason": e.reason,
                }
                for e in sw.certificate_evaluations
            ]
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


# 9. CONTRADICTION RADAR
elif page == "Contradiction Radar":
    st.subheader("Contradiction Radar")
    if bundle := _require_bundle():
        if not bundle.contradictions:
            st.success("No cross-document discrepancies detected.")
        else:
            sev_filter = st.multiselect(
                "Filter Severity",
                ["GENUINE_CONTRADICTION", "HARMLESS_VARIATION"],
                default=["GENUINE_CONTRADICTION", "HARMLESS_VARIATION"],
            )
            filtered = [c for c in bundle.contradictions if c.severity in sev_filter]
            st.dataframe(
                pd.DataFrame([c.model_dump() for c in filtered]),
                use_container_width=True,
                hide_index=True,
            )


# 10. PRE-BID QUERY CENTRE
elif page == "Pre-Bid Query Centre":
    st.subheader("Pre-Bid Query Centre")
    if bundle := _require_bundle():
        if not bundle.prebid_queries:
            st.success("No ambiguous tender clauses requiring pre-bid clarification.")
        else:
            for q in bundle.prebid_queries:
                with st.container(border=True):
                    st.markdown(f"**{q.requirement_name}** ({q.source_document} p.{q.source_page})")
                    st.write(f"**Exact Clause:** {q.exact_clause}")
                    st.write(f"**Ambiguity:** {q.ambiguity_summary}")
                    st.write(f"**Why it Matters:** {q.why_it_matters}")
                    st.text_area("Draft Pre-Bid Question", q.draft_question, height=80, key=f"pb_{q.requirement_id}")
                    st.caption(
                        f"Official Query Deadline: {q.official_query_deadline or 'Not stated in tender'} · "
                        f"{q.submission_status_note}"
                    )


# 11. REPORTS
elif page == "Reports":
    st.subheader("Tender Readiness Report")
    if bundle := _require_bundle():
        md_report = generate_markdown_report(bundle)
        json_report = generate_json_report(bundle)

        d1, d2 = st.columns(2)
        d1.download_button(
            "Download Markdown Report (.md)",
            data=md_report,
            file_name=f"bidrakshak_report_{bundle.run_id}.md",
            mime="text/markdown",
            use_container_width=True,
        )
        d2.download_button(
            "Download Full Audit Bundle (.json)",
            data=json_report,
            file_name=f"bidrakshak_bundle_{bundle.run_id}.json",
            mime="application/json",
            use_container_width=True,
        )
        st.divider()
        st.markdown(md_report)


# 12. SETTINGS
elif page == "Settings":
    st.subheader("Settings & System Diagnostics")
    env = inspect_environment()
    cfg = load_patram_config()

    st.markdown("**Patram 1.5 Model Status**")
    st.json(env)

    st.markdown("**Active Processing Configuration (Secrets Redacted)**")
    st.json(cfg.safe_snapshot())

    st.markdown("**Storage & Application Info**")
    db_file = DATA_DIR / "bidrakshak.db"
    db_size_kb = round(db_file.stat().st_size / 1024.0, 2) if db_file.exists() else 0.0
    st.write(f"- **Application Version:** `0.1.0`")
    st.write(f"- **SQLite Database:** `{db_file}` ({db_size_kb} KB)")
    st.write(f"- **Persisted Runs:** {len(RUN_STORE.list_recent(limit=100))}")
    st.info(
        "Privacy & Security: All uploaded documents are treated strictly as untrusted data. "
        "Credentials (`HF_TOKEN`) are read from environment variables and never logged or persisted."
    )

