# Gen AI Career Coach

![Gen AI Career Coach App Preview](docs/app-preview.png)

A Streamlit app that uses Retrieval-Augmented Generation (RAG) to analyze a resume and provide personalized career advice.

## Features
- Upload a PDF resume
- Resume fingerprinting and FAISS index reuse for same PDF
- Auto-cleanup of old indexes using TTL
- Prompt-response caching with TTL to reduce repeated LLM calls
- ATS scoring with dynamic job role support (`Other` custom role)
- ATS mechanical-fit checklist and missing-keyword detection (optional Groq enhancement)
- Ask career questions and get context-aware responses

## Tech Stack
- Streamlit
- LangChain
- FAISS
- HuggingFace sentence-transformers
- PyPDF2
- RapidFuzz
- Gemini/OpenAI for Q&A (configurable)
- Groq (optional) for ATS checklist/keyword enhancement

## Setup
1. Create virtual environment
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```
2. Install dependencies
```powershell
pip install -r requirements.txt
```
3. Configure environment
```powershell
Copy-Item .env.example .env
```
Then update keys/settings in `.env`:
```env
LLM_PROVIDER=google
GOOGLE_API_KEY=your_key_here
GOOGLE_MODEL=gemini-2.5-flash

# Optional OpenAI fallback
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4o-mini

# Caching/cleanup
CACHE_TTL_SECONDS=600
INDEX_TTL_HOURS=6

# Optional ATS LLM enhancement
ATS_USE_LLM=true
ATS_LLM_PROVIDER=groq
GROQ_API_KEY=your_groq_key
GROQ_MODEL=llama-3.1-8b-instant
```

## Run
```powershell
.\run_app.ps1
```
Fallback:
```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.fileWatcherType none
```

## Project Structure
- `app.py`: Streamlit interface
- `src/resume_parser.py`: PDF text extraction + resume fingerprint
- `src/vector_store.py`: chunking, embeddings, FAISS index build/load/reuse/cleanup
- `src/rag_pipeline.py`: retrieval + LLM answer generation
- `src/ats_scorer.py`: ATS scoring + mechanical-fit checklist + optional Groq enhancement
- `src/job_roles.py`: predefined roles + custom role keyword inference
- `src/prompts.py`: prompt templates
- `src/config.py`: centralized settings
- `run_app.ps1`: app runner with centralized Python bytecode cache

## Notes
- `all-MiniLM-L6-v2` is an open-source model and commonly used for free local embeddings.
- ATS score is an estimator based on common ATS patterns; vendor-specific ATS scores vary by company.
