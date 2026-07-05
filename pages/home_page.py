from __future__ import annotations

import streamlit as st

from src.logger import get_logger
from src.rag_pipeline import answer_question
from src.resume_parser import extract_text_from_pdf, get_resume_fingerprint
from src.resume_structurer import structure_resume_text
from src.session_state import init_resume_session_state
from src.ui_shared import render_resume_status_card
from src.vector_store import get_or_build_faiss_index

logger = get_logger("home_page")
logger.info("Home page loaded")



init_resume_session_state()

st.title("Gen AI Career Coach")
st.caption("Home: upload your resume and ask for personalized career advice.")
render_resume_status_card()

uploaded_file = st.file_uploader("Upload resume (PDF)", type=["pdf"])

if uploaded_file is not None:
    # Log only once per upload by checking state
    if st.session_state.get("resume_name") != uploaded_file.name:
        logger.info(f"User uploaded resume file: '{uploaded_file.name}'")
        
    with st.spinner("Reading resume and building index..."):
        pdf_bytes = uploaded_file.getvalue()
        resume_id = get_resume_fingerprint(pdf_bytes)
        resume_text = extract_text_from_pdf(pdf_bytes)
        if not resume_text:
            logger.error(f"Failed to extract text from PDF: '{uploaded_file.name}'")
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
                logger.info(f"Reused index locally for resume: '{uploaded_file.name}' (id: {resume_id})")
                st.success("Resume index reused from local storage.")
            else:
                logger.info(f"Built new FAISS index for resume: '{uploaded_file.name}' (id: {resume_id})")
                st.success("Resume indexed successfully.")

st.markdown("---")
st.subheader("Career Advice")
st.caption("Ask targeted questions and get resume-aware guidance.")

with st.form("qa_form", clear_on_submit=False):
    question = st.text_input("Ask your career question")
    submitted = st.form_submit_button("Get Advice", type="primary")

if submitted:
    logger.info(f"Submitted career advice question: '{question[:80]}'")
    if not st.session_state["index_path"]:
        logger.warning("Rejected question submission: no resume loaded.")
        st.warning("Please upload and index a resume first.")
    elif not question.strip():
        logger.warning("Rejected question submission: empty question field.")
        st.warning("Please enter a question.")
    else:
        try:
            with st.spinner("Thinking..."):
                answer, from_cache = answer_question(st.session_state["index_path"], question)
            logger.info(f"Advice query complete. Cache hit: {from_cache}")
            st.markdown("### Advice")
            st.caption("Cache hit" if from_cache else "Fresh response")
            st.write(answer)
        except Exception as exc:
            logger.error(f"Failed to generate career advice response: {exc}")
            st.error("Could not generate advice. See details below.")
            st.exception(exc)

