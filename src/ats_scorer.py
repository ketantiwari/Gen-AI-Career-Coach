from __future__ import annotations

import json
import re
from dataclasses import dataclass

from langchain_openai import ChatOpenAI
from rapidfuzz import fuzz

from src.config import CONFIG
from src.job_roles import JOB_ROLE_SKILLS, infer_keywords_for_custom_role
from src.logger import get_logger

logger = get_logger("ats_scorer")


@dataclass(frozen=True)
class ATSResult:
    role: str
    score: int
    section_scores: dict[str, int]
    matched_keywords: list[str]
    missing_keywords: list[str]
    recommendations: list[str]
    estimator_note: str
    llm_enhanced: bool = False


def _normalize(text: str) -> str:
    return " ".join(text.lower().split())


def _has_section(text: str, section_name: str) -> bool:
    pattern = rf"\b{re.escape(section_name.lower())}\b"
    return re.search(pattern, text) is not None


def _section_score(normalized_text: str) -> tuple[int, dict[str, int]]:
    sections = {
        "summary": 15,
        "skills": 20,
        "experience": 25,
        "projects": 15,
        "education": 10,
        "certifications": 5,
        "contact": 10,
    }
    earned = {}
    for section, weight in sections.items():
        earned[section] = weight if _has_section(normalized_text, section) else 0
    return sum(earned.values()), earned


def _impact_score(text: str) -> int:
    metric_hits = len(re.findall(r"\b\d+%|\b\d+\+|\$\d+|\b\d+\s?(years|yrs|months)\b", text.lower()))
    action_hits = len(
        re.findall(
            r"\b(led|built|improved|increased|reduced|developed|implemented|optimized|delivered)\b",
            text.lower(),
        )
    )
    score = min(10, metric_hits * 2 + min(action_hits, 5))
    return score


def _keyword_match_score(normalized_text: str, keywords: list[str]) -> tuple[int, list[str], list[str]]:
    matched = []
    missing = []
    for kw in keywords:
        direct = kw in normalized_text
        fuzzy_hit = fuzz.partial_ratio(kw, normalized_text) >= 90
        if direct or fuzzy_hit:
            matched.append(kw)
        else:
            missing.append(kw)
    ratio = len(matched) / max(len(keywords), 1)
    score = int(round(ratio * 50))
    return score, matched, missing


def score_resume_for_role(resume_text: str, role: str) -> ATSResult:
    logger.info(f"Scoring resume for target role: '{role}'")
    normalized = _normalize(resume_text)
    role_keywords = JOB_ROLE_SKILLS.get(role) or infer_keywords_for_custom_role(role)

    logger.info(f"Loaded {len(role_keywords)} keywords for role evaluation.")
    keyword_score, matched, missing = _keyword_match_score(normalized, role_keywords)
    section_total, per_section = _section_score(normalized)
    impact = _impact_score(resume_text)

    # Total = keywords(50) + sections(40) + impact(10)
    section_weighted = int(round((section_total / 100) * 40))
    total = max(0, min(100, keyword_score + section_weighted + impact))
    logger.info(f"Base ATS scores - Total: {total}/100, Keywords: {keyword_score}/50, Sections: {section_weighted}/40, Impact: {impact}/10")

    recommendations = _build_mechanical_checklist(role=role, missing_keywords=missing, section_scores=per_section, impact=impact)

    llm_enhanced = False
    if CONFIG.ats_use_llm and CONFIG.ats_llm_provider.lower().strip() == "groq" and CONFIG.groq_api_key:
        logger.info("ATS LLM enhancement is enabled. Running Groq LLM-enhanced recommendations...")
        enhanced_recs, enhanced_missing = _enhance_recommendations_with_groq(
            role=role,
            resume_text=resume_text,
            score=total,
            missing_keywords=missing,
            base_recommendations=recommendations,
        )
        if enhanced_recs:
            recommendations = enhanced_recs
            missing = enhanced_missing or missing
            llm_enhanced = True
            logger.info("ATS recommendations successfully enhanced using Groq LLM.")
    elif CONFIG.ats_use_llm:
        logger.warning("ATS LLM enhancement enabled, but conditions not met (requires Groq provider and GROQ_API_KEY).")

    return ATSResult(
        role=role,
        score=total,
        section_scores=per_section,
        matched_keywords=matched,
        missing_keywords=missing,
        recommendations=recommendations,
        estimator_note="ATS score is an estimator based on common ATS patterns; exact vendor scoring varies by company.",
        llm_enhanced=llm_enhanced,
    )


def _enhance_recommendations_with_groq(
    role: str,
    resume_text: str,
    score: int,
    missing_keywords: list[str],
    base_recommendations: list[str],
) -> tuple[list[str], list[str]]:
    snippet = resume_text[:2500]
    prompt = (
        "You are an ATS mechanical-fit checker.\n"
        "Return only valid JSON with this exact schema:\n"
        '{"recommendations":["..."],"missing_keywords":["..."]}\n'
        "Rules:\n"
        "- recommendations: exactly 3 short strings\n"
        "- recommendations must be checklist-style mechanical ATS checks only\n"
        "- do not provide detailed rewrite coaching\n"
        "- no markdown, no bullets, no extra text\n"
        "- missing_keywords should be role-relevant and absent from the resume\n"
        f"Target role: {role}\n"
        f"Current ATS score: {score}/100\n"
        f"Reference missing keywords from heuristic: {', '.join(missing_keywords[:12]) or 'none'}\n"
        "Focus on keyword coverage, missing sections, and measurable-impact presence.\n"
        f"Resume snippet:\n{snippet}\n"
    )
    try:
        logger.info(f"Querying Groq LLM model '{CONFIG.groq_model}' for enhanced suggestions")
        llm = ChatOpenAI(
            api_key=CONFIG.groq_api_key,
            base_url="https://api.groq.com/openai/v1",
            model=CONFIG.groq_model,
            temperature=0.2,
        )
        response = llm.invoke([{"role": "user", "content": prompt}])
        text = response.content if isinstance(response.content, str) else ""
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1 or end <= start:
            logger.warning(f"Could not parse valid JSON from Groq LLM response: {text[:150]}")
            return (base_recommendations, missing_keywords)
        payload = json.loads(text[start : end + 1])
        recs_raw = payload.get("recommendations", [])
        missing_raw = payload.get("missing_keywords", [])
        recs = []
        for item in recs_raw:
            if isinstance(item, str):
                cleaned = re.sub(r"^\s*[-*:\d.]+\s*", "", item.strip())
                if cleaned:
                    recs.append(cleaned)
        recs = recs[:3]
        missing_clean = []
        for item in missing_raw:
            if isinstance(item, str):
                kw = item.strip().lower()
                if kw and kw not in missing_clean:
                    missing_clean.append(kw)
        return (recs if recs else base_recommendations, missing_clean[:20])
    except Exception as exc:
        logger.error(f"Error querying Groq LLM for ATS enhancement: {exc}")
        return (base_recommendations, missing_keywords)



def _build_mechanical_checklist(
    role: str,
    missing_keywords: list[str],
    section_scores: dict[str, int],
    impact: int,
) -> list[str]:
    checklist = []
    if missing_keywords:
        checklist.append(f"Add 6-10 relevant {role} keywords in Skills/Experience sections.")
    low_sections = [name for name, score in section_scores.items() if score == 0]
    if low_sections:
        section_labels = ", ".join(low_sections[:3])
        checklist.append(f"Add or rename missing resume sections: {section_labels}.")
    if impact < 4:
        checklist.append("Include measurable outcomes in Experience/Projects (%, $, scale, or time saved).")
    if not checklist:
        checklist.append("Mechanical ATS fit looks good; maintain role-specific keywords and clear section headers.")
    return checklist[:3]
