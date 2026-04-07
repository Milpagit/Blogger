# Blogger — Multi-Agent Content Agency

A local SaaS where you provide a topic and three AI agents collaborate to deliver a polished blog article.

| Agent          | Model                | Role                                                         |
| -------------- | -------------------- | ------------------------------------------------------------ |
| **Researcher** | Llama 3.2 3B (local) | Searches the web, extracts facts and sources                 |
| **Writer**     | Llama 3.2 3B (local) | Drafts the article using research + your writing style (RAG) |
| **Editor**     | Phi-3 Mini (local)   | Reviews quality, SEO, and can request revisions              |

## Architecture

```
Frontend (Next.js)  ←→  Backend (FastAPI)  ←→  Local LLMs (.gguf)
         ↕                      ↕
     SSE stream           ChromaDB (style RAG)
                           DuckDuckGo (web search)
```

## Prerequisites

- **Python 3.11+**
- **Node.js 18+**
- ~6 GB disk space for models

## Setup

### 1. Backend

```bash
cd backend

# Create virtual environment
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # Linux/macOS

# Install dependencies
pip install -r requirements.txt

# Download spaCy model (optional, for advanced text analysis)
# python -m spacy download en_core_web_sm

# Download AI models (~4.3 GB total)
python download_models.py
```

### 2. Seed writing styles (optional but recommended)

```bash
cd backend
python seed_styles.py
```

This ingests the sample articles in `sample_styles/` into ChromaDB so the Writer agent can learn your tone.

### 3. Frontend

```bash
cd frontend
npm install
```

## Running

Start both servers:

```bash
# Terminal 1 — Backend (from /backend)
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Terminal 2 — Frontend (from /frontend)
cd frontend
npm run dev
```

Open **http://localhost:3000** in your browser.

## Usage

1. Enter a topic (e.g., "Tendencias de Ciberseguridad 2026")
2. Optionally add SEO keywords (comma-separated)
3. Click **Generate Article**
4. Watch the agent logs in real-time
5. Download the final `.md` file when complete

## Upload Your Writing Style

Send a POST request to add your own writing samples:

```bash
curl -X POST http://localhost:8000/api/style/upload \
  -H "Content-Type: application/json" \
  -d '{"text": "Your blog post text here...", "label": "my-style"}'
```

Or upload a file:

```bash
curl -X POST http://localhost:8000/api/style/upload-file \
  -F "file=@my_article.md"
```

## Project Structure

```
Blogger/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entry point
│   │   ├── config.py            # Settings (paths, model params)
│   │   ├── schemas.py           # Pydantic request/response models
│   │   ├── routers/
│   │   │   ├── content.py       # /api/generate, /api/stream, /api/result
│   │   │   └── style.py         # /api/style/upload, /api/style/list
│   │   ├── agents/
│   │   │   ├── base.py          # BaseAgent with SSE event logging
│   │   │   ├── researcher.py    # Web search → research brief
│   │   │   ├── writer.py        # RAG + LLM → article draft
│   │   │   └── editor.py        # QA + polish → final article
│   │   ├── tools/
│   │   │   ├── search.py        # DuckDuckGo wrapper
│   │   │   ├── vectordb.py      # ChromaDB (style storage + RAG)
│   │   │   └── text_analysis.py # Word count, readability, SEO checks
│   │   └── services/
│   │       ├── llm.py           # llama-cpp-python model manager
│   │       └── orchestrator.py  # 3-agent pipeline with feedback loop
│   ├── requirements.txt
│   ├── download_models.py       # Script to download .gguf models
│   └── seed_styles.py           # Ingest sample styles into ChromaDB
├── frontend/                    # Next.js 14 + Tailwind CSS
├── models/                      # .gguf model files (gitignored)
├── db_vectorial/                # ChromaDB persistent storage
├── output/                      # Generated articles (.md)
└── sample_styles/               # Example writing-style documents
```

## API Endpoints

| Method | Endpoint                 | Description                                  |
| ------ | ------------------------ | -------------------------------------------- |
| `POST` | `/api/generate`          | Start article generation (returns `task_id`) |
| `GET`  | `/api/stream/{task_id}`  | SSE stream of agent events                   |
| `GET`  | `/api/result/{task_id}`  | Get final article                            |
| `POST` | `/api/style/upload`      | Upload writing-style text                    |
| `POST` | `/api/style/upload-file` | Upload writing-style file                    |
| `GET`  | `/api/style/list`        | List ingested styles                         |
| `GET`  | `/api/health`            | Health check + model availability            |

## Configuration

Environment variables (prefix `BLOGGER_`):

| Variable                | Default | Description               |
| ----------------------- | ------- | ------------------------- |
| `BLOGGER_N_CTX`         | 4096    | Context window size       |
| `BLOGGER_N_THREADS`     | 4       | CPU threads for inference |
| `BLOGGER_MAX_TOKENS`    | 2048    | Max tokens per generation |
| `BLOGGER_TEMPERATURE`   | 0.7     | Generation temperature    |
| `BLOGGER_MAX_REVISIONS` | 2       | Max editor feedback loops |
