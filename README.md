## Project Structure

```text
backend/   FastAPI API, GDPR requirement data, PostgreSQL config, backend tests
frontend/  React/Vite TypeScript UI
docs/      Thesis design artefacts and generated figures
scripts/   Diagram generation utilities
```

## Backend

Start the local PostgreSQL database:

```bash
cd backend
docker compose up -d postgres
```

Run the FastAPI backend locally:

```bash
cd backend
uv run uvicorn app.main:app --reload
```

For local LLM judging, make sure Ollama is running and the configured model is available:

```bash
ollama serve
ollama pull gemma2:2b
```

Semantic retrieval uses a local sentence-transformer model by default:

```bash
COMPLIANCE_CHECKER_EMBEDDING_BACKEND=sentence_transformers
COMPLIANCE_CHECKER_SENTENCE_TRANSFORMER_MODEL=sentence-transformers/all-MiniLM-L6-v2
```

The first run may download the embedding model. For offline-only use after the model is cached,
set `COMPLIANCE_CHECKER_SENTENCE_TRANSFORMER_LOCAL_FILES_ONLY=true`.

Health check:

```bash
curl http://localhost:8000/api/v1/health
```

Evidence document endpoints:

```bash
curl http://localhost:8000/api/v1/evidence-documents
curl http://localhost:8000/api/v1/evidence-documents/{evidence_document_id}/chunks
curl http://localhost:8000/api/v1/evidence-documents/{evidence_document_id}/retrieval/A13-11
curl -X POST http://localhost:8000/api/v1/evidence-documents/{evidence_document_id}/judgments/A13-11 \
  -H "Content-Type: application/json" \
  -d '{"top_k": 3}'
curl -X POST http://localhost:8000/api/v1/analysis-runs \
  -H "Content-Type: application/json" \
  -d '{"evidence_document_id": "{evidence_document_id}", "requirement_codes": ["A13-11"], "top_k": 3}'
curl http://localhost:8000/api/v1/analysis-runs
curl http://localhost:8000/api/v1/analysis-runs/{analysis_run_id}
curl http://localhost:8000/api/v1/analysis-runs/{analysis_run_id}/report
```

Analysis runs are executed in the background. The `POST /analysis-runs` response returns a queued
run immediately; poll `GET /analysis-runs/{analysis_run_id}` until the status is `completed` or
`failed`, then fetch the report.

Run backend checks:

```bash
cd backend
uv run pytest
uv run ruff check .
```

Run the evaluation baseline:

```bash
cd backend
uv run python scripts/run_evaluation.py
```

The default evaluation uses deterministic hashing embeddings and a heuristic judge for a fast
baseline. To evaluate the configured sentence-transformer embeddings and Ollama judge:

```bash
uv run python scripts/run_evaluation.py --embedding configured --judge ollama
```

## Frontend

Install the React app dependencies:

```bash
cd frontend
npm install
```

Start the frontend:

```bash
npm run dev
```

The UI expects the backend at `http://localhost:8000/api/v1` by default. To override it,
create `frontend/.env` from `frontend/.env.example` and change `VITE_API_BASE_URL`.
Reports can be copied as Markdown, downloaded as Markdown, or printed/saved as PDF from the browser.
