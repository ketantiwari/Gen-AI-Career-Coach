from __future__ import annotations

import streamlit as st

from src.ats_scorer import score_resume_for_role
from src.job_roles import available_roles
from src.rag_pipeline import answer_question
from src.resume_parser import extract_text_from_pdf, get_resume_fingerprint
from src.vector_store import get_or_build_faiss_index


st.set_page_config(page_title="Gen AI Career Coach", page_icon=":briefcase:", layout="centered")
st.title("Gen AI Career Coach")
st.caption("Upload your resume and ask career questions powered by RAG.")

if "index_path" not in st.session_state:
    st.session_state["index_path"] = None
if "resume_text" not in st.session_state:
    st.session_state["resume_text"] = None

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
            if reused_index:
                st.success("Resume index reused from local storage.")
            else:
                st.success("Resume indexed successfully.")

st.markdown("## ATS Scorer")
selected_role = st.selectbox("Select target job role", options=available_roles(), index=0)
custom_role = ""
if selected_role == "Other (Custom Role)":
    custom_role = st.text_input("Enter your preferred job role")
if st.button("Run ATS Score"):
    if not st.session_state["resume_text"]:
        st.warning("Please upload and index a resume first.")
    elif selected_role == "Other (Custom Role)" and not custom_role.strip():
        st.warning("Please enter your preferred job role.")
    else:
        role_for_scoring = custom_role.strip() if custom_role.strip() else selected_role
        ats = score_resume_for_role(st.session_state["resume_text"], role_for_scoring)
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

st.markdown("---")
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
