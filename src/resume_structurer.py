from __future__ import annotations

import re


def _clean_spaces(text: str) -> str:
    return " ".join(text.split())


def _first_match(pattern: str, text: str) -> str:
    match = re.search(pattern, text, flags=re.IGNORECASE)
    return match.group(0).strip() if match else ""


def _split_list_block(block: str) -> list[str]:
    if not block.strip():
        return []
    normalized = re.sub(r"\s*[|;,]\s*", "\n", block)
    normalized = re.sub(r"\s*\.\s+", ".\n", normalized)
    lines = [line.strip(" -\t") for line in normalized.splitlines()]
    return [line for line in lines if len(line) > 1]


def _extract_sections(text: str) -> dict[str, str]:
    section_aliases: dict[str, list[str]] = {
        "summary": ["professional summary", "summary", "profile", "objective"],
        "skills": ["technical skills", "skills", "core skills"],
        "experience": ["work experience", "professional experience", "experience"],
        "projects": ["projects", "project experience"],
        "education": ["education", "academic background"],
        "certifications": ["certifications", "certificates", "licenses"],
    }

    lowered = text.lower()
    found: list[tuple[int, str, str]] = []
    for section, aliases in section_aliases.items():
        best: tuple[int, str] | None = None
        for alias in aliases:
            match = re.search(rf"\b{re.escape(alias)}\b", lowered)
            if match:
                idx = match.start()
                if best is None or idx < best[0]:
                    best = (idx, alias)
        if best is not None:
            found.append((best[0], section, best[1]))

    found.sort(key=lambda item: item[0])
    sections: dict[str, str] = {}
    for i, (start, section, alias) in enumerate(found):
        content_start = start + len(alias)
        content_end = found[i + 1][0] if i + 1 < len(found) else len(text)
        raw = text[content_start:content_end].strip(" :-|\n\t")
        sections[section] = _clean_spaces(raw)
    return sections


def structure_resume_text(resume_text: str) -> dict[str, object]:
    text = _clean_spaces(resume_text)
    sections = _extract_sections(text)

    heading_aliases = [
        "professional summary",
        "summary",
        "profile",
        "objective",
        "technical skills",
        "skills",
        "core skills",
        "work experience",
        "professional experience",
        "experience",
        "projects",
        "project experience",
        "education",
        "academic background",
        "certifications",
        "certificates",
        "licenses",
    ]
    lowered = text.lower()
    first_section_start = min((lowered.find(alias) for alias in heading_aliases if lowered.find(alias) != -1), default=-1)
    header = text[:first_section_start].strip() if first_section_start > 0 else text[:220].strip()

    email = _first_match(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
    phone = _first_match(r"(?:\+\d{1,3}\s?)?(?:\(?\d{3}\)?[-.\s]?)?\d{3}[-.\s]?\d{4}", text)
    linkedin = _first_match(r"(?:https?://)?(?:www\.)?linkedin\.com/[^\s,;]+", text)

    contact_parts = [part for part in [email, phone, linkedin] if part]
    contact = " | ".join(contact_parts)

    name = ""
    header_words = header.split()
    if header_words:
        candidate = " ".join(header_words[:4])
        if "@" not in candidate and len(candidate) < 60:
            name = candidate.title()

    summary = sections.get("summary", "")
    if not summary:
        summary = _clean_spaces(header.replace(name, "", 1))[:320]

    return {
        "name": name or "Your Name",
        "contact": contact,
        "summary": summary,
        "skills": _split_list_block(sections.get("skills", ""))[:24],
        "experience": _split_list_block(sections.get("experience", ""))[:20],
        "projects": _split_list_block(sections.get("projects", ""))[:12],
        "education": _split_list_block(sections.get("education", ""))[:8],
        "certifications": _split_list_block(sections.get("certifications", ""))[:12],
    }
