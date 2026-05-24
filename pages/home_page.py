from __future__ import annotations

import streamlit as st

from src.rag_pipeline import answer_question
from src.resume_parser import extract_text_from_pdf, get_resume_fingerprint
from src.resume_structurer import structure_resume_text
from src.session_state import init_resume_session_state
from src.ui_shared import render_resume_status_card
from src.vector_store import get_or_build_faiss_index


init_resume_session_state()

st.title("Gen AI Career Coach")
st.caption("Home: upload your resume and ask for personalized career advice.")
render_resume_status_card()

uploaded_file = st.file_uploader("Upload resume (PDF)", type=["pdf"])

if uploaded_file is not None:
    with st.spinner("Reading resume and building index..."):
        pdf_bytes = uploaded_file.getvalue()
        resume_id = get_resume_fingerprint(pdf_bytes)
        resume_text = extract_text_from_pdf(pdf_bytes)
        if not resume_text:
            st.error("Could not extract text from the PDF. Try another resume file.")
        else:
            index_path, reused_index = get_or_build_faiss_index(resume_text, resume_id=resume_id)
            st.session_state["index_path"] = index_path
            st.session_state["resume_text"] = resume_text
            st.session_state["resume_name"] = uploaded_file.name
            st.session_state["resume_id"] = resume_id
            st.session_state["resume_structured"] = structure_resume_text(resume_text)
            st.session_state["resume_structured_source"] = resume_id
            if reused_index:
                st.success("Resume index reused from local storage.")
            else:
                st.success("Resume indexed successfully.")

st.markdown("---")
st.subheader("Career Advice")
st.caption("Ask targeted questions and get resume-aware guidance.")

with st.form("qa_form", clear_on_submit=False):
    question = st.text_input("Ask your career question")
    submitted = st.form_submit_button("Get Advice", type="primary")

if submitted:
    if not st.session_state["index_path"]:
        st.warning("Please upload and index a resume first.")
    elif not question.strip():
        st.warning("Please enter a question.")
    else:
        try:
            with st.spinner("Thinking..."):
                answer, from_cache = answer_question(st.session_state["index_path"], question)
            st.markdown("### Advice")
            st.caption("Cache hit" if from_cache else "Fresh response")
            st.write(answer)
        except Exception as exc:
            st.error("Could not generate advice. See details below.")
            st.exception(exc)
