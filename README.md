## Backend

Run the FastAPI backend locally:

```bash
uv run uvicorn app.main:app --reload
```

Health check:

```bash
curl http://localhost:8000/api/v1/health
```

Run backend checks:

```bash
uv run pytest
uv run ruff check .
```
