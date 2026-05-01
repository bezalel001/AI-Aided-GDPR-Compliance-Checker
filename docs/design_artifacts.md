# Design Artifacts

## 1. Use Case Diagram

```mermaid
flowchart LR
    Officer["Privacy Officer"]
    Reviewer["Legal Reviewer"]
    Researcher["Researcher / Evaluator"]
    Maintainer["Developer / Maintainer"]

    subgraph System["AI-Aided GDPR Transparency Checker"]
        UC1["Submit privacy notice"]
        UC2["Configure analysis run"]
        UC3["Run GDPR transparency check"]
        UC4["Review requirement verdicts"]
        UC5["Inspect cited evidence"]
        UC6["Export explainable report"]
        UC7["Manage requirement catalogue"]
        UC8["Run evaluation experiment"]
        UC9["Inspect run metadata"]
        UC10["Configure local models"]
    end

    Officer --> UC1
    Officer --> UC2
    Officer --> UC3
    Officer --> UC4
    Officer --> UC5
    Officer --> UC6

    Reviewer --> UC4
    Reviewer --> UC5
    Reviewer --> UC9

    Researcher --> UC8
    Researcher --> UC9

    Maintainer --> UC7
    Maintainer --> UC10
```

## 2. Use Case Specifications

### UC-001 Submit Privacy Notice

| Field | Description |
|---|---|
| Primary actor | Privacy Officer |
| Goal | Provide a privacy notice for analysis. |
| Preconditions | Backend is running; supported input type is available. |
| Main flow | User pastes text or uploads a file; backend extracts text; system assigns document ID. |
| Alternative flow | PDF extraction fails; user receives a readable error and can paste corrected text. |
| Postconditions | Document text is normalized and available for chunking. |

### UC-002 Configure Analysis Run

| Field | Description |
|---|---|
| Primary actor | Privacy Officer |
| Goal | Select analysis parameters before running the checker. |
| Preconditions | A document exists; requirement catalogue is valid. |
| Main flow | User selects requirement set, embedding model, LLM model, chunking strategy, and top-k value. |
| Postconditions | Analysis run configuration is stored. |

### UC-003 Run GDPR Transparency Check

| Field | Description |
|---|---|
| Primary actor | Privacy Officer |
| Goal | Produce evidence-based judgments for GDPR transparency requirements. |
| Preconditions | Document and run configuration exist. |
| Main flow | System chunks text, retrieves candidate evidence, judges each requirement, validates outputs, and stores results. |
| Alternative flow | LLM output is malformed; system retries once and marks unresolved output as unclear/error. |
| Postconditions | Per-requirement verdicts are available. |

### UC-004 Review Requirement Verdicts

| Field | Description |
|---|---|
| Primary actor | Privacy Officer |
| Supporting actor | Legal Reviewer |
| Goal | Inspect whether requirements are supported, partially supported, not supported, or unclear. |
| Preconditions | Analysis run has completed. |
| Main flow | User filters results by article, category, and verdict; user opens requirement details. |
| Postconditions | User identifies compliance evidence and remediation gaps. |

### UC-005 Inspect Cited Evidence

| Field | Description |
|---|---|
| Primary actor | Legal Reviewer |
| Goal | Verify that cited passages actually support a verdict. |
| Preconditions | Judgment includes citations or retrieved evidence. |
| Main flow | User opens cited chunks and paragraph IDs; system shows exact text and retrieval score. |
| Postconditions | User can accept, challenge, or manually review the verdict. |

### UC-006 Export Explainable Report

| Field | Description |
|---|---|
| Primary actor | Privacy Officer |
| Goal | Produce a portable report for audit or remediation. |
| Preconditions | Analysis run has completed. |
| Main flow | User exports Markdown or HTML; system includes summary, verdicts, evidence, missing info, and metadata. |
| Postconditions | Report file is available locally. |

### UC-007 Manage Requirement Catalogue

| Field | Description |
|---|---|
| Primary actor | Developer / Maintainer |
| Goal | Maintain the GDPR requirement dataset. |
| Preconditions | Maintainer has repository access. |
| Main flow | Maintainer edits CSV, validates schema, and records catalogue version. |
| Postconditions | Requirement catalogue is available to the backend. |

### UC-008 Run Evaluation Experiment

| Field | Description |
|---|---|
| Primary actor | Researcher / Evaluator |
| Goal | Compare system outputs against manually annotated notices. |
| Preconditions | Evaluation dataset and annotations exist. |
| Main flow | Researcher runs analysis over test notices; metrics script calculates verdict and evidence accuracy. |
| Postconditions | Evaluation tables and ablation results are produced. |

## 3. Domain Model

```mermaid
classDiagram
    class Document {
        +uuid id
        +string filename
        +string source_type
        +string raw_text
        +datetime created_at
    }

    class EvidenceChunk {
        +uuid id
        +uuid document_id
        +string chunk_code
        +string section_title
        +int start_paragraph
        +int end_paragraph
        +string text
    }

    class Requirement {
        +string code
        +string article_ref
        +string category
        +string title
        +string text
        +string applicability
        +string expected_evidence
        +string missing_info_hints
        +string source_basis
    }

    class AnalysisRun {
        +uuid id
        +uuid document_id
        +string requirement_version
        +string embedding_model
        +string llm_model
        +int top_k
        +string status
        +datetime started_at
        +datetime completed_at
    }

    class RetrievalResult {
        +uuid id
        +uuid run_id
        +string requirement_code
        +uuid chunk_id
        +float similarity_score
        +int rank
    }

    class Judgment {
        +uuid id
        +uuid run_id
        +string requirement_code
        +string verdict
        +float confidence
        +string explanation
        +string missing_info
        +string raw_llm_output
    }

    class Citation {
        +uuid id
        +uuid judgment_id
        +uuid chunk_id
        +string quoted_excerpt
    }

    class Report {
        +uuid id
        +uuid run_id
        +string format
        +string path
        +datetime created_at
    }

    Document "1" --> "*" EvidenceChunk
    Document "1" --> "*" AnalysisRun
    AnalysisRun "1" --> "*" RetrievalResult
    AnalysisRun "1" --> "*" Judgment
    Requirement "1" --> "*" RetrievalResult
    Requirement "1" --> "*" Judgment
    EvidenceChunk "1" --> "*" RetrievalResult
    Judgment "1" --> "*" Citation
    EvidenceChunk "1" --> "*" Citation
    AnalysisRun "1" --> "*" Report
```

## 4. Sequence Diagram: Analysis Run

```mermaid
sequenceDiagram
    actor User
    participant UI as React Frontend
    participant API as FastAPI Backend
    participant Ingestion as Ingestion Service
    participant Retriever as Retrieval Service
    participant LLM as Local LLM Judge
    participant DB as Database
    participant Report as Report Service

    User->>UI: Submit privacy notice
    UI->>API: POST /documents
    API->>Ingestion: Extract and normalize text
    Ingestion->>DB: Store document and chunks
    API-->>UI: Document ID

    User->>UI: Start analysis
    UI->>API: POST /analysis-runs
    API->>DB: Create run
    API->>Retriever: Retrieve top-k chunks per requirement
    Retriever->>DB: Store retrieval results
    API->>LLM: Judge requirement with retrieved chunks
    LLM-->>API: Strict JSON judgment
    API->>DB: Store validated judgment and citations
    API->>Report: Generate report
    Report->>DB: Store report metadata
    API-->>UI: Run completed
    UI->>API: GET /analysis-runs/{id}/results
    API-->>UI: Verdicts, evidence, missing info
```

## 5. Activity Diagram

```mermaid
flowchart TD
    Start([Start]) --> Submit["Submit privacy notice"]
    Submit --> Extract{"Input type"}
    Extract -->|Text| Normalize["Normalize text"]
    Extract -->|PDF| PdfExtract["Extract PDF text"]
    PdfExtract --> Normalize
    Normalize --> Chunk["Create evidence chunks"]
    Chunk --> LoadReq["Load requirement catalogue"]
    LoadReq --> ForEach["For each requirement"]
    ForEach --> Retrieve["Retrieve candidate evidence"]
    Retrieve --> Judge["Judge with local LLM"]
    Judge --> Validate{"Valid JSON and citations?"}
    Validate -->|Yes| Store["Store judgment"]
    Validate -->|No| Retry["Retry once"]
    Retry --> Validate2{"Valid after retry?"}
    Validate2 -->|Yes| Store
    Validate2 -->|No| Unclear["Mark unclear / processing issue"]
    Unclear --> Store
    Store --> More{"More requirements?"}
    More -->|Yes| ForEach
    More -->|No| Aggregate["Aggregate verdicts"]
    Aggregate --> Generate["Generate report"]
    Generate --> End([End])
```

## 6. Deployment Diagram

```mermaid
flowchart TB
    subgraph Host["Local developer or reviewer machine"]
        subgraph Docker["Docker Compose network"]
            FE["frontend container\nReact static app / Vite"]
            BE["backend container\nFastAPI + uv"]
            DB[("database container\nPostgreSQL / pgvector")]
            OLLAMA["ollama container\nlocal LLM runtime"]
        end

        Models["Local model cache\nLLM + embedding models"]
        Files["Local file storage\nuploads + reports"]
    end

    Browser["Browser"] --> FE
    FE --> BE
    BE --> DB
    BE --> OLLAMA
    BE --> Models
    BE --> Files
```

## 7. API Design

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Check backend status. |
| `POST` | `/documents` | Upload or submit a privacy notice. |
| `GET` | `/documents/{document_id}` | Retrieve document metadata and normalized text. |
| `GET` | `/documents/{document_id}/chunks` | Retrieve evidence chunks for inspection. |
| `GET` | `/requirements` | List GDPR requirements from the active catalogue. |
| `GET` | `/requirements/{code}` | Retrieve one requirement. |
| `POST` | `/analysis-runs` | Start an analysis run. |
| `GET` | `/analysis-runs/{run_id}` | Retrieve run status and metadata. |
| `GET` | `/analysis-runs/{run_id}/results` | Retrieve verdicts, citations, and missing information. |
| `GET` | `/analysis-runs/{run_id}/retrieval` | Retrieve retrieval trace for debugging and evaluation. |
| `POST` | `/analysis-runs/{run_id}/reports` | Generate an HTML or Markdown report. |
| `GET` | `/analysis-runs/{run_id}/reports/{report_id}` | Download a generated report. |

## 8. Frontend Views

| View | Purpose |
|---|---|
| Upload view | Submit privacy notice text or upload a document. |
| Run configuration view | Select requirement set, model, top-k, and chunking strategy. |
| Progress view | Show run status, current phase, and errors. |
| Results dashboard | Show verdict counts, filters, and requirement list. |
| Requirement detail view | Show requirement text, citations, explanation, missing info, and retrieval trace. |
| Report export view | Generate and download HTML/Markdown reports. |

## 9. Traceability Model

```mermaid
flowchart LR
    Source["Legal source\nGDPR / EDPB"] --> Req["Requirement row\ncode + article_ref"]
    Req --> Query["Retrieval query\nrequirement text + expected evidence"]
    Query --> Chunk["Evidence chunk\nparagraph IDs + section"]
    Chunk --> Judgment["Judgment\nverdict + confidence"]
    Judgment --> Citation["Citation\nchunk ID + excerpt"]
    Judgment --> Missing["Missing information\nremediation hints"]
    Judgment --> Report["Explainable report"]
```

## 10. Error Handling Design

| Failure | System Response |
|---|---|
| Invalid requirement CSV | Block analysis and report validation errors. |
| Unsupported file type | Return user-facing validation error. |
| PDF extraction failure | Ask for pasted text or corrected text input. |
| Embedding model unavailable | Mark run as failed with model configuration error. |
| Ollama unavailable | Mark run as failed with local LLM connection error. |
| Malformed LLM JSON | Retry once, then mark requirement as unclear or processing error. |
| Invalid citation IDs | Reject citation and force unclear verdict unless corrected by retry. |

## 11. Design Rationale

- Requirement decomposition is used because GDPR Articles 12-14 contain multiple atomic and conditional duties.
- Retrieval is used to reduce the evidence search space before LLM judging.
- Local LLM inference supports confidentiality and reproducibility.
- Strict JSON and citation validation reduce hallucinated or unsupported outputs.
- The report emphasizes evidence mapping rather than a global compliance claim.

