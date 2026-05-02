export type Requirement = {
  code: string;
  article_ref: string;
  category: string;
  title: string;
  text: string;
  applicability: string;
  expected_evidence: string;
  missing_info_hints: string;
  source_basis: string;
};

export type EvidenceDocument = {
  id: string;
  title: string;
  source_type: string;
  filename: string | null;
  raw_text: string;
  paragraph_count: number;
  created_at: string;
};

export type AnalysisRun = {
  id: string;
  evidence_document_id: string;
  status: "running" | "completed" | "failed";
  requirement_codes: string[];
  top_k: number;
  embedding_model: string;
  llm_model: string;
  prompt_version: string;
  error_message: string | null;
  created_at: string;
  completed_at: string | null;
};

export type AnalysisRunListItem = AnalysisRun & {
  evidence_document_title: string;
};

export type VerdictSummary = {
  supported: number;
  partially_supported: number;
  not_supported: number;
  unclear: number;
};

export type JudgmentCitation = {
  chunk_id: string;
  evidence_chunk_id: string;
  paragraph_ids: string[];
  text: string;
};

export type StoredJudgment = {
  requirement_code: string;
  requirement_title: string;
  article_ref: string;
  verdict: string;
  explanation: string;
  missing_info: string[];
  confidence: number;
  model_name: string;
  prompt_version: string;
  citations: JudgmentCitation[];
};

export type ReportGapItem = {
  requirement_code: string;
  requirement_title: string;
  article_ref: string;
  verdict: string;
  missing_info: string[];
};

export type EvidenceCoverageItem = {
  requirement_code: string;
  requirement_title: string;
  article_ref: string;
  verdict: string;
  cited_chunk_count: number;
  retrieved_chunk_count: number;
};

export type AnalysisReport = {
  analysis_run_id: string;
  evidence_document_id: string;
  status: string;
  created_at: string;
  completed_at: string | null;
  requirement_count: number;
  verdict_summary: VerdictSummary;
  coverage_percent: number;
  gap_count: number;
  gaps: ReportGapItem[];
  evidence_coverage: EvidenceCoverageItem[];
  judgments: StoredJudgment[];
  embedding_model: string;
  llm_model: string;
  prompt_version: string;
};
