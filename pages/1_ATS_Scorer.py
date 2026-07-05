from __future__ import annotations

import streamlit as st

from src.ats_scorer import score_resume_for_role
from src.job_roles import available_roles
from src.logger import get_logger
from src.session_state import init_resume_session_state
from src.ui_shared import render_resume_status_card

logger = get_logger("ats_scorer_page")
logger.info("ATS Scorer page loaded")

init_resume_session_state()

st.title("ATS Scorer")
st.caption("Analyze ATS fit for your target role without crowding the Home page.")
render_resume_status_card()

if not st.session_state.get("resume_text"):
    st.info("Upload your resume on the Home page first, then return here to run ATS scoring.")
    st.stop()

selected_role = st.selectbox("Select target job role", options=available_roles(), index=0)
custom_role = ""
if selected_role == "Other (Custom Role)":
    custom_role = st.text_input("Enter your preferred job role")

if st.button("Run ATS Score", type="primary"):
    if selected_role == "Other (Custom Role)" and not custom_role.strip():
        logger.warning("Rejected ATS score execution: custom role was left blank.")
        st.warning("Please enter your preferred job role.")
    else:
        role_for_scoring = custom_role.strip() if custom_role.strip() else selected_role
        logger.info(f"User triggered ATS score evaluation for role: '{role_for_scoring}'")
        ats = score_resume_for_role(st.session_state["resume_text"], role_for_scoring)
        logger.info(f"ATS evaluation completed. Score: {ats.score}/100")
        st.metric(label=f"ATS Score for {ats.role}", value=f"{ats.score}/100")
        st.progress(ats.score / 100)
        st.caption(ats.estimator_note)
        if ats.llm_enhanced:
            st.caption("Recommendations enhanced with ATS LLM assistant.")
        st.markdown("### ATS Checklist (Mechanical Fit)")
        for rec in ats.recommendations:
            st.write(f"- {rec}")
        st.markdown("### Missing Keywords")
        if ats.missing_keywords:
            st.write(" | ".join(ats.missing_keywords[:20]))
        else:
            st.write("No major keyword gaps found.")

