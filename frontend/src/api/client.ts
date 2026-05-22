/** Cliente HTTP fino para falar com o API Gateway. */

export const API_BASE_URL: string =
  (import.meta.env.VITE_API_BASE_URL as string | undefined) || "http://localhost:8000";

export type AnalysisStatus = "RECEBIDO" | "EM_PROCESSAMENTO" | "ANALISADO" | "ERRO";

export interface Analysis {
  id: string;
  status: AnalysisStatus;
  filename: string;
  content_type: string;
  size_bytes: number;
  created_at: string;
  updated_at: string;
  error?: string | null;
}

export interface Component {
  name: string;
  type: string;
  description?: string | null;
}

export type Severity = "BAIXA" | "MEDIA" | "ALTA" | "CRITICA";

export interface Risk {
  title: string;
  severity: Severity;
  description: string;
  related_components: string[];
}

export interface Recommendation {
  title: string;
  description: string;
  priority: Severity;
}

export interface Report {
  analysis_id: string;
  summary: string;
  components: Component[];
  risks: Risk[];
  recommendations: Recommendation[];
  generated_at: string;
}

export interface AnalysesPage {
  items: Analysis[];
  limit: number;
  offset: number;
  total: number;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE_URL}${path}`, init);
  const text = await res.text();
  let data: unknown = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { raw: text };
  }
  if (!res.ok) {
    const detail = (data as { detail?: { message?: string }; message?: string }) || {};
    const message = detail.detail?.message || detail.message || `Erro ${res.status}`;
    throw new Error(message);
  }
  return data as T;
}

export const api = {
  async upload(file: File): Promise<Analysis> {
    const fd = new FormData();
    fd.append("file", file);
    return request<Analysis>("/analyses", { method: "POST", body: fd });
  },
  listAnalyses(limit = 20, offset = 0): Promise<AnalysesPage> {
    return request<AnalysesPage>(`/analyses?limit=${limit}&offset=${offset}`);
  },
  getAnalysis(id: string): Promise<Analysis> {
    return request<Analysis>(`/analyses/${id}`);
  },
  getReport(id: string): Promise<Report> {
    return request<Report>(`/reports/${id}`);
  },
};
