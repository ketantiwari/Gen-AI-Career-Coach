from __future__ import annotations

import hashlib

import streamlit as st

from src.logger import get_logger
from src.resume_studio import (
    SECTION_KEYS,
    SECTION_LABELS,
    TEMPLATE_META,
    TEMPLATE_STYLE_PRESETS,
    build_docx,
    compile_pdf_from_latex,
    default_resume_structure,
    default_style_for_template,
    render_latex,
    render_preview_html,
)

logger = get_logger("resume_studio_page")
logger.info("Resume Studio page loaded")

from src.resume_structurer import structure_resume_text
from src.session_state import init_resume_session_state
from src.ui_shared import render_resume_status_card


def _to_multiline(items: object) -> str:
    if not isinstance(items, list):
        return ""
    return "\n".join(str(item).strip() for item in items if str(item).strip())


def _from_multiline(text: str) -> list[str]:
    lines = [line.strip(" -\t") for line in text.splitlines()]
    return [line for line in lines if line]


def _seed_editor_state(structured: dict[str, object], force: bool = False) -> None:
    defaults = {
        "studio_name": str(structured.get("name", "Your Name")),
        "studio_contact": str(structured.get("contact", "")),
        "studio_summary": str(structured.get("summary", "")),
        "studio_skills": _to_multiline(structured.get("skills")),
        "studio_experience": _to_multiline(structured.get("experience")),
        "studio_projects": _to_multiline(structured.get("projects")),
        "studio_education": _to_multiline(structured.get("education")),
        "studio_certifications": _to_multiline(structured.get("certifications")),
    }
    for key, value in defaults.items():
        if force or key not in st.session_state:
            st.session_state[key] = value


def _ensure_studio_state(template_id: str) -> None:
    if not isinstance(st.session_state.get("resume_section_order"), list):
        st.session_state["resume_section_order"] = SECTION_KEYS.copy()
    if not isinstance(st.session_state.get("resume_section_visibility"), dict):
        st.session_state["resume_section_visibility"] = {key: True for key in SECTION_KEYS}

    current_style = st.session_state.get("resume_style")
    if not isinstance(current_style, dict) or current_style.get("template_id") != template_id:
        base = default_style_for_template(template_id)
        existing = current_style if isinstance(current_style, dict) else {}
        st.session_state["resume_style"] = {
            **base,
            "template_id": template_id,
            "accent_color": existing.get("accent_color", base["accent_color"]),
            "spacing": existing.get("spacing", base["spacing"]),
            "layout": existing.get("layout", base["layout"]),
        }

    if st.session_state.get("studio_last_template") != template_id:
        defaults = default_style_for_template(template_id)
        st.session_state["studio_accent_color"] = defaults["accent_color"]
        st.session_state["studio_spacing"] = defaults["spacing"]
        st.session_state["studio_layout"] = defaults["layout"]
        st.session_state["studio_last_template"] = template_id


def _render_section_reorder_controls() -> None:
    order = st.session_state["resume_section_order"]
    st.markdown("#### Section Order")
    selected = st.selectbox(
        "Choose section to move",
        options=order,
        format_func=lambda key: SECTION_LABELS[key],
        key="section_move_target",
    )
    idx = order.index(selected)
    col_up, col_down = st.columns(2)
    with col_up:
        if st.button("Move Up", use_container_width=True, disabled=idx == 0):
            order[idx - 1], order[idx] = order[idx], order[idx - 1]
            st.session_state["resume_section_order"] = order
            st.rerun()
    with col_down:
        if st.button("Move Down", use_container_width=True, disabled=idx == len(order) - 1):
            order[idx + 1], order[idx] = order[idx], order[idx + 1]
            st.session_state["resume_section_order"] = order
            st.rerun()


def _render_item_reorder_controls(section_key: str, textarea_key: str) -> None:
    values = _from_multiline(st.session_state.get(textarea_key, ""))
    if len(values) < 2:
        return
    option_keys = [str(i) for i in range(len(values))]
    selected_idx_token = st.selectbox(
        f"Reorder item in {SECTION_LABELS[section_key]}",
        options=option_keys,
        format_func=lambda i: f"{int(i) + 1}. {values[int(i)][:64]}",
        key=f"{section_key}_item_pick",
    )
    idx = int(selected_idx_token)
    col_up, col_down = st.columns(2)
    with col_up:
        if st.button("Item Up", key=f"{section_key}_item_up", disabled=idx == 0, use_container_width=True):
            values[idx - 1], values[idx] = values[idx], values[idx - 1]
            st.session_state[textarea_key] = "\n".join(values)
            st.rerun()
    with col_down:
        if st.button(
            "Item Down",
            key=f"{section_key}_item_down",
            disabled=idx == len(values) - 1,
            use_container_width=True,
        ):
            values[idx + 1], values[idx] = values[idx], values[idx + 1]
            st.session_state[textarea_key] = "\n".join(values)
            st.rerun()


def _collect_structured() -> dict[str, object]:
    structured = {
        "name": st.session_state.get("studio_name", "Your Name").strip() or "Your Name",
        "contact": st.session_state.get("studio_contact", "").strip(),
        "summary": st.session_state.get("studio_summary", "").strip(),
        "skills": _from_multiline(st.session_state.get("studio_skills", "")),
        "experience": _from_multiline(st.session_state.get("studio_experience", "")),
        "projects": _from_multiline(st.session_state.get("studio_projects", "")),
        "education": _from_multiline(st.session_state.get("studio_education", "")),
        "certifications": _from_multiline(st.session_state.get("studio_certifications", "")),
    }
    st.session_state["resume_structured"] = structured
    return structured


st.title("Resume Studio")
st.caption("Template-driven resume editor with live styled preview and exports.")

init_resume_session_state()
render_resume_status_card()

if not st.session_state.get("resume_text"):
    st.info("Upload your resume on the Gen AI Career Coach page first, then return here.")
    st.stop()

resume_id = st.session_state.get("resume_id")
source = st.session_state.get("resume_structured_source")
if (not st.session_state.get("resume_structured")) or (source != resume_id):
    st.session_state["resume_structured"] = structure_resume_text(st.session_state["resume_text"])
    st.session_state["resume_structured_source"] = resume_id
    _seed_editor_state(st.session_state["resume_structured"], force=True)
    st.session_state["resume_section_order"] = SECTION_KEYS.copy()
    st.session_state["resume_section_visibility"] = {key: True for key in SECTION_KEYS}
    for key in SECTION_KEYS:
        st.session_state[f"section_visible_{key}"] = True

structured_state = st.session_state["resume_structured"] or default_resume_structure()
_seed_editor_state(structured_state)

template_ids = list(TEMPLATE_META.keys())
selected_template = st.selectbox(
    "Choose Resume Template",
    options=template_ids,
    format_func=lambda key: f"{TEMPLATE_META[key]['label']} - {TEMPLATE_META[key]['description']}",
    key="studio_template",
)
_ensure_studio_state(selected_template)

style_state = st.session_state["resume_style"]
preset = TEMPLATE_STYLE_PRESETS[selected_template]

with st.expander("Template Style Controls", expanded=True):
    col_a, col_b, col_c = st.columns(3)
    with col_a:
        st.color_picker("Accent Color", key="studio_accent_color", value=str(style_state.get("accent_color", "#222222")))
    with col_b:
        spacing = st.selectbox(
            "Density",
            options=["comfortable", "compact"],
            index=0 if style_state.get("spacing") == "comfortable" else 1,
            key="studio_spacing",
        )
    with col_c:
        layout_options = ["single"]
        if preset.get("supports_split_layout"):
            layout_options.append("split")
        layout_default = style_state.get("layout", layout_options[0])
        if layout_default not in layout_options:
            layout_default = layout_options[0]
        layout = st.selectbox("Layout", options=layout_options, index=layout_options.index(layout_default), key="studio_layout")

st.session_state["resume_style"] = {
    "template_id": selected_template,
    "accent_color": st.session_state["studio_accent_color"],
    "spacing": spacing,
    "layout": layout,
}

left_col, right_col = st.columns([1.2, 1], gap="large")

with left_col:
    st.markdown("### Content Model")
    st.text_input("Full Name", key="studio_name")
    st.text_input("Contact Line (email | phone | LinkedIn)", key="studio_contact")

    _render_section_reorder_controls()

    order = st.session_state["resume_section_order"]
    visibility = st.session_state["resume_section_visibility"]
    for section_key in order:
        label = SECTION_LABELS[section_key]
        with st.container(border=True):
            vis_key = f"section_visible_{section_key}"
            default_vis = visibility.get(section_key, True)
            if vis_key not in st.session_state:
                st.session_state[vis_key] = default_vis
            st.checkbox(f"Show {label}", key=vis_key)
            visibility[section_key] = bool(st.session_state[vis_key])

            if section_key == "summary":
                st.text_area("Summary", key="studio_summary", height=110)
            else:
                area_key = f"studio_{section_key}"
                st.text_area(f"{label} (one bullet per line)", key=area_key, height=140)
                _render_item_reorder_controls(section_key, area_key)

    st.session_state["resume_section_visibility"] = visibility

with right_col:
    st.markdown("### Live Styled Preview")
    live_structured = _collect_structured()
    style_model = {
        **st.session_state["resume_style"],
        "section_order": st.session_state["resume_section_order"],
        "section_visibility": st.session_state["resume_section_visibility"],
    }
    preview_html = render_preview_html(selected_template, live_structured, style_model)
    st.markdown(preview_html, unsafe_allow_html=True)

    st.markdown("### Export")
    latex_output = render_latex(selected_template, live_structured, style_model)
    docx_bytes, docx_message = build_docx(selected_template, live_structured, style_model)
    resume_slug = st.session_state.get("resume_name", "resume").replace(".pdf", "").replace(" ", "_")

    st.download_button(
        "Download .tex",
        data=latex_output.encode("utf-8"),
        file_name=f"{resume_slug}_{selected_template}.tex",
        mime="application/x-tex",
        use_container_width=True,
    )
    if docx_bytes:
        st.download_button(
            "Download .docx",
            data=docx_bytes,
            file_name=f"{resume_slug}_{selected_template}.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            use_container_width=True,
        )
    else:
        st.info(docx_message)

    pdf_hash_payload = f"{selected_template}|{style_model}|{latex_output}"
    pdf_key = hashlib.sha256(pdf_hash_payload.encode("utf-8")).hexdigest()
    if st.button("Prepare PDF", use_container_width=True):
        logger.info(f"User requested PDF compilation for template: '{selected_template}'")
        pdf_bytes, pdf_message = compile_pdf_from_latex(latex_output)
        st.session_state["studio_pdf_key"] = pdf_key
        st.session_state["studio_pdf_bytes"] = pdf_bytes
        st.session_state["studio_pdf_message"] = pdf_message
        if pdf_bytes:
            logger.info("PDF compiled and cached successfully for download.")
        else:
            logger.error(f"PDF compilation failed: {pdf_message}")

    stored_pdf_key = st.session_state.get("studio_pdf_key")
    stored_pdf_bytes = st.session_state.get("studio_pdf_bytes")
    stored_pdf_message = st.session_state.get("studio_pdf_message")
    if stored_pdf_key == pdf_key and stored_pdf_bytes:
        st.download_button(
            "Download .pdf",
            data=stored_pdf_bytes,
            file_name=f"{resume_slug}_{selected_template}.pdf",
            mime="application/pdf",
            use_container_width=True,
        )
        st.success(stored_pdf_message or "PDF generated successfully.")
    else:
        st.info(stored_pdf_message or "Click 'Prepare PDF' to regenerate PDF from the edited resume.")

