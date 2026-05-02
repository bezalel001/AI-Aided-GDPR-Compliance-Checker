import { FormEvent, useEffect, useState } from "react";
import {
  createAnalysisRun,
  createEvidenceChunks,
  createEvidenceDocument,
  fetchAnalysisReport,
  fetchRequirements,
} from "./api";
import type { AnalysisReport, Requirement } from "./types";

const defaultNotice = `Controller

ExampleCo GmbH is the controller. Contact us at privacy@example.com.

Purposes

We process account data to provide the service and respond to support requests.

Retention

We keep account records for 24 months.

Rights

You can request access, correction, deletion, restriction, portability, and object to processing.`;

const defaultRequirementCodes = ["A13-01", "A13-02", "A13-11"];

function App() {
  const [requirements, setRequirements] = useState<Requirement[]>([]);
  const [selectedCodes, setSelectedCodes] = useState<string[]>(defaultRequirementCodes);
  const [title, setTitle] = useState("ExampleCo Privacy Notice");
  const [noticeText, setNoticeText] = useState(defaultNotice);
  const [chunkSize, setChunkSize] = useState(2);
  const [overlap, setOverlap] = useState(1);
  const [topK, setTopK] = useState(5);
  const [report, setReport] = useState<AnalysisReport | null>(null);
  const [isRunning, setIsRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState("Ready to check a notice.");

  useEffect(() => {
    fetchRequirements()
      .then((items) => setRequirements(items))
      .catch((caught: Error) => setError(caught.message));
  }, []);

  async function handleRunAnalysis(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setReport(null);
    setIsRunning(true);

    try {
      setStatusMessage("Saving evidence document...");
      const document = await createEvidenceDocument({ title, text: noticeText });

      setStatusMessage("Creating evidence chunks...");
      await createEvidenceChunks(document.id, { chunk_size: chunkSize, overlap });

      setStatusMessage("Running retrieval and local LLM judging...");
      const run = await createAnalysisRun({
        evidence_document_id: document.id,
        requirement_codes: selectedCodes,
        top_k: topK,
      });

      setStatusMessage("Loading stored report...");
      const storedReport = await fetchAnalysisReport(run.id);
      setReport(storedReport);
      setStatusMessage(`Completed analysis run ${run.id}.`);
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
              <p>Paste a privacy notice or product policy text.</p>
            </div>
          </div>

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

          <button disabled={isRunning || selectedCodes.length === 0} type="submit">
            {isRunning ? "Running local analysis..." : "Run Analysis"}
          </button>
        </section>
      </form>

      {report ? <ReportView report={report} /> : null}
    </main>
  );
}

function ReportView({ report }: { report: AnalysisReport }) {
  return (
    <section className="report">
      <div className="report-header">
        <div>
          <p className="eyebrow">Stored Report</p>
          <h2>{report.coverage_percent}% weighted coverage</h2>
        </div>
        <div className="model-chip">
          {report.llm_model} · {report.prompt_version}
        </div>
      </div>

      <div className="summary-grid">
        <Metric label="Supported" value={report.verdict_summary.supported} tone="green" />
        <Metric label="Partial" value={report.verdict_summary.partially_supported} tone="amber" />
        <Metric label="Not supported" value={report.verdict_summary.not_supported} tone="red" />
        <Metric label="Unclear" value={report.verdict_summary.unclear} tone="blue" />
      </div>

      <div className="report-columns">
        <section className="panel">
          <h3>Gap List</h3>
          {report.gaps.length === 0 ? (
            <p className="muted">No gaps found in this run.</p>
          ) : (
            report.gaps.map((gap) => (
              <article className="gap-item" key={gap.requirement_code}>
                <strong>
                  {gap.requirement_code} · {gap.requirement_title}
                </strong>
                <span>{gap.verdict.replace("_", " ")}</span>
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
          <h3>Judgments and Citations</h3>
          {report.judgments.map((judgment) => (
            <article className="judgment-card" key={judgment.requirement_code}>
              <div>
                <strong>
                  {judgment.requirement_code} · {judgment.requirement_title}
                </strong>
                <span className={`verdict verdict-${judgment.verdict}`}>
                  {judgment.verdict.replace("_", " ")}
                </span>
              </div>
              <p>{judgment.explanation}</p>
              {judgment.citations.map((citation) => (
                <blockquote key={citation.chunk_id}>
                  <strong>{citation.chunk_id}</strong> {citation.text}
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
