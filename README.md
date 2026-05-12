<p align="center">
  <img src="docs/assets/hero.svg" alt="Support Atlas" width="800">
</p>

# Support Atlas

A polished FastAPI RAG workspace for support teams that need grounded answers from uploaded documents, visible source chunks, and a feedback loop that makes the system easier to trust.

[![Dockerfile](https://img.shields.io/badge/Dockerfile-included-0db7ed?logo=docker&logoColor=white)](Dockerfile)

## Problem

Support teams usually work across scattered PDFs, policy notes, internal docs, and wiki pages. That creates three recurring issues:

- Answers take too long to find.
- Responses drift when agents rely on memory instead of sources.
- Feedback about answer quality is hard to review in one place.

## Practical Solution

Support Atlas turns that document pile into a simple support workflow:

- Upload PDFs, text files, or markdown documents.
- Chunk and index the content in ChromaDB.
- Ask a question and retrieve cited source chunks.
- Generate a grounded answer with Groq.
- Capture feedback and show live usage analytics.

The result is a small product that feels like a real support desk, not just a chat demo.

## Highlights

- Light, product-studio frontend with a left upload rail and a chat workspace.
- Searchable document library with live filtering.
- Feedback trends and source-usage analytics.
- Fast local hashing embeddings for deterministic indexing.
- FastAPI + Jinja2 server-rendered dashboard.
- Playwright showcase flow that generates README assets.

## Screenshots

The gallery below is generated from the Playwright showcase test and lives in `docs/screenshots/`.

| Dashboard | Upload state |
| --- | --- |
| ![Dashboard](docs/screenshots/support-atlas-01-dashboard.png) | ![Upload state](docs/screenshots/support-atlas-02-upload.png) |
| ![Answer state](docs/screenshots/support-atlas-03-answer.png) | ![Feedback state](docs/screenshots/support-atlas-04-feedback.png) |

### Animated Demo

![Support Atlas animated demo](docs/screenshots/support-atlas-demo.gif)

## Setup

1. Create a virtual environment.
2. Install dependencies from `requirements-dev.txt`.
3. Install the Chromium browser for Playwright.
4. Set `GROQ_API_KEY` in your environment.
5. Start the API with Uvicorn.

```bash
pip install -r requirements-dev.txt
playwright install chromium
uvicorn app.main:app --reload
```

## Environment Variables

Key runtime settings live in `.env.example`.

- `GROQ_API_KEY` - Groq API key.
- `GROQ_CHAT_MODEL` - Chat model name.
- `GROQ_BASE_URL` - Groq OpenAI-compatible base URL.
- `DATA_DIR` - Root directory for uploads, feedback, and vector data.
- `CHROMA_PERSIST_DIR` - Vector-store persistence directory.
- `CHROMA_COLLECTION_NAME` - Chroma collection name.
- `CHUNK_SIZE` and `CHUNK_OVERLAP` - Document chunking controls.
- `CHROMA_EMBEDDING_FUNCTION` - Compatibility setting; this build uses fast local hashing embeddings.

## Local Demo

Open the app at `http://127.0.0.1:8000` after startup. The UI shows:

- A problem/solution hero that explains the workflow.
- A left rail for uploads and searchable documents.
- A central chat experience with source chunks.
- Feedback cards and live analytics for answer quality.

## Regenerating the Showcase

Run the browser-driven capture flow to refresh the screenshots and GIF:

```bash
RUN_SHOWCASE=1 pytest tests/e2e/test_showcase.py -q
```

That command starts the app, uses Playwright to drive the demo, and writes the artifacts into `docs/screenshots/`.

## API Endpoints

### Health

```bash
curl http://127.0.0.1:8000/health
```

### Upload a document

```bash
curl -X POST http://127.0.0.1:8000/api/v1/documents/upload \
  -F "file=@./docs/policy.txt"
```

### Ask a question

```bash
curl -X POST http://127.0.0.1:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"question":"What is your refund policy?","top_k":4}'
```

### Send feedback

```bash
curl -X POST http://127.0.0.1:8000/api/v1/feedback \
  -H "Content-Type: application/json" \
  -d '{"question":"What is your refund policy?","answer":"...","rating":5,"comment":"Helpful"}'
```

## Architecture

```mermaid
flowchart LR
  A[Upload PDF/TXT] --> B[Document Service]
  B --> C[Chunking]
  C --> D[Local Hashing Embeddings]
  D --> E[ChromaDB]
  F[Chat Request] --> G[RAG Service]
  G --> E
  G --> H[Groq Chat Model]
  H --> I[Answer + Source Chunks]
  I --> J[Feedback Endpoint]
```

## Docker

```bash
docker build -t rag-support-agent-fastapi .
docker run --rm -p 8000:8000 --env-file .env rag-support-agent-fastapi
```

## Testing

Run the fast API and frontend smoke tests:

```bash
pytest -q
```

Run the Playwright showcase test when you want to regenerate the screenshot gallery:

```bash
RUN_SHOWCASE=1 pytest tests/e2e/test_showcase.py -q
```
This project demonstrates:

- FastAPI backend architecture
- RAG pipeline design
- Document upload and chunking
- ChromaDB vector search
- LLM answer generation with source chunks
- Feedback capture and usage analytics
- Dockerized local deployment
- API testing and Playwright showcase automation
