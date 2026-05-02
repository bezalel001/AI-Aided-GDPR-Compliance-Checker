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
curl http://localhost:8000/api/v1/analysis-runs/{analysis_run_id}/report
```

Run backend checks:

```bash
cd backend
uv run pytest
uv run ruff check .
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
