# Document RAG Backend

A FastAPI backend with two capabilities:

1. Document ingestion: upload PDF/TXT files, chunk them (two selectable strategies), embed them, and store vectors in Qdrant and metadata in PostgreSQL.
2. Conversational RAG with interview booking: custom retrieval-augmented generation (no `RetrievalQAChain`), Redis chat memory, and LLM-based interview booking.

> Status: under development. Phase 1 (project initialization ) is in progress.

## Tech Stack

| Component | Technology |
|---|---|
| Backend | FastAPI (Python) |
| LLM | Google Gemini API |
| Embeddings | Sentence Transformers |
| Vector database | Qdrant |
| Relational database | PostgreSQL + SQLAlchemy |
| Chat memory | Redis |
| PDF extraction | PyMuPDF |
| Chunking | LangChain Text Splitters |
| Validation | Pydantic |
| Testing | Pytest |

## Project Structure

```
app/
  api/        # thin FastAPI routes
  core/       # config, dependencies, exceptions
  services/   # business logic (document, embeddings, rag, memory, booking)
  database/   # PostgreSQL, Redis, Qdrant connections
  models/     # SQLAlchemy tables
  schemas/    # Pydantic request/response models
  utils/      # small helpers
tests/
```

## Setup (local development)

Requires Python 3.10+ (developed on 3.14).

```bash
# 1. Clone and enter the repo
git clone git@github.com:pranaya890/document-rag-backend.git
cd document-rag-backend

# 2. Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate

# 3. Install CPU-only PyTorch first
pip install torch --index-url https://download.pytorch.org/whl/cpu

# 4. Install the remaining dependencies
pip install -r requirements.txt

# 5. Create your environment file and fill in the values
cp .env.example .env
```

we should not commit `.env`. It is listed in `.gitignore`.


