from __future__ import annotations

from src.ats_scorer import score_resume_for_role, _normalize, _has_section, _impact_score
from src.config import AppConfig


def test_normalize():
    assert _normalize("  HELLO   WORLD  ") == "hello world"


def test_has_section():
    assert _has_section("this contains experience section", "experience") is True
    assert _has_section("this contains skills", "skills") is True
    assert _has_section("nothing here", "education") is False


def test_impact_score():
    text_no_impact = "Worked on coding tasks daily."
    # Matches "20%" metric and "led"/"improved" action words
    text_some_impact = "Led the development of a product and improved speed by 20% over 3 years."
    assert _impact_score(text_no_impact) == 0
    assert _impact_score(text_some_impact) > 0


def test_score_resume_for_role_heuristic(mocker):
    # Patch CONFIG inside src.ats_scorer to turn off LLM enhancement in unit test
    mocker.patch("src.ats_scorer.CONFIG", AppConfig(ats_use_llm=False))

    resume_text = (
        "John Doe\n"
        "Summary: Experienced software engineer.\n"
        "Skills: Python, Java, SQL, Git.\n"
        "Experience: Led development of cloud app and reduced latency by 30%.\n"
        "Education: BS Computer Science."
    )
    result = score_resume_for_role(resume_text, "Software Engineer")
    assert result.role == "Software Engineer"
    assert isinstance(result.score, int)
    assert 0 <= result.score <= 100
    assert result.section_scores["experience"] > 0
    assert result.section_scores["skills"] > 0
    assert result.llm_enhanced is False

