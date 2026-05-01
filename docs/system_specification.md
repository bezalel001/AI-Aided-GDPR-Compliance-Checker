# System Specification

## 1. Purpose

The AI-Aided GDPR Transparency Checker is a local-first fullstack application for checking whether a privacy notice contains evidence for GDPR transparency requirements under Articles 12, 13, and 14.

The system does not certify legal compliance. It produces explainable evidence mappings: each requirement is checked against retrieved notice passages, and each verdict includes citations, a short explanation, missing information, and run metadata.

## 2. Scope

### 2.1 In Scope

- Privacy notice ingestion from pasted text, text files, and PDF files.
- Requirement catalogue for GDPR Articles 12-14.
- Requirement-to-evidence retrieval using local embeddings.
- Local LLM judging through Ollama or an equivalent local inference backend.
- Structured verdicts: `supported`, `partially_supported`, `not_supported`, and `unclear`.
- Evidence citations using section, paragraph, and chunk identifiers.
- Explainable HTML and Markdown reports.
- Reproducible run metadata, including model names, prompt version, chunking settings, and retrieval settings.
- Evaluation support using manually annotated notices.

### 2.2 Out of Scope

- Binding legal advice or formal compliance certification.
- Fully automated remediation without human review.
- Production user management and enterprise permissions.
- Real-time policy crawling.
- Multi-jurisdiction compliance beyond GDPR transparency requirements.

## 3. Stakeholders and Actors

| Actor | Description | Main Interest |
|---|---|---|
| Privacy Officer | Reviews privacy notices and remediates transparency gaps. | Fast, explainable gap identification. |
| Legal Reviewer | Validates whether mapped evidence is legally sufficient. | Traceability and conservative verdicts. |
| Developer / Maintainer | Configures models, prompts, and deployment. | Reproducible local execution. |
| Researcher / Evaluator | Runs experiments and compares configurations. | Metrics, annotations, and ablations. |
| Local LLM Runtime | Provides local text judging capability. | Controlled inference endpoint. |
| Embedding Model | Encodes requirements and evidence chunks. | Semantic retrieval support. |

## 4. System Context

```mermaid
flowchart LR
    Officer["Privacy Officer"] --> App["GDPR Transparency Checker"]
    Reviewer["Legal Reviewer"] --> App
    Researcher["Researcher / Evaluator"] --> App
    App --> Ollama["Local LLM Runtime"]
    App --> Embedder["Local Embedding Model"]
    App --> DB[("Application Database")]
    App --> Reports["HTML / Markdown Reports"]
```

## 5. Functional Requirements

| ID | Requirement | Priority |
|---|---|---|
| FR-001 | The system shall allow a user to submit privacy notice text directly. | Must |
| FR-002 | The system shall allow a user to upload `.txt` privacy notices. | Must |
| FR-003 | The system shall support PDF-to-text extraction for privacy notices. | Should |
| FR-004 | The system shall normalize submitted notices into sections and paragraphs. | Must |
| FR-005 | The system shall assign stable paragraph identifiers to extracted notice text. | Must |
| FR-006 | The system shall split privacy notices into evidence chunks with metadata. | Must |
| FR-007 | The system shall load GDPR transparency requirements from `data/gdpr_requirements.csv`. | Must |
| FR-008 | The system shall validate the requirement catalogue before analysis. | Must |
| FR-009 | The system shall generate embeddings for requirement text and evidence chunks. | Must |
| FR-010 | The system shall retrieve the top-k most relevant evidence chunks for each requirement. | Must |
| FR-011 | The system shall store retrieval scores and retrieved chunk identifiers. | Must |
| FR-012 | The system shall send only retrieved evidence and the selected requirement to the LLM judge. | Must |
| FR-013 | The system shall require the LLM judge to return strict JSON. | Must |
| FR-014 | The system shall validate LLM output against a judgment schema. | Must |
| FR-015 | The system shall reject citations that do not refer to retrieved evidence chunk IDs. | Must |
| FR-016 | The system shall classify each requirement as supported, partially supported, not supported, or unclear. | Must |
| FR-017 | The system shall include cited evidence for supported and partially supported verdicts. | Must |
| FR-018 | The system shall include missing information for partial, not supported, and unclear verdicts. | Must |
| FR-019 | The system shall aggregate verdicts by article and overall status. | Must |
| FR-020 | The system shall generate an explainable report with citations and missing information. | Must |
| FR-021 | The system shall expose analysis results through a React frontend. | Must |
| FR-022 | The system shall allow filtering results by article, verdict, and requirement category. | Should |
| FR-023 | The system shall show run metadata, including model names, prompt version, and parameters. | Must |
| FR-024 | The system shall support exporting results as Markdown and HTML. | Should |
| FR-025 | The system shall support evaluation runs against manually annotated notices. | Should |

## 6. Non-Functional Requirements

| ID | Requirement | Priority |
|---|---|---|
| NFR-001 | The system shall run locally through Docker Compose. | Must |
| NFR-002 | Privacy notice content shall not be sent to external APIs by default. | Must |
| NFR-003 | Analysis runs shall be reproducible by storing configuration and model metadata. | Must |
| NFR-004 | The system shall prefer conservative `unclear` verdicts when evidence is insufficient. | Must |
| NFR-005 | The system shall keep raw LLM output for audit/debugging. | Should |
| NFR-006 | The backend shall validate API inputs using typed schemas. | Must |
| NFR-007 | The frontend shall display errors without exposing stack traces to the user. | Must |
| NFR-008 | The report shall be readable without access to the running application. | Should |
| NFR-009 | The system shall support replacing the embedding model without changing the analysis workflow. | Should |
| NFR-010 | The system shall support replacing the local LLM backend without changing stored result semantics. | Should |

## 7. Requirement Catalogue Specification

The authoritative GDPR transparency requirement catalogue is stored at:

```text
data/gdpr_requirements.csv
```

Required columns:

| Column | Purpose |
|---|---|
| `code` | Stable requirement identifier, e.g. `A13-06`. |
| `article_ref` | GDPR article reference, e.g. `Art13(1)(c)`. |
| `category` | Functional grouping, e.g. `Legal basis`. |
| `title` | Short human-readable requirement title. |
| `text` | Checkable requirement statement. |
| `applicability` | Applicability condition used by the checker. |
| `expected_evidence` | Description of evidence that can support the requirement. |
| `missing_info_hints` | Remediation checklist hint when evidence is absent or incomplete. |
| `source_basis` | Legal or guidance source basis. |

The current catalogue contains 50 requirements:

| Article | Count |
|---|---:|
| Article 12 | 10 |
| Article 13 | 19 |
| Article 14 | 21 |

## 8. Judgment Output Schema

Each requirement judgment shall follow this logical schema:

```json
{
  "requirement_code": "A13-06",
  "verdict": "supported",
  "confidence": 0.82,
  "evidence_chunk_ids": ["chunk-0007", "chunk-0008"],
  "explanation": "The cited passages link each processing purpose to a legal basis.",
  "missing_info": [],
  "limitations": "Only the retrieved evidence was considered."
}
```

Allowed verdict values:

| Verdict | Meaning |
|---|---|
| `supported` | Retrieved evidence explicitly satisfies the requirement. |
| `partially_supported` | Retrieved evidence covers part of the requirement but leaves material information missing. |
| `not_supported` | Retrieved evidence does not contain support for the requirement. |
| `unclear` | Evidence is ambiguous, contradictory, too vague, or insufficient to judge. |

## 9. Core Processing Pipeline

```mermaid
flowchart TD
    Input["Privacy notice input"] --> Normalize["Normalize text"]
    Normalize --> Paragraphs["Assign sections and paragraph IDs"]
    Paragraphs --> Chunks["Create evidence chunks"]
    Requirements["Load GDPR requirement catalogue"] --> Retrieval
    Chunks --> Retrieval["Retrieve top-k evidence chunks"]
    Retrieval --> Judge["Local LLM judge"]
    Judge --> Validate["Validate JSON and citations"]
    Validate --> Aggregate["Aggregate verdicts"]
    Aggregate --> Report["Generate explainable report"]
```

## 10. Data Retention and Confidentiality

The prototype is designed for local deployment. By default:

- privacy notice text remains on the local machine or local Docker network;
- embeddings are generated locally;
- LLM judging is performed locally;
- reports are generated locally;
- no external model API is required for the main workflow.

If external services are later added, they must be explicit configuration options and must be reflected in run metadata.

## 11. Assumptions

- The submitted privacy notice is available in a language supported by the selected embedding and LLM models.
- PDF extraction quality is sufficient for paragraph-level citation, or the user can correct extracted text.
- The local LLM can follow strict JSON instructions reliably enough with validation and retry logic.
- The requirement catalogue is versioned and reviewed before evaluation.

## 12. Constraints

- The system is an academic prototype, so robustness and traceability are prioritized over throughput.
- Article 12 presentation checks are partly qualitative and require conservative interpretation.
- Retrieval may miss relevant evidence if the notice uses unusual wording or if chunking splits context poorly.
- The LLM judge is limited to the retrieved evidence and should not infer facts from outside knowledge.

