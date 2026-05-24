from __future__ import annotations

import streamlit as st


_DEFAULTS: dict[str, object] = {
    "index_path": None,
    "resume_text": None,
    "resume_name": None,
    "resume_id": None,
    "resume_structured": None,
    "resume_structured_source": None,
    "resume_style": None,
    "resume_section_order": None,
    "resume_section_visibility": None,
    "studio_pdf_key": None,
    "studio_pdf_bytes": None,
    "studio_pdf_message": None,
}


def init_resume_session_state() -> None:
    for key, value in _DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = value
