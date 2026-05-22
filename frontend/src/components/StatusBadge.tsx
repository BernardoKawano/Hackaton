import type { AnalysisStatus } from "../api/client";

const labels: Record<AnalysisStatus, string> = {
  RECEBIDO: "Recebido",
  EM_PROCESSAMENTO: "Em processamento",
  ANALISADO: "Analisado",
  ERRO: "Erro",
};

const colors: Record<AnalysisStatus, string> = {
  RECEBIDO: "bg-slate-200 text-slate-800",
  EM_PROCESSAMENTO: "bg-amber-200 text-amber-900",
  ANALISADO: "bg-emerald-200 text-emerald-900",
  ERRO: "bg-rose-200 text-rose-900",
};

export function StatusBadge({ status }: { status: AnalysisStatus }) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-xs font-medium ${colors[status]}`}
    >
      {status === "EM_PROCESSAMENTO" && (
        <span className="w-1.5 h-1.5 rounded-full bg-amber-600 animate-pulse" />
      )}
      {labels[status]}
    </span>
  );
}
