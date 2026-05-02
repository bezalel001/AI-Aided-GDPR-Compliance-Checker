## Backend

Start the local PostgreSQL database:

```bash
docker compose up -d postgres
```

Run the FastAPI backend locally:

```bash
uv run uvicorn app.main:app --reload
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
```

Run backend checks:

```bash
uv run pytest
uv run ruff check .
```
