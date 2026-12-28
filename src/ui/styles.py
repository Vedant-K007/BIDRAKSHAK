"""Enterprise procurement intelligence theme for BidRakshak AI."""

from __future__ import annotations

import streamlit as st


def inject_enterprise_css() -> None:
    """Apply clean navy/blue/cyan enterprise styling without generic AI clutter."""
    st.markdown(
        """
        <style>
        .stApp {
            background-color: #F8FAFC;
            color: #0F172A;
        }
        section[data-testid="stSidebar"] {
            background-color: #0F2744;
            color: #F8FAFC;
        }
        section[data-testid="stSidebar"] * {
            color: #E2E8F0;
        }
        .br-header {
            background: #0F2744;
            color: #FFFFFF;
            padding: 1rem 1.25rem;
            border-radius: 8px;
            border-left: 5px solid #0891B2;
            margin-bottom: 1rem;
        }
        .br-header h2 {
            margin: 0;
            font-size: 1.35rem;
            font-weight: 600;
            color: #FFFFFF;
        }
        .br-header p {
            margin: 0.25rem 0 0 0;
            font-size: 0.88rem;
            color: #CBD5E1;
        }
        .br-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 6px;
            padding: 0.9rem 1rem;
            margin-bottom: 0.75rem;
        }
        .br-badge {
            display: inline-block;
            padding: 0.18rem 0.55rem;
            border-radius: 4px;
            font-size: 0.75rem;
            font-weight: 600;
            letter-spacing: 0.02em;
        }
        .br-accept { background: #DCFCE7; color: #166534; border: 1px solid #86EFAC; }
        .br-review { background: #FEF3C7; color: #92400E; border: 1px solid #FDE68A; }
        .br-abstain { background: #E2E8F0; color: #334155; border: 1px solid #CBD5E1; }
        .br-fail { background: #FEE2E2; color: #991B1B; border: 1px solid #FCA5A5; }
        .br-demo-banner {
            background: #ECFEFF;
            border: 1px solid #0891B2;
            color: #164E63;
            padding: 0.6rem 0.9rem;
            border-radius: 6px;
            font-size: 0.86rem;
            margin-bottom: 0.85rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def decision_badge_html(decision: str) -> str:
    """Return a semantic HTML status badge."""
    cls = {
        "ACCEPT": "br-accept",
        "QUALIFIED": "br-accept",
        "VALID": "br-accept",
        "SEND_FOR_REVIEW": "br-review",
        "NEEDS_REVIEW": "br-review",
        "POTENTIAL_DISQUALIFICATION": "br-review",
        "AMENDMENT_ISSUE": "br-review",
        "CONTRADICTION": "br-fail",
        "CONFIRMED_REQUIREMENT_FAILURE": "br-fail",
        "NOT_QUALIFIED": "br-fail",
        "EXPIRED": "br-fail",
        "ABSTAIN": "br-abstain",
        "MISSING_EVIDENCE": "br-abstain",
        "HUMAN_REVIEW_REQUIRED": "br-review",
    }.get(decision, "br-abstain")
    return f'<span class="br-badge {cls}">{decision}</span>'

