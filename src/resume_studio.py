from __future__ import annotations

import html
import os
import re
import shutil
import subprocess
import tempfile
from io import BytesIO

from src.logger import get_logger

logger = get_logger("resume_studio")

try:
    from docx import Document
    from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
    from docx.shared import Pt, RGBColor
except ImportError:
    Document = None
    WD_PARAGRAPH_ALIGNMENT = None
    Pt = None
    RGBColor = None


SECTION_KEYS = ["summary", "skills", "experience", "projects", "education", "certifications"]
SECTION_LABELS = {
    "summary": "Summary",
    "skills": "Skills",
    "experience": "Experience",
    "projects": "Projects",
    "education": "Education",
    "certifications": "Certifications",
}

TEMPLATE_META: dict[str, dict[str, str]] = {
    "classic_ats": {
        "label": "Classic ATS",
        "description": "Conservative ATS-first structure with serif typography.",
    },
    "modern_clean": {
        "label": "Modern Clean",
        "description": "Modern hierarchy with clear dividers and optional split layout.",
    },
    "minimal_onepage": {
        "label": "Minimal One-Page",
        "description": "Dense single-page structure with compact spacing.",
    },
}

TEMPLATE_STYLE_PRESETS: dict[str, dict[str, object]] = {
    "classic_ats": {
        "font_family": "Georgia, 'Times New Roman', serif",
        "accent_color": "#222222",
        "heading_case": "uppercase",
        "header_align": "center",
        "default_spacing": "comfortable",
        "supports_split_layout": False,
        "divider": "1px solid #d4d4d4",
    },
    "modern_clean": {
        "font_family": "'Trebuchet MS', 'Segoe UI', sans-serif",
        "accent_color": "#0b7285",
        "heading_case": "normal",
        "header_align": "left",
        "default_spacing": "comfortable",
        "supports_split_layout": True,
        "divider": "2px solid #0b7285",
    },
    "minimal_onepage": {
        "font_family": "Arial, Helvetica, sans-serif",
        "accent_color": "#111111",
        "heading_case": "uppercase",
        "header_align": "left",
        "default_spacing": "compact",
        "supports_split_layout": False,
        "divider": "1px dotted #bbbbbb",
    },
}

LATEX_TEMPLATES: dict[str, str] = {
    "classic_ats": r"""
\documentclass[11pt]{article}
\usepackage[margin=0.8in]{geometry}
\usepackage[hidelinks]{hyperref}
\usepackage{enumitem}
\setlist[itemize]{leftmargin=*,itemsep=2pt,topsep=2pt}
\begin{document}
\begin{center}
{\LARGE \textbf{<<NAME>>}}\\
<<CONTACT>>
\end{center}
<<SECTIONS>>
\end{document}
""",
    "modern_clean": r"""
\documentclass[11pt]{article}
\usepackage[margin=0.72in]{geometry}
\usepackage[hidelinks]{hyperref}
\usepackage{titlesec}
\usepackage{enumitem}
\titleformat{\section}{\large\bfseries\color{teal}}{}{0em}{}[\titlerule]
\usepackage{xcolor}
\setlist[itemize]{leftmargin=*,itemsep=2pt,topsep=2pt}
\begin{document}
{\Huge\textbf{<<NAME>>}}\\
<<CONTACT>>
\vspace{0.08in}
<<SECTIONS>>
\end{document}
""",
    "minimal_onepage": r"""
\documentclass[10pt]{article}
\usepackage[margin=0.62in]{geometry}
\usepackage[hidelinks]{hyperref}
\usepackage{enumitem}
\pagenumbering{gobble}
\setlist[itemize]{leftmargin=*,itemsep=1pt,topsep=1pt}
\begin{document}
\textbf{\Large <<NAME>>}\\
<<CONTACT>>
\vspace{0.05in}
<<SECTIONS>>
\end{document}
""",
}


def default_resume_structure() -> dict[str, object]:
    return {
        "name": "Your Name",
        "contact": "",
        "summary": "",
        "skills": [],
        "experience": [],
        "projects": [],
        "education": [],
        "certifications": [],
    }


def default_style_for_template(template_id: str) -> dict[str, object]:
    preset = TEMPLATE_STYLE_PRESETS.get(template_id, TEMPLATE_STYLE_PRESETS["classic_ats"])
    default_layout = "split" if preset.get("supports_split_layout") else "single"
    return {
        "template_id": template_id,
        "accent_color": str(preset.get("accent_color", "#222222")),
        "spacing": str(preset.get("default_spacing", "comfortable")),
        "layout": default_layout,
    }


def merge_style(template_id: str, style: dict[str, object] | None) -> dict[str, object]:
    merged = default_style_for_template(template_id)
    if style:
        merged.update({k: v for k, v in style.items() if v is not None})
    preset = TEMPLATE_STYLE_PRESETS.get(template_id, TEMPLATE_STYLE_PRESETS["classic_ats"])
    merged["font_family"] = str(preset.get("font_family"))
    merged["heading_case"] = str(preset.get("heading_case"))
    merged["header_align"] = str(preset.get("header_align"))
    merged["divider"] = str(preset.get("divider"))
    if not preset.get("supports_split_layout", False):
        merged["layout"] = "single"
    if str(merged.get("spacing")) not in {"compact", "comfortable"}:
        merged["spacing"] = str(preset.get("default_spacing", "comfortable"))
    color = str(merged.get("accent_color", preset.get("accent_color", "#222222"))).strip()
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
        color = str(preset.get("accent_color", "#222222"))
    merged["accent_color"] = color
    return merged


def _as_items(values: object) -> list[str]:
    if not isinstance(values, list):
        return []
    return [str(item).strip() for item in values if str(item).strip()]


def _ordered_sections(
    structured: dict[str, object],
    style: dict[str, object],
) -> list[tuple[str, str, str | list[str]]]:
    order = style.get("section_order")
    visibility = style.get("section_visibility")
    if not isinstance(order, list):
        order = SECTION_KEYS.copy()
    if not isinstance(visibility, dict):
        visibility = {key: True for key in SECTION_KEYS}
    sections = []
    for key in order:
        if key not in SECTION_KEYS or not visibility.get(key, True):
            continue
        label = SECTION_LABELS[key]
        if key == "summary":
            content = str(structured.get("summary", "")).strip()
        else:
            content = _as_items(structured.get(key))
        sections.append((key, label, content))
    return sections


def _heading_html(label: str, style: dict[str, object]) -> str:
    if style.get("heading_case") == "uppercase":
        label = label.upper()
    return html.escape(label)


def _section_to_html(key: str, label: str, content: str | list[str], style: dict[str, object]) -> str:
    heading = _heading_html(label, style)
    if key == "summary":
        body = html.escape(str(content)) if str(content).strip() else "N/A"
        return f'<section class="section"><h3>{heading}</h3><p>{body}</p></section>'
    items = content if isinstance(content, list) else []
    if not items:
        return f'<section class="section"><h3>{heading}</h3><ul><li>N/A</li></ul></section>'
    li = "".join(f"<li>{html.escape(item)}</li>" for item in items)
    return f'<section class="section"><h3>{heading}</h3><ul>{li}</ul></section>'


def render_preview_html(template_id: str, structured: dict[str, object], style: dict[str, object]) -> str:
    merged = merge_style(template_id, style)
    sections = _ordered_sections(structured, merged)
    name = html.escape(str(structured.get("name", "Your Name")).strip() or "Your Name")
    contact = html.escape(str(structured.get("contact", "")).strip())
    pad = "12px" if merged["spacing"] == "compact" else "18px"
    gap = "10px" if merged["spacing"] == "compact" else "18px"

    split_layout = merged.get("layout") == "split" and template_id == "modern_clean"
    if split_layout:
        right_keys = {"skills", "education", "certifications"}
        left_html = "".join(_section_to_html(k, l, c, merged) for k, l, c in sections if k not in right_keys)
        right_html = "".join(_section_to_html(k, l, c, merged) for k, l, c in sections if k in right_keys)
        body_html = (
            '<div class="grid">'
            f'<div class="left-column">{left_html or "<p>N/A</p>"}</div>'
            f'<div class="right-column">{right_html or "<p>N/A</p>"}</div>'
            "</div>"
        )
    else:
        body_html = "".join(_section_to_html(k, l, c, merged) for k, l, c in sections)

    return f"""
<div class="resume-preview">
  <style>
    .resume-preview {{
      font-family: {merged['font_family']};
      border: 1px solid #d0d7de;
      border-radius: 10px;
      background: #ffffff;
      padding: {pad};
      color: #202124;
    }}
    .resume-preview .header {{
      text-align: {merged['header_align']};
      border-bottom: {merged['divider']};
      padding-bottom: 10px;
      margin-bottom: {gap};
    }}
    .resume-preview .name {{
      margin: 0;
      color: {merged['accent_color']};
      letter-spacing: 0.2px;
      font-size: 1.7rem;
      font-weight: 700;
    }}
    .resume-preview .contact {{
      margin-top: 4px;
      color: #4f5b66;
      font-size: 0.92rem;
      word-break: break-word;
    }}
    .resume-preview .section {{
      margin-bottom: {gap};
    }}
    .resume-preview .section h3 {{
      margin-bottom: 6px;
      color: {merged['accent_color']};
      font-size: 1.02rem;
      letter-spacing: 0.15px;
    }}
    .resume-preview p {{
      margin: 0;
      line-height: 1.45;
    }}
    .resume-preview ul {{
      margin: 0;
      padding-left: 20px;
      line-height: 1.4;
    }}
    .resume-preview .grid {{
      display: grid;
      grid-template-columns: 2fr 1fr;
      gap: 16px;
    }}
    @media (max-width: 900px) {{
      .resume-preview .grid {{
        grid-template-columns: 1fr;
      }}
    }}
  </style>
  <div class="header">
    <h2 class="name">{name}</h2>
    <div class="contact">{contact or "Contact information"}</div>
  </div>
  {body_html}
</div>
""".strip()


def _latex_escape(text: str) -> str:
    return (
        text.replace("\\", r"\textbackslash{}")
        .replace("&", r"\&")
        .replace("%", r"\%")
        .replace("$", r"\$")
        .replace("#", r"\#")
        .replace("_", r"\_")
        .replace("{", r"\{")
        .replace("}", r"\}")
        .replace("~", r"\textasciitilde{}")
        .replace("^", r"\textasciicircum{}")
    )


def _latex_section_block(key: str, label: str, content: str | list[str], template_id: str, style: dict[str, object]) -> str:
    heading = label.upper() if style.get("heading_case") == "uppercase" else label
    if template_id == "modern_clean":
        heading_line = rf"\section*{{{_latex_escape(heading)}}}"
    elif template_id == "minimal_onepage":
        heading_line = rf"\vspace{{0.03in}}\textbf{{{_latex_escape(heading)}:}}"
    else:
        heading_line = rf"\vspace{{0.07in}}\textbf{{\large {_latex_escape(heading)}}}"

    if key == "summary":
        body = _latex_escape(str(content)) if str(content).strip() else "N/A"
        if template_id == "minimal_onepage":
            return f"{heading_line} {body}\n"
        return f"{heading_line}\n{body}\n"

    items = content if isinstance(content, list) else []
    if not items:
        items = ["N/A"]
    bullets = "\n".join(rf"\item {_latex_escape(item)}" for item in items)
    return f"{heading_line}\n\\begin{{itemize}}\n{bullets}\n\\end{{itemize}}\n"


def render_latex(template_id: str, structured: dict[str, object], style: dict[str, object]) -> str:
    merged = merge_style(template_id, style)
    template = LATEX_TEMPLATES.get(template_id, LATEX_TEMPLATES["classic_ats"])
    sections = _ordered_sections(structured, merged)
    section_blocks = "".join(_latex_section_block(k, l, c, template_id, merged) for k, l, c in sections)
    output = template.replace("<<NAME>>", _latex_escape(str(structured.get("name", "Your Name"))))
    output = output.replace("<<CONTACT>>", _latex_escape(str(structured.get("contact", ""))))
    output = output.replace("<<SECTIONS>>", section_blocks.strip())
    return output.strip() + "\n"


def build_docx(template_id: str, structured: dict[str, object], style: dict[str, object]) -> tuple[bytes | None, str]:
    logger.info(f"Building Word DOCX for template: '{template_id}'")
    if Document is None:
        logger.error("python-docx is not installed. Word DOCX generation aborted.")
        return (None, "DOCX export requires python-docx. Install dependencies from requirements.txt.")

    try:
        merged = merge_style(template_id, style)
        document = Document()
        title = document.add_heading(str(structured.get("name", "Your Name")), 0)
        if WD_PARAGRAPH_ALIGNMENT is not None:
            if merged["header_align"] == "center":
                title.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
            else:
                title.alignment = WD_PARAGRAPH_ALIGNMENT.LEFT
        if Pt is not None and title.runs:
            title.runs[0].font.size = Pt(21 if template_id != "minimal_onepage" else 18)

        contact = str(structured.get("contact", "")).strip()
        if contact:
            para = document.add_paragraph(contact)
            if WD_PARAGRAPH_ALIGNMENT is not None:
                para.alignment = title.alignment

        sections = _ordered_sections(structured, merged)
        compact = merged.get("spacing") == "compact"
        heading_color = merged.get("accent_color", "#222222").lstrip("#")

        for key, label, content in sections:
            if key == "summary":
                heading = document.add_heading(label, level=1)
                if heading.runs and RGBColor is not None and len(heading_color) == 6:
                    heading.runs[0].font.color.rgb = RGBColor.from_string(heading_color.upper())
                text = str(content).strip() if isinstance(content, str) else ""
                document.add_paragraph(text or "N/A")
                continue

            items = content if isinstance(content, list) else []
            if not items:
                items = ["N/A"]
            heading = document.add_heading(label, level=1 if template_id != "minimal_onepage" else 2)
            if heading.runs and RGBColor is not None and len(heading_color) == 6:
                heading.runs[0].font.color.rgb = RGBColor.from_string(heading_color.upper())
            for item in items:
                para = document.add_paragraph(item, style="List Bullet")
                if compact and Pt is not None:
                    para.paragraph_format.space_after = Pt(2)

        buffer = BytesIO()
        document.save(buffer)
        logger.info("Successfully generated Word DOCX.")
        return (buffer.getvalue(), "DOCX generated successfully.")
    except Exception as exc:
        logger.error(f"Failed to generate Word DOCX: {exc}")
        return (None, f"DOCX generation failed: {exc}")


def detect_latex_compiler() -> tuple[str | None, str]:
    tectonic = shutil.which("tectonic")
    if tectonic:
        logger.info(f"Detected LaTeX compiler: tectonic at {tectonic}")
        return (tectonic, "tectonic")
    pdflatex = shutil.which("pdflatex")
    if pdflatex:
        logger.info(f"Detected LaTeX compiler: pdflatex at {pdflatex}")
        return (pdflatex, "pdflatex")
    logger.warning("No local LaTeX compiler detected (neither tectonic nor pdflatex).")
    return (None, "")


def compile_pdf_from_latex(latex_content: str) -> tuple[bytes | None, str]:
    compiler_path, compiler_kind = detect_latex_compiler()
    if not compiler_path:
        logger.error("No LaTeX compiler available. PDF generation cancelled.")
        return (None, "No LaTeX compiler detected. Install `tectonic` or `pdflatex` for PDF export.")

    logger.info(f"Starting PDF compilation using {compiler_kind}...")
    with tempfile.TemporaryDirectory(prefix="resume_studio_") as temp_dir:
        tex_path = os.path.join(temp_dir, "resume.tex")
        with open(tex_path, "w", encoding="utf-8") as tex_file:
            tex_file.write(latex_content)

        if compiler_kind == "tectonic":
            cmd = [compiler_path, "resume.tex", "--outdir", "."]
        else:
            cmd = [compiler_path, "-interaction=nonstopmode", "-halt-on-error", "resume.tex"]

        try:
            result = subprocess.run(
                cmd,
                cwd=temp_dir,
                capture_output=True,
                text=True,
                check=False,
                timeout=60,
            )
        except subprocess.TimeoutExpired:
            logger.error("PDF generation timed out (60s limit reached).")
            return (None, "PDF generation timed out while running LaTeX compiler.")

        if result.returncode != 0:
            stderr = (result.stderr or "").strip()
            stdout = (result.stdout or "").strip()
            error_excerpt = stderr[-300:] if stderr else stdout[-300:]
            logger.error(f"LaTeX compiler failed with code {result.returncode}. Stderr: {stderr[:500]}")
            return (None, f"PDF generation failed: {error_excerpt or 'unknown compiler error'}")

        pdf_path = os.path.join(temp_dir, "resume.pdf")
        if not os.path.exists(pdf_path):
            logger.error("LaTeX compiler reported success, but output PDF was not found.")
            return (None, "PDF generation failed: output file was not created.")

        with open(pdf_path, "rb") as pdf_file:
            pdf_bytes = pdf_file.read()
        logger.info(f"Successfully compiled PDF ({len(pdf_bytes)} bytes generated).")
        return (pdf_bytes, "PDF generated successfully.")

