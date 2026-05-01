# Implementation Backlog

## Milestone 1: Backend Foundation

| ID | Task | Acceptance Criteria |
|---|---|---|
| BE-001 | Create FastAPI app structure. | `/health` returns status and version. |
| BE-002 | Add configuration module. | Environment variables are loaded through a typed settings object. |
| BE-003 | Add database connection. | Application can create a session and run a simple query. |
| BE-004 | Add base test setup. | `pytest` can run at least one backend test. |

## Milestone 2: Requirement Catalogue

| ID | Task | Acceptance Criteria |
|---|---|---|
| REQ-001 | Implement CSV loader for `data/gdpr_requirements.csv`. | Loader returns typed requirement objects. |
| REQ-002 | Validate required columns. | Missing column causes a clear validation error. |
| REQ-003 | Validate unique requirement codes. | Duplicate codes are rejected. |
| REQ-004 | Expose requirement list API. | `GET /requirements` returns all active requirements. |

## Milestone 3: Document Ingestion

| ID | Task | Acceptance Criteria |
|---|---|---|
| DOC-001 | Support pasted text submission. | `POST /documents` stores normalized text. |
| DOC-002 | Support `.txt` upload. | Uploaded text file is normalized and stored. |
| DOC-003 | Support PDF extraction. | PDF text is extracted into paragraphs where possible. |
| DOC-004 | Assign paragraph IDs. | Each paragraph has a stable ID shown in results. |

## Milestone 4: Chunking and Retrieval

| ID | Task | Acceptance Criteria |
|---|---|---|
| RET-001 | Implement paragraph-based chunker. | Chunks preserve paragraph IDs and section titles. |
| RET-002 | Integrate embedding model. | Requirements and chunks can be embedded locally. |
| RET-003 | Implement vector similarity search. | Top-k chunks are returned with similarity scores. |
| RET-004 | Store retrieval trace. | Retrieved chunk IDs, ranks, and scores are stored per requirement. |

## Milestone 5: Local LLM Judge

| ID | Task | Acceptance Criteria |
|---|---|---|
| LLM-001 | Implement Ollama client. | Backend can call configured local model. |
| LLM-002 | Add versioned judge prompt. | Prompt version is stored with each run. |
| LLM-003 | Validate JSON output. | Invalid JSON triggers retry or unclear result. |
| LLM-004 | Validate citations. | Citations outside retrieved chunk IDs are rejected. |
| LLM-005 | Store raw LLM output. | Raw response is available for audit/debugging. |

## Milestone 6: Reporting

| ID | Task | Acceptance Criteria |
|---|---|---|
| REP-001 | Aggregate verdicts. | Summary counts are generated overall and per article. |
| REP-002 | Generate Markdown report. | Report includes verdicts, citations, missing info, and metadata. |
| REP-003 | Generate HTML report. | HTML report is readable without the app running. |
| REP-004 | Add report API. | Report can be generated and downloaded through API. |

## Milestone 7: Frontend

| ID | Task | Acceptance Criteria |
|---|---|---|
| FE-001 | Create React/Vite frontend. | App loads and calls `/health`. |
| FE-002 | Build upload view. | User can submit pasted text or upload file. |
| FE-003 | Build run configuration view. | User can select top-k, model, and requirement set. |
| FE-004 | Build progress view. | User can see run status and errors. |
| FE-005 | Build results dashboard. | User can filter by article, category, and verdict. |
| FE-006 | Build evidence viewer. | User can inspect citations and original paragraphs. |
| FE-007 | Build export controls. | User can generate Markdown or HTML report. |

## Milestone 8: Evaluation

| ID | Task | Acceptance Criteria |
|---|---|---|
| EVAL-001 | Define annotation format. | Manual labels can store verdict and evidence paragraph IDs. |
| EVAL-002 | Add sample notices. | 3-5 public notices are included or referenced. |
| EVAL-003 | Implement metrics script. | Script calculates verdict accuracy and evidence accuracy. |
| EVAL-004 | Implement ablation runner. | Chunk size and top-k comparisons can be executed. |
| EVAL-005 | Export evaluation tables. | Results are ready for thesis tables. |

