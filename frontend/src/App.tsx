import { ChangeEvent, FormEvent, useEffect, useState } from "react";
import {
  createAnalysisRun,
  createEvidenceChunks,
  createEvidenceDocument,
  fetchAnalysisRun,
  fetchAnalysisReport,
  fetchAnalysisRuns,
  fetchRequirements,
  uploadEvidenceDocument,
} from "./api";
import { buildReportMarkdown, downloadMarkdown, formatVerdict } from "./reportExport";
import type {
  AnalysisReport,
  AnalysisRun,
  AnalysisRunListItem,
  EvidenceDocument,
  Requirement,
} from "./types";

const defaultNotice = `Controller

ExampleCo GmbH is the controller. Contact us at privacy@example.com.

Purposes

We process account data to provide the service and respond to support requests.

Retention

We keep account records for 24 months.

Rights

You can request access, correction, deletion, restriction, portability, and object to processing.`;

const defaultRequirementCodes = ["A13-01", "A13-02", "A13-11"];
type InputMode = "paste" | "upload";

function App() {
  const [requirements, setRequirements] = useState<Requirement[]>([]);
  const [selectedCodes, setSelectedCodes] = useState<string[]>(defaultRequirementCodes);
  const [inputMode, setInputMode] = useState<InputMode>("paste");
  const [title, setTitle] = useState("ExampleCo Privacy Notice");
  const [noticeText, setNoticeText] = useState(defaultNotice);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [ingestedDocument, setIngestedDocument] = useState<EvidenceDocument | null>(null);
  const [chunkSize, setChunkSize] = useState(2);
  const [overlap, setOverlap] = useState(1);
  const [topK, setTopK] = useState(5);
  const [report, setReport] = useState<AnalysisReport | null>(null);
  const [history, setHistory] = useState<AnalysisRunListItem[]>([]);
  const [isRunning, setIsRunning] = useState(false);
  const [isLoadingHistory, setIsLoadingHistory] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState("Ready to check a notice.");

  useEffect(() => {
    fetchRequirements()
      .then((items) => setRequirements(items))
      .catch((caught: Error) => setError(caught.message));
    loadHistory();
  }, []);

  async function loadHistory() {
    setIsLoadingHistory(true);
    try {
      const runs = await fetchAnalysisRuns();
      setHistory(runs);
    } catch (caught) {
      const message = caught instanceof Error ? caught.message : "Could not load history";
      setError(message);
    } finally {
      setIsLoadingHistory(false);
    }
  }

  async function handleRunAnalysis(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setReport(null);
    setIngestedDocument(null);
    setIsRunning(true);

    try {
      setStatusMessage("Saving evidence document...");
      const document =
        inputMode === "upload"
          ? await createUploadedEvidenceDocument(selectedFile)
          : await createEvidenceDocument({ title, text: noticeText });
      setIngestedDocument(document);

      setStatusMessage("Creating evidence chunks...");
      await createEvidenceChunks(document.id, { chunk_size: chunkSize, overlap });

      setStatusMessage("Queueing background analysis...");
      const run = await createAnalysisRun({
        evidence_document_id: document.id,
        requirement_codes: selectedCodes,
        top_k: topK,
      });

      setStatusMessage("Analysis queued. Waiting for local processing...");
      const completedRun = await waitForAnalysisCompletion(run.id, (status) => {
        setStatusMessage(`Analysis ${status}. Waiting for completion...`);
      });
      if (completedRun.status === "failed") {
        throw new Error(completedRun.error_message ?? "Analysis failed.");
      }

      setStatusMessage("Loading stored report...");
      const storedReport = await fetchAnalysisReport(completedRun.id);
      setReport(storedReport);
      setStatusMessage(`Completed analysis run ${completedRun.id}.`);
      await loadHistory();
    } catch (caught) {
      const message = caught instanceof Error ? caught.message : "Unexpected error";
      setError(message);
      setStatusMessage("Analysis failed.");
    } finally {
      setIsRunning(false);
    }
  }

  function toggleRequirement(code: string) {
    setSelectedCodes((current) =>
      current.includes(code) ? current.filter((item) => item !== code) : [...current, code],
    );
  }

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    setSelectedFile(event.target.files?.[0] ?? null);
  }

  async function openHistoricalReport(runId: string) {
    setError(null);
    setStatusMessage("Loading stored historical report...");
    try {
      const run = await fetchAnalysisRun(runId);
      if (run.status !== "completed") {
        setStatusMessage(`Stored analysis is ${run.status}. Report is not ready yet.`);
        await loadHistory();
        return;
      }
      const storedReport = await fetchAnalysisReport(runId);
      setReport(storedReport);
      setStatusMessage(`Loaded stored analysis run ${runId}.`);
    } catch (caught) {
      const message = caught instanceof Error ? caught.message : "Could not load report";
      setError(message);
      setStatusMessage("Could not load stored report.");
    }
  }

  const canRun =
    selectedCodes.length > 0 &&
    !isRunning &&
    (inputMode === "upload" ? selectedFile !== null : noticeText.trim().length > 0);

  return (
    <main className="app-shell">
      <section className="hero">
        <div>
          <p className="eyebrow">Local GDPR Transparency Checker</p>
          <h1>Evidence-first AI compliance review</h1>
          <p className="hero-copy">
            Upload or paste a privacy notice, retrieve relevant evidence chunks, and store an
            auditable LLM judgment for GDPR Articles 12-14 transparency checks.
          </p>
        </div>
        <div className="status-card">
          <span className="status-label">Pipeline Status</span>
          <strong>{statusMessage}</strong>
        </div>
      </section>

      <form className="workspace" onSubmit={handleRunAnalysis}>
        <section className="panel input-panel">
          <div className="panel-heading">
            <span>1</span>
            <div>
              <h2>Evidence Document</h2>
              <p>Paste text or upload a PDF/TXT privacy notice.</p>
            </div>
          </div>

          <div className="mode-switch" role="tablist" aria-label="Evidence input mode">
            <button
              className={inputMode === "paste" ? "active" : ""}
              onClick={() => setInputMode("paste")}
              type="button"
            >
              Paste Text
            </button>
            <button
              className={inputMode === "upload" ? "active" : ""}
              onClick={() => setInputMode("upload")}
              type="button"
            >
              Upload PDF/TXT
            </button>
          </div>

          {inputMode === "paste" ? (
            <>
              <label>
                Document title
                <input value={title} onChange={(event) => setTitle(event.target.value)} required />
              </label>

              <label>
                Notice text
                <textarea
                  value={noticeText}
                  onChange={(event) => setNoticeText(event.target.value)}
                  rows={15}
                  required
                />
              </label>
            </>
          ) : (
            <div className="upload-dropzone">
              <label>
                Privacy notice file
                <input
                  accept=".pdf,.txt,application/pdf,text/plain"
                  type="file"
                  onChange={handleFileChange}
                />
              </label>
              <p>
                Supported formats: PDF and UTF-8 plain text. The backend extracts text and assigns
                stable paragraph IDs before chunking.
              </p>
              {selectedFile ? (
                <div className="file-chip">
                  <strong>{selectedFile.name}</strong>
                  <span>{formatFileSize(selectedFile.size)}</span>
                </div>
              ) : null}
            </div>
          )}

          {ingestedDocument ? <IngestionSummary document={ingestedDocument} /> : null}
        </section>

        <section className="panel controls-panel">
          <div className="panel-heading">
            <span>2</span>
            <div>
              <h2>Check Setup</h2>
              <p>Select requirements and retrieval settings.</p>
            </div>
          </div>

          <div className="number-grid">
            <label>
              Chunk size
              <input
                type="number"
                min="1"
                max="10"
                value={chunkSize}
                onChange={(event) => setChunkSize(Number(event.target.value))}
              />
            </label>
            <label>
              Overlap
              <input
                type="number"
                min="0"
                max="5"
                value={overlap}
                onChange={(event) => setOverlap(Number(event.target.value))}
              />
            </label>
            <label>
              Top K
              <input
                type="number"
                min="1"
                max="20"
                value={topK}
                onChange={(event) => setTopK(Number(event.target.value))}
              />
            </label>
          </div>

          <div className="requirement-list">
            {requirements.map((requirement) => (
              <label className="requirement-item" key={requirement.code}>
                <input
                  type="checkbox"
                  checked={selectedCodes.includes(requirement.code)}
                  onChange={() => toggleRequirement(requirement.code)}
                />
                <span>
                  <strong>{requirement.code}</strong>
                  {requirement.title}
                </span>
              </label>
            ))}
          </div>

          {error ? <div className="error-box">{error}</div> : null}

          <button disabled={!canRun} type="submit">
            {isRunning ? "Running local analysis..." : "Run Analysis"}
          </button>

          <HistoryPanel
            activeRunId={report?.analysis_run_id ?? null}
            history={history}
            isLoading={isLoadingHistory}
            onRefresh={loadHistory}
            onSelect={openHistoricalReport}
          />
        </section>
      </form>

      {report ? <ReportView report={report} /> : null}
    </main>
  );
}

async function waitForAnalysisCompletion(
  runId: string,
  onStatus: (status: string) => void,
): Promise<AnalysisRun> {
  const maxAttempts = 240;
  for (let attempt = 0; attempt < maxAttempts; attempt += 1) {
    const run = await fetchAnalysisRun(runId);
    if (run.status === "completed" || run.status === "failed") {
      return run;
    }
    onStatus(run.status);
    await delay(1500);
  }
  throw new Error("Analysis did not complete before the polling timeout.");
}

function delay(milliseconds: number): Promise<void> {
  return new Promise((resolve) => window.setTimeout(resolve, milliseconds));
}

function HistoryPanel({
  activeRunId,
  history,
  isLoading,
  onRefresh,
  onSelect,
}: {
  activeRunId: string | null;
  history: AnalysisRunListItem[];
  isLoading: boolean;
  onRefresh: () => void;
  onSelect: (runId: string) => void;
}) {
  return (
    <section className="history-panel">
      <div className="history-header">
        <div>
          <h3>Analysis History</h3>
          <p>Reopen stored reports without rerunning the LLM.</p>
        </div>
        <button disabled={isLoading} onClick={onRefresh} type="button">
          {isLoading ? "Refreshing..." : "Refresh"}
        </button>
      </div>

      {history.length === 0 ? (
        <p className="muted">No analysis runs stored yet.</p>
      ) : (
        <div className="history-list">
          {history.map((run) => (
            <button
              className={run.id === activeRunId ? "history-item active" : "history-item"}
              key={run.id}
              onClick={() => onSelect(run.id)}
              type="button"
            >
              <span>
                <strong>{run.evidence_document_title}</strong>
                <small>{formatDateTime(run.created_at)}</small>
              </span>
              <span>
                <em>{run.status}</em>
                <small>{run.requirement_codes.length} requirements</small>
              </span>
            </button>
          ))}
        </div>
      )}
    </section>
  );
}

async function createUploadedEvidenceDocument(file: File | null): Promise<EvidenceDocument> {
  if (!file) {
    throw new Error("Choose a PDF or text file before running the analysis.");
  }
  return uploadEvidenceDocument(file);
}

function IngestionSummary({ document }: { document: EvidenceDocument }) {
  return (
    <aside className="ingestion-summary">
      <span>Ingested document</span>
      <strong>{document.title}</strong>
      <dl>
        <div>
          <dt>Source</dt>
          <dd>{document.source_type.replace("_", " ")}</dd>
        </div>
        <div>
          <dt>Paragraphs</dt>
          <dd>{document.paragraph_count}</dd>
        </div>
        <div>
          <dt>Document ID</dt>
          <dd>{document.id}</dd>
        </div>
      </dl>
    </aside>
  );
}

function formatFileSize(bytes: number): string {
  if (bytes < 1024) {
    return `${bytes} B`;
  }
  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function formatDateTime(value: string): string {
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}

function ReportView({ report }: { report: AnalysisReport }) {
  const [copyStatus, setCopyStatus] = useState("Copy Markdown");
  const markdown = buildReportMarkdown(report);

  async function copyReport() {
    await navigator.clipboard.writeText(markdown);
    setCopyStatus("Copied");
    window.setTimeout(() => setCopyStatus("Copy Markdown"), 1600);
  }

  function downloadReport() {
    downloadMarkdown(`gdpr-analysis-${report.analysis_run_id}.md`, markdown);
  }

  return (
    <section className="report">
      <div className="report-header">
        <div>
          <p className="eyebrow">Stored Report</p>
          <h2>{report.coverage_percent}% weighted coverage</h2>
          <p>
            {report.requirement_count} requirements checked · {report.gap_count} gaps found · run
            created {formatDateTime(report.created_at)}
          </p>
        </div>
        <div className="report-actions">
          <button onClick={copyReport} type="button">
            {copyStatus}
          </button>
          <button onClick={downloadReport} type="button">
            Download Markdown
          </button>
          <button onClick={() => window.print()} type="button">
            Print / Save PDF
          </button>
        </div>
      </div>

      <div className="report-meta">
        <span>LLM: {report.llm_model}</span>
        <span>Embeddings: {report.embedding_model}</span>
        <span>Prompt: {report.prompt_version}</span>
        <span>Run ID: {report.analysis_run_id}</span>
      </div>

      <div className="summary-grid">
        <Metric label="Supported" value={report.verdict_summary.supported} tone="green" />
        <Metric label="Partial" value={report.verdict_summary.partially_supported} tone="amber" />
        <Metric label="Not supported" value={report.verdict_summary.not_supported} tone="red" />
        <Metric label="Unclear" value={report.verdict_summary.unclear} tone="blue" />
      </div>

      <section className="panel report-section">
        <div className="section-heading">
          <h3>Requirement Results</h3>
          <p>Each row is one GDPR transparency checkpoint judged against retrieved evidence.</p>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Requirement</th>
                <th>Article</th>
                <th>Verdict</th>
                <th>Confidence</th>
                <th>Citations</th>
              </tr>
            </thead>
            <tbody>
              {report.judgments.map((judgment) => (
                <tr key={judgment.requirement_code}>
                  <td>
                    <strong>{judgment.requirement_code}</strong>
                    <span>{judgment.requirement_title}</span>
                  </td>
                  <td>{judgment.article_ref}</td>
                  <td>
                    <span className={`verdict verdict-${judgment.verdict}`}>
                      {formatVerdict(judgment.verdict)}
                    </span>
                  </td>
                  <td>{Math.round(judgment.confidence * 100)}%</td>
                  <td>{judgment.citations.length}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <div className="report-columns">
        <section className="panel">
          <div className="section-heading">
            <h3>Gap Checklist</h3>
            <p>Items to fix or manually review before relying on the notice.</p>
          </div>
          {report.gaps.length === 0 ? (
            <p className="muted">No gaps found in this run.</p>
          ) : (
            report.gaps.map((gap) => (
              <article className="gap-item" key={gap.requirement_code}>
                <strong>
                  {gap.requirement_code} · {gap.requirement_title}
                </strong>
                <span>{formatVerdict(gap.verdict)}</span>
                <ul>
                  {gap.missing_info.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              </article>
            ))
          )}
        </section>

        <section className="panel">
          <div className="section-heading">
            <h3>Judgments and Citations</h3>
            <p>Explanations are grounded in the exact evidence chunks cited below.</p>
          </div>
          {report.judgments.map((judgment) => (
            <article className="judgment-card" key={judgment.requirement_code}>
              <div>
                <strong>
                  {judgment.requirement_code} · {judgment.requirement_title}
                </strong>
                <span className={`verdict verdict-${judgment.verdict}`}>
                  {formatVerdict(judgment.verdict)}
                </span>
              </div>
              <p>{judgment.explanation}</p>
              {judgment.missing_info.length > 0 ? (
                <ul className="missing-list">
                  {judgment.missing_info.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              ) : null}
              {judgment.citations.map((citation) => (
                <blockquote key={citation.chunk_id}>
                  <strong>
                    {citation.chunk_id} · paragraphs {citation.paragraph_ids.join(", ")}
                  </strong>
                  <span>{citation.text}</span>
                </blockquote>
              ))}
            </article>
          ))}
        </section>
      </div>
    </section>
  );
}

function Metric({
  label,
  value,
  tone,
}: {
  label: string;
  value: number;
  tone: "green" | "amber" | "red" | "blue";
}) {
  return (
    <div className={`metric metric-${tone}`}>
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

export default App;
