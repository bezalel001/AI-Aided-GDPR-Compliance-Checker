import type { AnalysisReport, StoredJudgment } from "./types";

export function buildReportMarkdown(report: AnalysisReport): string {
  const lines = [
    "# GDPR Transparency Analysis Report",
    "",
    `Analysis run: ${report.analysis_run_id}`,
    `Evidence document: ${report.evidence_document_id}`,
    `Status: ${report.status}`,
    `Created: ${formatExportDate(report.created_at)}`,
    `Completed: ${report.completed_at ? formatExportDate(report.completed_at) : "Not completed"}`,
    `LLM model: ${report.llm_model}`,
    `Embedding model: ${report.embedding_model}`,
    `Prompt version: ${report.prompt_version}`,
    "",
    "## Executive Summary",
    "",
    `Weighted coverage: ${report.coverage_percent}%`,
    `Requirements checked: ${report.requirement_count}`,
    `Gaps found: ${report.gap_count}`,
    "",
    "| Verdict | Count |",
    "| --- | ---: |",
    `| Supported | ${report.verdict_summary.supported} |`,
    `| Partially supported | ${report.verdict_summary.partially_supported} |`,
    `| Not supported | ${report.verdict_summary.not_supported} |`,
    `| Unclear | ${report.verdict_summary.unclear} |`,
    "",
    "## Requirement Results",
    "",
    "| Requirement | Article | Verdict | Confidence | Cited chunks |",
    "| --- | --- | --- | ---: | ---: |",
    ...report.judgments.map(
      (judgment) =>
        `| ${escapeTableCell(`${judgment.requirement_code} ${judgment.requirement_title}`)} | ${escapeTableCell(judgment.article_ref)} | ${formatVerdict(judgment.verdict)} | ${judgment.confidence.toFixed(2)} | ${judgment.citations.length} |`,
    ),
    "",
    "## Gap Checklist",
    "",
    report.gaps.length === 0
      ? "No gaps were identified in this analysis run."
      : report.gaps
          .map((gap) =>
            [
              `### ${gap.requirement_code} - ${gap.requirement_title}`,
              "",
              `Verdict: ${formatVerdict(gap.verdict)}`,
              "",
              ...gap.missing_info.map((item) => `- [ ] ${item}`),
            ].join("\n"),
          )
          .join("\n\n"),
    "",
    "## Detailed Judgments and Evidence",
    "",
    ...report.judgments.map(formatJudgmentMarkdown),
  ];

  return `${lines.join("\n").trim()}\n`;
}

export function downloadMarkdown(filename: string, markdown: string): void {
  const blob = new Blob([markdown], { type: "text/markdown;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  anchor.click();
  URL.revokeObjectURL(url);
}

function formatJudgmentMarkdown(judgment: StoredJudgment): string {
  const citationLines =
    judgment.citations.length === 0
      ? ["No cited evidence chunks."]
      : judgment.citations.flatMap((citation) => [
          `#### Evidence ${citation.chunk_id}`,
          "",
          `Paragraphs: ${citation.paragraph_ids.join(", ")}`,
          "",
          "> " + citation.text.replace(/\n/g, "\n> "),
          "",
        ]);

  return [
    `### ${judgment.requirement_code} - ${judgment.requirement_title}`,
    "",
    `Article: ${judgment.article_ref}`,
    `Verdict: ${formatVerdict(judgment.verdict)}`,
    `Confidence: ${judgment.confidence.toFixed(2)}`,
    "",
    judgment.explanation,
    "",
    "Missing information:",
    "",
    judgment.missing_info.length === 0
      ? "- None"
      : judgment.missing_info.map((item) => `- ${item}`).join("\n"),
    "",
    ...citationLines,
  ].join("\n");
}

export function formatVerdict(verdict: string): string {
  return verdict.replaceAll("_", " ");
}

function formatExportDate(value: string): string {
  return new Date(value).toISOString();
}

function escapeTableCell(value: string): string {
  return value.replaceAll("|", "\\|").replace(/\s+/g, " ").trim();
}
