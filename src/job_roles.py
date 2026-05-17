from __future__ import annotations

import re

JOB_ROLE_SKILLS: dict[str, list[str]] = {
    "AI/ML Engineer": [
        "python",
        "machine learning",
        "deep learning",
        "tensorflow",
        "pytorch",
        "nlp",
        "computer vision",
        "model deployment",
        "mlops",
        "docker",
        "kubernetes",
        "aws",
        "gcp",
    ],
    "Data Scientist": [
        "python",
        "statistics",
        "machine learning",
        "feature engineering",
        "pandas",
        "numpy",
        "scikit-learn",
        "sql",
        "data visualization",
        "experimentation",
        "a/b testing",
        "tableau",
        "power bi",
    ],
    "Data Analyst": [
        "sql",
        "excel",
        "tableau",
        "power bi",
        "data cleaning",
        "dashboards",
        "reporting",
        "kpi",
        "business insights",
        "python",
        "statistics",
    ],
    "HR": [
        "recruitment",
        "talent acquisition",
        "employee engagement",
        "hr policies",
        "performance management",
        "onboarding",
        "payroll",
        "communication",
        "stakeholder management",
    ],
    "Operations Head": [
        "operations management",
        "process optimization",
        "sop",
        "budgeting",
        "team leadership",
        "kpi",
        "vendor management",
        "risk management",
        "cross-functional collaboration",
        "strategic planning",
    ],
}


def available_roles() -> list[str]:
    return sorted(JOB_ROLE_SKILLS.keys()) + ["Other (Custom Role)"]


def infer_keywords_for_custom_role(role: str) -> list[str]:
    role_l = role.lower().strip()
    base = [
        "communication",
        "problem solving",
        "team collaboration",
        "stakeholder management",
        "results",
    ]

    domain_map: dict[str, list[str]] = {
        "data": ["sql", "excel", "python", "reporting", "dashboard", "analytics"],
        "analyst": ["sql", "kpi", "business insights", "reporting"],
        "scientist": ["machine learning", "statistics", "python", "experimentation"],
        "ml": ["machine learning", "deep learning", "pytorch", "tensorflow", "mlops"],
        "ai": ["machine learning", "nlp", "model deployment", "python"],
        "hr": ["recruitment", "onboarding", "talent acquisition", "employee engagement"],
        "operations": ["operations management", "process optimization", "kpi", "risk management"],
        "product": ["product strategy", "roadmap", "user research", "cross-functional collaboration"],
        "marketing": ["seo", "campaigns", "content strategy", "analytics"],
        "sales": ["lead generation", "crm", "pipeline", "negotiation"],
        "finance": ["financial modeling", "budgeting", "forecasting", "variance analysis"],
        "software": ["python", "api", "system design", "testing", "git"],
        "engineer": ["problem solving", "implementation", "optimization", "documentation"],
    }

    inferred = []
    tokens = re.findall(r"[a-zA-Z]+", role_l)
    for token in tokens:
        if token in domain_map:
            inferred.extend(domain_map[token])

    seen = set()
    merged = []
    for kw in inferred + base:
        if kw not in seen:
            seen.add(kw)
            merged.append(kw)
    return merged[:20]
