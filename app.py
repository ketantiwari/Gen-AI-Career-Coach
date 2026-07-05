from __future__ import annotations

import streamlit as st
from src.logger import get_logger

logger = get_logger("app")
logger.info("Initializing Gen AI Career Coach application navigation")

st.set_page_config(page_title="Gen AI Career Coach", page_icon=":briefcase:", layout="wide")

home_page = st.Page("pages/home_page.py", title="Gen AI Career Coach", icon=":material/home:", default=True)
ats_page = st.Page("pages/1_ATS_Scorer.py", title="ATS Scorer", icon=":material/analytics:")
studio_page = st.Page("pages/2_Resume_Studio.py", title="Resume Studio", icon=":material/description:")

navigation = st.navigation([home_page, ats_page, studio_page])
navigation.run()
