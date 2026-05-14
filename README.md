# AI-Aided GDPR Transparency Checker

AI-Aided GDPR Transparency Checker is a local-first fullstack application for reviewing whether a
privacy notice contains evidence for GDPR transparency requirements under Articles 12, 13, and 14.
It combines document ingestion, semantic retrieval, local LLM judging, structured validation,
persistent audit trails, and a React review interface into one reproducible compliance-analysis
workflow.

Although this project was created as a thesis prototype, it uses production-oriented engineering
practices: domain data is versioned, model behavior is constrained through typed schemas and
validation, analysis runs are persisted with metadata, and the frontend is designed around the
reviewer workflow rather than a one-off demo.

The system is intended to support privacy and legal review work by making potential compliance gaps
easier to find and inspect. It does not provide legal advice, does not certify GDPR compliance, and
should not replace human legal assessment.

## At a Glance

- Fullstack TypeScript/Python application with a FastAPI backend and React/Vite frontend.
- Local-first AI workflow using sentence-transformer embeddings and Ollama-based LLM judging.
- Retrieval-augmented analysis pipeline with citation validation and stored evidence traces.
- PostgreSQL persistence for documents, chunks, retrieval results, judgments, citations, raw model
  output, and run metadata.
- Background analysis execution with status polling and historical report loading.
- Markdown and browser-printable reporting for audit and remediation workflows.
- Automated backend tests plus an evaluation runner for deterministic and model-backed experiments.

## Goals

- Help reviewers identify whether a privacy notice contains evidence for GDPR transparency duties.
- Keep the main analysis workflow local by default, including retrieval, LLM judging, and storage.
- Produce explainable outputs with requirement-level verdicts, cited evidence, missing information,
  confidence values, and model/run metadata.
- Support reproducible experimentation for thesis evaluation, including deterministic baselines and
  model-backed analysis runs.
- Provide a small but complete fullstack application that connects ingestion, chunking, retrieval,
  judgment, persistence, reporting, and a browser UI.

## Engineering Highlights

- **End-to-end product flow:** the project covers the full path from privacy notice ingestion to
  evidence retrieval, LLM judgment, persisted results, report generation, and frontend review.
- **Explainable AI design:** every verdict is tied back to retrieved chunks and paragraph IDs, so a
  reviewer can inspect why the system reached a conclusion.
- **Local-first privacy posture:** the default workflow avoids external model APIs and keeps
  sensitive notice text in the local database and local model runtime.
- **Typed API boundary:** FastAPI and Pydantic schemas define request/response contracts for
  documents, requirements, chunks, retrieval results, judgments, analysis runs, and reports.
- **Auditable persistence model:** SQLAlchemy models capture run configuration, model names, prompt
  versions, retrieval scores, citations, and raw LLM output for later inspection.
- **Asynchronous user experience:** analysis runs are queued and processed in the background while
  the frontend polls for completion and prevents report access before results are ready.
- **Evaluation support:** deterministic embeddings and a heuristic judge provide a fast baseline,
  while configured sentence-transformer and Ollama runs support model-backed comparison.
- **Pragmatic quality controls:** backend tests cover health checks, requirement loading, document
  ingestion, chunking, retrieval, judging, analysis runs, reports, and evaluation behavior.

## What This Demonstrates

This repository is meant to show more than framework familiarity. It demonstrates the ability to
design and implement an applied AI system where correctness, traceability, and user trust matter.

- Backend API design with clear domain boundaries, typed schemas, persistence models, and service
  layers.
- Practical retrieval-augmented generation architecture using local embeddings and local LLM
  inference.
- Defensive handling of LLM output through structured JSON expectations, validation, citation
  checks, and conservative verdicts.
- Fullstack integration across React, FastAPI, PostgreSQL, background processing, and local model
  services.
- Product thinking around reviewer workflows, historical runs, report exports, and auditability.
- Research-oriented evaluation support for comparing deterministic baselines with model-backed
  configurations.

## What the System Checks

The checker works with a curated requirement catalogue stored in
`backend/data/gdpr_requirements.csv`. Each row describes one GDPR transparency requirement using a
stable code, article reference, category, title, requirement text, applicability note, expected
evidence, missing-information hints, and source basis.

The current project focuses on transparency requirements from:

- Article 12: transparent information, communication, and modalities for exercising data subject
  rights.
- Article 13: information to provide when personal data is collected from the data subject.
- Article 14: information to provide when personal data has not been obtained from the data subject.

Each checked requirement receives one of these verdicts:

- `supported`: the retrieved evidence explicitly supports the requirement.
- `partially_supported`: the notice covers part of the requirement but leaves relevant information
  missing or incomplete.
- `not_supported`: the retrieved evidence does not support the requirement.
- `unclear`: the evidence is ambiguous, too vague, contradictory, or insufficient to judge.

## Main Features

- Privacy notice ingestion from pasted text, UTF-8 `.txt` files, and PDF uploads.
- Paragraph normalization with stable paragraph identifiers.
- Configurable paragraph-based chunking with chunk size and overlap controls.
- GDPR requirement loading and validation from CSV.
- Local semantic retrieval using sentence-transformer embeddings by default.
- Local LLM judging through Ollama.
- Strict structured judgment output with citations, explanations, confidence values, and missing
  information.
- Citation validation against retrieved evidence chunks.
- Background analysis runs with `queued`, `running`, `completed`, and `failed` statuses.
- Persistent storage of documents, chunks, retrieval results, judgments, citations, raw LLM output,
  and run metadata in PostgreSQL.
- React/Vite frontend for submitting notices, selecting requirements, configuring retrieval, polling
  background runs, reviewing history, and exporting reports.
- Markdown report export and browser print/save-to-PDF support from the frontend.
- Backend tests and an evaluation runner for deterministic and configured model-based experiments.

## Architecture

The project is split into a FastAPI backend, a React frontend, local model services, and PostgreSQL.

```text
Reviewer
  -> React frontend
  -> FastAPI API
  -> PostgreSQL database
  -> local embedding model
  -> local Ollama LLM
```

The analysis pipeline is retrieval-augmented:

```text
Privacy notice input
  -> text extraction and normalization
  -> paragraph ID assignment
  -> evidence chunk creation
  -> GDPR requirement selection
  -> semantic top-k retrieval
  -> local LLM judgment
  -> JSON and citation validation
  -> stored judgments and citations
  -> report aggregation
```

The backend stores enough metadata to make a completed run inspectable later: selected requirement
codes, top-k setting, embedding model, LLM model, prompt version, timestamps, retrieval scores,
citations, and raw LLM output.

## Project Structure

```text
backend/   FastAPI API, domain services, schemas, database models, tests, GDPR data
frontend/  React/Vite TypeScript UI and report export helpers
docs/      Thesis design artefacts, generated figures, and presentation material
scripts/   Diagram generation utilities used for thesis artefacts
```

Important backend areas:

```text
backend/app/api/routes/        HTTP route definitions
backend/app/core/config.py     Environment-backed application settings
backend/app/db/models.py       SQLAlchemy persistence model
backend/app/schemas/           Pydantic request and response schemas
backend/app/services/          Document, chunking, retrieval, judging, and report logic
backend/data/                  GDPR requirement catalogue and evaluation data
backend/scripts/               Evaluation entry points
backend/tests/                 Backend test suite
```

## Technology Stack

- Backend: FastAPI, SQLAlchemy, PostgreSQL, Pydantic, pypdf.
- Retrieval: sentence-transformers by default, with a deterministic hashing baseline for evaluation.
- LLM judging: Ollama with `gemma2:2b` as the default configured local model.
- Frontend: React, TypeScript, Vite.
- Tooling: uv, pytest, Ruff, Docker Compose, npm.

## Prerequisites

- Python 3.13 or newer.
- uv for Python dependency management.
- Node.js 22.12 or newer.
- npm.
- Docker and Docker Compose for the local PostgreSQL database.
- Ollama for local LLM judging.

The first sentence-transformer run may download the configured embedding model. For offline use,
download/cache the model once, then set
`COMPLIANCE_CHECKER_SENTENCE_TRANSFORMER_LOCAL_FILES_ONLY=true`.

## Backend Setup

Start the local PostgreSQL database:

```bash
cd backend
docker compose up -d postgres
```

Run the FastAPI backend:

```bash
cd backend
uv run uvicorn app.main:app --reload
```

The API is served under:

```text
http://localhost:8000/api/v1
```

Health check:

```bash
curl http://localhost:8000/api/v1/health
```

## Local Model Setup

For local LLM judging, start Ollama and pull the configured default model:

```bash
ollama serve
ollama pull gemma2:2b
```

Semantic retrieval uses a local sentence-transformer model by default:

```bash
COMPLIANCE_CHECKER_EMBEDDING_BACKEND=sentence_transformers
COMPLIANCE_CHECKER_SENTENCE_TRANSFORMER_MODEL=sentence-transformers/all-MiniLM-L6-v2
```

Relevant backend environment variables are read with the `COMPLIANCE_CHECKER_` prefix:

```text
COMPLIANCE_CHECKER_DATABASE_URL
COMPLIANCE_CHECKER_OLLAMA_BASE_URL
COMPLIANCE_CHECKER_OLLAMA_MODEL
COMPLIANCE_CHECKER_OLLAMA_TIMEOUT_SECONDS
COMPLIANCE_CHECKER_EMBEDDING_BACKEND
COMPLIANCE_CHECKER_SENTENCE_TRANSFORMER_MODEL
COMPLIANCE_CHECKER_SENTENCE_TRANSFORMER_LOCAL_FILES_ONLY
COMPLIANCE_CHECKER_CORS_ORIGINS
```

Create `backend/.env` from `backend/.env.example` when local overrides are needed.

## Frontend Setup

Install dependencies:

```bash
cd frontend
npm install
```

Start the Vite dev server:

```bash
npm run dev
```

The frontend expects the backend at `http://localhost:8000/api/v1` by default. To change this,
create `frontend/.env` from `frontend/.env.example` and set:

```text
VITE_API_BASE_URL=http://localhost:8000/api/v1
```

## Typical Review Workflow

1. Start PostgreSQL, the FastAPI backend, Ollama, and the Vite frontend.
2. Paste a privacy notice or upload a PDF/TXT notice in the frontend.
3. Select the GDPR requirements to check.
4. Configure chunk size, chunk overlap, and retrieval top-k.
5. Start the analysis run.
6. The backend stores the evidence document, creates chunks, queues a background run, retrieves
   evidence for each requirement, asks the local LLM for judgments, validates citations, and stores
   results.
7. The frontend polls the run until it is `completed` or `failed`.
8. Review the report summary, gaps, evidence coverage, per-requirement judgments, cited chunks, and
   missing information.
9. Export the report as Markdown or print/save it as PDF from the browser.

## API Overview

Requirement catalogue:

```bash
curl http://localhost:8000/api/v1/requirements
curl http://localhost:8000/api/v1/requirements/A13-11
```

Create an evidence document from pasted text:

```bash
curl -X POST http://localhost:8000/api/v1/evidence-documents \
  -H "Content-Type: application/json" \
  -d '{"title": "Example Privacy Notice", "text": "Controller\n\nExampleCo GmbH..."}'
```

Upload a TXT or PDF evidence document:

```bash
curl -X POST http://localhost:8000/api/v1/evidence-documents/upload \
  -F "file=@privacy-notice.pdf"
```

List and inspect evidence documents:

```bash
curl http://localhost:8000/api/v1/evidence-documents
curl http://localhost:8000/api/v1/evidence-documents/{evidence_document_id}
```

Create and list evidence chunks:

```bash
curl -X POST http://localhost:8000/api/v1/evidence-documents/{evidence_document_id}/chunks \
  -H "Content-Type: application/json" \
  -d '{"chunk_size": 2, "overlap": 1}'
curl http://localhost:8000/api/v1/evidence-documents/{evidence_document_id}/chunks
```

Run retrieval directly:

```bash
curl http://localhost:8000/api/v1/evidence-documents/{evidence_document_id}/retrieval/A13-11
curl -X POST http://localhost:8000/api/v1/evidence-documents/{evidence_document_id}/retrieval \
  -H "Content-Type: application/json" \
  -d '{"requirement_codes": ["A13-01", "A13-02"], "top_k": 5}'
```

Run a direct judgment for one requirement:

```bash
curl -X POST http://localhost:8000/api/v1/evidence-documents/{evidence_document_id}/judgments/A13-11 \
  -H "Content-Type: application/json" \
  -d '{"top_k": 3}'
```

Create and poll a background analysis run:

```bash
curl -X POST http://localhost:8000/api/v1/analysis-runs \
  -H "Content-Type: application/json" \
  -d '{"evidence_document_id": "{evidence_document_id}", "requirement_codes": ["A13-11"], "top_k": 3}'
curl http://localhost:8000/api/v1/analysis-runs
curl http://localhost:8000/api/v1/analysis-runs/{analysis_run_id}
curl http://localhost:8000/api/v1/analysis-runs/{analysis_run_id}/results
curl http://localhost:8000/api/v1/analysis-runs/{analysis_run_id}/report
```

Analysis runs execute in the background. `POST /analysis-runs` returns a queued run immediately;
poll `GET /analysis-runs/{analysis_run_id}` until the status is `completed` or `failed`. Results and
reports are only available after completion.

## Report Contents

The report API and frontend export include:

- Analysis run ID and evidence document ID.
- Run status and timestamps.
- Requirement count.
- Verdict summary.
- Coverage percentage.
- Gap count and missing-information items.
- Evidence coverage per requirement.
- Full stored judgments.
- Cited chunks and paragraph IDs.
- Embedding model, LLM model, and prompt version.

## Evaluation

The project includes an evaluation runner under `backend/scripts/run_evaluation.py`.

Run the fast deterministic baseline:

```bash
cd backend
uv run python scripts/run_evaluation.py
```

The default evaluation uses deterministic hashing embeddings and a heuristic judge so it can run
quickly without local model services. To evaluate the configured sentence-transformer embeddings and
Ollama judge:

```bash
cd backend
uv run python scripts/run_evaluation.py --embedding configured --judge ollama
```

Evaluation data is stored under:

```text
backend/data/evaluation/
```

## Development Checks

Run backend tests:

```bash
cd backend
uv run pytest
```

Run backend linting:

```bash
cd backend
uv run ruff check .
```

Build the frontend:

```bash
cd frontend
npm run build
```

## Data and Privacy Notes

The prototype is designed for local deployment. By default:

- Privacy notice text is stored in the local PostgreSQL database.
- Embeddings are generated locally.
- LLM judgments are performed through the configured local Ollama endpoint.
- Reports are generated locally.
- No external model API is required for the main workflow.

If a different embedding backend, LLM backend, or external service is added later, it should be made
explicit in configuration and recorded in run metadata.

## Limitations

- The checker is an academic prototype and is not a legal compliance certification tool.
- Judgment quality depends on the selected embedding model, chunking settings, retrieved evidence,
  and local LLM behavior.
- Retrieval can miss relevant passages when the notice uses unusual wording or when context is split
  across chunks.
- PDF extraction quality depends on the structure of the uploaded PDF.
- Article 12 transparency requirements can require qualitative interpretation that may not be fully
  captured by retrieved text alone.
- The system intentionally favors traceability and inspectability over production-scale throughput.

## Thesis Artefacts

The `docs/` directory contains system specification material, design artefacts, generated diagrams,
and presentation outputs used during thesis work. Diagram generation utilities live in `scripts/`.
