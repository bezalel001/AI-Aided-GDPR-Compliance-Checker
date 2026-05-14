import type {
  AnalysisReport,
  AnalysisRun,
  AnalysisRunListItem,
  EvidenceDocument,
  Requirement,
} from "./types";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
    ...options,
  });

  if (!response.ok) {
    const message = await readErrorMessage(response);
    throw new Error(message);
  }

  return response.json() as Promise<T>;
}

async function readErrorMessage(response: Response): Promise<string> {
  try {
    const body = await response.json();
    return typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
  } catch {
    return `Request failed with status ${response.status}`;
  }
}

export async function fetchRequirements(): Promise<Requirement[]> {
  const body = await request<{ items: Requirement[]; count: number }>("/requirements");
  return body.items;
}

export async function createEvidenceDocument(payload: {
  title: string;
  text: string;
}): Promise<EvidenceDocument> {
  return request<EvidenceDocument>("/evidence-documents", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function uploadEvidenceDocument(file: File): Promise<EvidenceDocument> {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_BASE_URL}/evidence-documents/upload`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    const message = await readErrorMessage(response);
    throw new Error(message);
  }

  return response.json() as Promise<EvidenceDocument>;
}

export async function createEvidenceChunks(
  evidenceDocumentId: string,
  payload: { chunk_size: number; overlap: number },
): Promise<void> {
  await request(`/evidence-documents/${evidenceDocumentId}/chunks`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function createAnalysisRun(payload: {
  evidence_document_id: string;
  requirement_codes: string[];
  top_k: number;
}): Promise<AnalysisRun> {
  return request<AnalysisRun>("/analysis-runs", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function fetchAnalysisRuns(limit = 25): Promise<AnalysisRunListItem[]> {
  const body = await request<{ items: AnalysisRunListItem[]; count: number }>(
    `/analysis-runs?limit=${limit}`,
  );
  return body.items;
}

export async function fetchAnalysisRun(runId: string): Promise<AnalysisRun> {
  return request<AnalysisRun>(`/analysis-runs/${runId}`);
}

export async function fetchAnalysisReport(runId: string): Promise<AnalysisReport> {
  return request<AnalysisReport>(`/analysis-runs/${runId}/report`);
}
