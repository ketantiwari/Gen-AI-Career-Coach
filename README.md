# Gen AI Career Coach

![GitHub Actions Workflow Status](https://img.shields.io/github/actions/workflow/status/your-username/your-repo-name/ci.yml?branch=main&label=CI%20Build)
![License](https://img.shields.io/github/license/your-username/your-repo-name?label=License)
![Python Version](https://img.shields.io/badge/python-3.11%20%7C%203.12-blue)

A production-ready Streamlit application that utilizes **Retrieval-Augmented Generation (RAG)**, semantic keyword analysis, and dynamic document compilation to parse resumes, estimate ATS compatibility, and provide personalized, context-aware career coaching.

---

## 🏗️ System Architecture

```mermaid
graph TD
    A[User PDF Upload] -->|resume_parser.py| B[Cleaned Plain Text]
    B -->|get_or_build_faiss_index| C[FAISS Vector Index]
    B -->|structure_resume_text| D[Structured Content Model]
    
    %% Q&A Loop
    E[User Q&A Input] -->|answer_question| F[Similarity Search]
    C -->|top_k context| F
    F -->|context + query| G{Diskcache Check}
    G -->|Cache Hit| H[Return Cached Advice]
    G -->|Cache Miss| I[LLM API Gemini/OpenAI]
    I -->|Store Answer| G
    I -->|Return Fresh Advice| J[User UI Output]
    
    %% ATS Scorer
    K[Target Job Role] -->|score_resume_for_role| L[Keyword/Section/Impact Heuristics]
    B --> L
    L -->|Base Score + Checklist| M{ATS LLM Enhanced?}
    M -->|Yes| N[Groq Llama-3 API]
    M -->|No| O[Show Heuristic Results]
    N -->|Refined Suggestions| O
    
    %% Resume Studio
    D -->|resume_studio.py| P[Live HTML Preview]
    D -->|Export Formats| Q[Word DOCX Export]
    D -->|Export Formats| R[LaTeX Source Export]
    R -->|Tectonic/pdflatex| S[PDF Resume Export]
```

---

## 🌟 Core Features

- **Retrieval-Augmented Q&A**: Asks context-aware career advice questions based on uploaded resume content.
- **FAISS Vector Index Reuse**: Hashes PDF bytes to avoid regenerating vector embeddings for identical resumes. Includes automatic TTL cleanup.
- **Response Caching**: Caches LLM prompts on disk to decrease repeated API queries, reducing token costs and improving user response times.
- **ATS Scoring Engine**: Scores resumes out of 100 based on standard recruiter checklists (sections, action-word impact, and semantic keyword matching). Optionally integrates Groq for enhanced feedback.
- **Resume Studio**: Provides templates (Classic ATS, Modern Clean, Minimal One-Page) with custom color/spacing configs. Supports live HTML previews and exports to `.docx`, `.tex`, and compiled `.pdf`.

---

## 📂 Project Structure

```text
Gen AI Career Coach
├── .github/workflows/ci.yml # Continuous Integration build definition
├── data/                    # App data directory (git ignored)
│   ├── indexes/             # Local FAISS vector index files
│   └── cache/               # LLM query response cache
├── pages/                   # Streamlit Multipage layout
│   ├── home_page.py         # Main upload page & career chat Advisor
│   ├── 1_ATS_Scorer.py      # Job compatibility checker
│   └── 2_Resume_Studio.py   # Resume template editor UI
├── src/                     # Core application modules
│   ├── config.py            # Dataclass environment validation
│   ├── logger.py            # Rolling log config (stdout + logs/app.log)
│   ├── resume_parser.py     # PDF reader & text aggregator
│   ├── vector_store.py      # FAISS builder & cache manager
│   ├── rag_pipeline.py      # Cache evaluator & LLM pipeline
│   ├── ats_scorer.py        # Recruitment heuristic checker
│   └── resume_studio.py     # HTML, DOCX, & LaTeX compiler
├── tests/                   # Core Python unit test suite
├── Dockerfile               # Multi-stage image build instructions
├── docker-compose.yml       # Docker compose orchestration definition
├── Makefile                 # Shortcuts for developer commands
└── requirements.txt         # Project requirements manifest
```

---

## 🛠️ Local Development

### Option 1: Native Installation

1. **Install python packages**:
   Make sure you have python 3.11 installed, then run:
   ```bash
   make install
   ```
2. **Configure environment settings**:
   Copy the example env file and fill in your API keys:
   ```bash
   cp .env.example .env
   ```
3. **Launch the application**:
   ```bash
   make run
   ```

### Option 2: Running with Docker (Containerized)

To build and run the entire application inside Docker (isolated from local Python versions):
```bash
# Build the Docker image
make docker-build

# Spin up the container on port 8501
make docker-run
```
The application will be accessible at `http://localhost:8501`. Persistent data (`data/`) and log files (`logs/`) will be mapped back to your local workspace directory.

---

## 🧪 Testing

To run the unit tests locally (which mock external model downloads and API calls to run in under 15 seconds):
```bash
make test
```

Unit tests run automatically in **GitHub Actions** on every push or pull request to the `main` or `master` branches, as defined in `.github/workflows/ci.yml`.

---

## 🚀 Deployment Instructions

### 1. Deploying to Streamlit Community Cloud (Recommended)

Streamlit Community Cloud is the fastest way to launch a live demo:

1. **Push your code** to a public GitHub repository.
2. Go to [Streamlit Community Cloud](https://share.streamlit.io/) and log in with your GitHub account.
3. Click **New app**, then select your repository, branch (`main`), and set the main file path to:
   `app.py`
4. Click **Advanced settings** and paste your environment variables from `.env` into the **Secrets** text area (using TOML format), for example:
   ```toml
   LLM_PROVIDER = "google"
   GOOGLE_API_KEY = "AIzaSy..."
   INDEX_TTL_HOURS = 6
   CACHE_TTL_SECONDS = 600
   ```
5. Click **Deploy!** Your app will be live and automatically rebuilds on every `git push`.

### 2. Deploying to Render (Docker Containerized)

To deploy the Docker image on Render for container-based operations:

1. Sign up on [Render](https://render.com/) and click **New > Web Service**.
2. Connect your GitHub repository.
3. Choose **Docker** as the runtime. (Render will automatically detect the `Dockerfile` in the root).
4. Add your **Environment Variables** in the Render Dashboard (using standard KEY=VALUE format).
5. Specify the port mapping by adding `PORT=8501` to Render's environment config.
6. Click **Deploy Web Service**.

---

## 🏷️ Setting up GitHub Releases (v1.0.0)

To create a tagged release for your project v1.0.0:

1. Tag the commit in your local git environment:
   ```bash
   git tag -a v1.0.0 -m "Release v1.0.0 - Production-ready MVP"
   ```
2. Push the tag to GitHub:
   ```bash
   git push origin v1.0.0
   ```
3. Go to the **Releases** section on your GitHub repository page and click **Draft a new release**. Select `v1.0.0` as the tag, write a brief title (e.g. `v1.0.0 Production MVP`), summarize the feature checklist, and publish!
