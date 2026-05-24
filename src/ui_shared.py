from __future__ import annotations

import streamlit as st


def render_resume_status_card() -> None:
    resume_name = st.session_state.get("resume_name")
    if resume_name:
        st.success(f"Resume loaded: {resume_name}")
    else:
        st.warning("No resume loaded. Upload a PDF on the Home page to unlock ATS and Resume Studio.")
