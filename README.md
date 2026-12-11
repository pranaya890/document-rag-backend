# Document RAG Backend

A FastAPI backend with two capabilities:

1. **Document ingestion**: upload PDF or TXT files, split them with one of two chunking strategies, embed the chunks, store vectors in Qdrant and metadata in PostgreSQL.
2. **Conversational RAG with interview booking**: custom retrieval-augmented generation (no `RetrievalQAChain`), Redis chat memory, and LLM-based interview booking, all through one chat endpoint.

## Tech stack

| Component | Technology |
|---|---|
| Backend | FastAPI (Python) |
| LLM | Google Gemini API (`google-genai`) |
| Embeddings | Sentence Transformers (`all-MiniLM-L6-v2`, 384 dimensions) |
| Vector database | Qdrant (cosine distance) |
| Relational database | PostgreSQL + SQLAlchemy |
| Chat memory | Redis |
| PDF extraction | PyMuPDF |
| Chunking | LangChain Text Splitters |
| Validation | Pydantic |
| Infrastructure | Docker Compose (PostgreSQL, Redis, Qdrant) |
| Testing | Pytest |

## Architecture

```mermaid
flowchart LR
    subgraph Ingestion
        U["Upload PDF or TXT"] --> V["Validate"] --> X["Extract text"]
        X --> C["Chunk (fixed or recursive)"] --> E["Embed"]
        E --> Q[("Qdrant")]
        C --> M[("PostgreSQL: document metadata")]
    end
    subgraph Chat
        Msg["POST /chat"] --> R[("Redis: history and pending booking")]
        Msg --> Ex["Gemini: booking extraction"]
        Ex -->|"booking turn"| B["Booking service"] --> P[("PostgreSQL: bookings")]
        Ex -->|"question"| Ret["Embed query and Qdrant search"]
        Ret --> Pr["Prompt builder"] --> G["Gemini answer"]
    end
```

Each chat message is first checked by Gemini for booking intent. Booking turns go to the booking service, and everything else goes through retrieval and answer generation.

## Project structure

```
app/
  api/        # thin routes: ingestion, chat, bookings, health
  core/       # settings, exceptions
  services/   # business logic: document, embeddings, rag, memory, booking
  database/   # PostgreSQL, Redis, Qdrant connections and repositories
  models/     # SQLAlchemy tables
  schemas/    # Pydantic request/response models
  utils/      # file validation
tests/        # unit and service tests
tests/integration/   # API tests (Gemini is faked)
```

## Setup

Requires Python 3.10 or newer (developed on 3.14) and Docker with Compose.

```bash
# 1. Clone and enter the repo
git clone git@github.com:pranaya890/document-rag-backend.git
cd document-rag-backend

# 2. Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate

# 3. Install CPU-only PyTorch first, then the rest
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt

# 4. Create your environment file and fill in the values
cp .env.example .env

# 5. Start PostgreSQL, Redis and Qdrant
docker compose up -d

# 6. Run the API (tables and the Qdrant collection are created at startup)
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs for the interactive Swagger UI.

The first run downloads the embedding model (about 90 MB) from Hugging Face.

## Configuration

All settings come from environment variables (see `.env.example`). Never commit `.env`.

| Variable | Purpose |
|---|---|
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `POSTGRES_HOST`, `POSTGRES_PORT` | PostgreSQL. Docker Compose uses the same values to create the database |
| `REDIS_HOST`, `REDIS_PORT` | Redis |
| `QDRANT_HOST`, `QDRANT_PORT`, `QDRANT_COLLECTION` | Qdrant |
| `GEMINI_API_KEY` | Your Gemini API key |
| `GEMINI_MODEL` | Gemini model name. Free-tier daily limits are per model, so choose one your key can use |
| `EMBEDDING_MODEL`, `EMBEDDING_DIMENSION` | Must match: `all-MiniLM-L6-v2` outputs 384 |
| `MAX_UPLOAD_SIZE_MB` | Upload size limit |

Postgres reads its credentials only when its volume is first created. If you change them later, run `docker compose down -v` and start again (this deletes the data).

## API

### Health

| Method | Path | Description |
|---|---|---|
| GET | `/health` | The process is up |
| GET | `/health/ready` | PostgreSQL, Redis and Qdrant are reachable (`503` if any is down) |

### Documents

| Method | Path | Description |
|---|---|---|
| POST | `/api/v1/documents/upload` | Upload a `.pdf` or `.txt` file (multipart form: `file`, `strategy` = `fixed` or `recursive`) |
| GET | `/api/v1/documents` | List documents, newest first |
| GET | `/api/v1/documents/{document_id}` | One document's metadata |

Upload errors: `400` invalid file (wrong type, empty, too large, fake content, encrypted or text-less PDF), `409` the same file was already uploaded, `422` unknown strategy.

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/documents/upload \
  -F "file=@policy.pdf;type=application/pdf" \
  -F "strategy=recursive"
```

```json
{
  "id": "6a015e24-3574-4921-b482-11c04573b077",
  "filename": "policy.pdf",
  "content_type": "application/pdf",
  "chunking_strategy": "recursive",
  "chunk_count": 12,
  "created_at": "2026-12-11T08:00:06.859451Z"
}
```

(Values are illustrative.)

### Chat and interview booking

| Method | Path | Description |
|---|---|---|
| POST | `/api/v1/chat` | Ask a document question or continue an interview booking |
| GET | `/api/v1/bookings/{booking_id}` | Fetch a confirmed booking |

Request: `{"session_id": "user-123", "message": "..."}`. The session id may contain letters, digits, `_` and `-` (up to 64 characters). Each session has its own history and booking state.

**Document question.** The answer is grounded in retrieved chunks, and `sources` lists them:

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"session_id": "user-123", "message": "What is the refund policy?"}'
```

The response has `session_id`, `answer`, `sources` (`document_id`, `filename`, `chunk_index`, `score`) and `booking` (`null` for plain questions).

**Interview booking.** A booking is a short conversation in the same session:

```text
You:  I'd like to book an interview
Bot:  To book your interview I still need your name, email, date and time.
You:  I am Priya Sharma, priya@example.com
Bot:  To book your interview I still need your date and time.
You:  Tomorrow at 3pm
Bot:  Please confirm your interview booking: ... Reply 'yes' to confirm, send a correction, or say 'cancel'.
You:  yes
Bot:  Your interview is booked for ... Your booking ID is <uuid>.
```

The `booking` field reports progress: `status` is `collecting`, `awaiting_confirmation`, `confirmed` or `cancelled`, plus `missing_fields` and, once saved, `booking_id`. Then:

```bash
curl -s http://127.0.0.1:8000/api/v1/bookings/<booking_id>
```

Booking rules:
- Gemini extracts the name, email, date and time. Every value is validated afterwards (email format, real future date within a year, 24-hour time), so invalid or past values are asked for again.
- Nothing is saved until the user confirms. A "yes" that comes with a correction does not save.
- Unconfirmed details live in Redis for 30 minutes and are deleted on confirm or cancel.
- Booking messages are not stored in the chat history, because they contain personal data.
- Booking ids are random UUIDs, so bookings cannot be guessed or enumerated.

Chat errors: `503` when Gemini or Redis is unavailable (generic message, no internals), `422` for an invalid session id or empty message.

## Design notes

- **Custom RAG.** `retriever.py` embeds the question and queries Qdrant (top 4, minimum cosine score 0.2), `prompt_builder.py` assembles history, context and question, and `generator.py` calls Gemini. No `RetrievalQAChain`.
- **Chunking strategies.** `fixed` splits purely by character count (500 characters, 50 overlap). `recursive` prefers paragraph, line and word boundaries, with the same size and overlap.
- **Memory.** Redis keeps the last 10 messages per session, expiring after 1 hour of inactivity.
- **Upload safety.** Extension, content type, size, and real content (PDF header, valid UTF-8 text) are checked. The filename is never used as a file path, and duplicates are detected by SHA-256 hash.
- **Errors.** Internal exceptions are logged by type and are never returned to the client.
- **Time zone.** "Tomorrow" and "today" use the server's local time.

## Tests

```bash
docker compose up -d
pytest -q
```

The suite includes unit tests (validation, extraction, chunking), Redis and PostgreSQL tests (memory, booking flow), and API integration tests with Qdrant and the real embedding model. Gemini is faked in tests, so they use no API quota. Tests clean up the data they create. If a service is not running, the tests that need it are skipped.

## Limitations

- No authentication. Knowing a booking id is the only access control for `GET /bookings/{id}`.
- Scanned PDFs without a text layer are rejected (no OCR).
- Only UTF-8 text files are supported.
- Each non-booking chat message uses two Gemini calls, so free-tier quotas run out quickly.
- Only the three infrastructure services run in Docker. The API runs from the virtual environment.