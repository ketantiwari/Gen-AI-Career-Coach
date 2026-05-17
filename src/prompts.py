SYSTEM_PROMPT = """You are an expert AI Career Coach.
Use only the provided resume context for personalized advice.
If context is missing, say what is missing and suggest what the user should provide.
Keep answers practical, concise, and action-oriented.
"""


def build_user_prompt(context: str, question: str) -> str:
    return f"""Resume context:
{context}

User question:
{question}

Provide a personalized, specific response."""
