import { useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { api, type Analysis, type Report } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";
import { SeverityBadge } from "../components/SeverityBadge";

const POLL_MS = 3000;

export default function ReportPage() {
  const { id } = useParams<{ id: string }>();
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [report, setReport] = useState<Report | null>(null);
  const [error, setError] = useState<string | null>(null);
  const reportRef = useRef<Report | null>(null);
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    if (!id) return;
    let active = true;

    async function tick() {
      try {
        const a = await api.getAnalysis(id!);
        if (!active) return;
        setAnalysis(a);
        setError(null);

        if (a.status === "ANALISADO") {
          if (!reportRef.current) {
            try {
              const r = await api.getReport(id!);
              if (active) {
                reportRef.current = r;
                setReport(r);
              }
            } catch {
              // relatorio pode estar em transito; tenta na proxima iteracao
            }
          }
          if (reportRef.current && intervalRef.current !== null) {
            clearInterval(intervalRef.current);
            intervalRef.current = null;
          }
        } else if (a.status === "ERRO") {
          if (intervalRef.current !== null) {
            clearInterval(intervalRef.current);
            intervalRef.current = null;
          }
        }
      } catch (e: unknown) {
        if (active) setError(e instanceof Error ? e.message : "Erro ao consultar.");
      }
    }

    tick();
    intervalRef.current = setInterval(tick, POLL_MS);
    return () => {
      active = false;
      if (intervalRef.current !== null) {
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
    };
  }, [id]);

  if (!id) return null;

  return (
    <section>
      <header className="mb-6">
        <Link
          to="/analyses"
          className="inline-flex items-center gap-1 text-sm text-brand hover:underline mb-3"
        >
          ← Voltar para lista
        </Link>
        <h1 className="text-2xl font-semibold mb-1">Detalhe da analise</h1>
        <p className="text-sm text-slate-500 break-all">id: {id}</p>
      </header>

      {error && (
        <div className="mb-4 rounded bg-rose-100 text-rose-900 px-4 py-3 text-sm">{error}</div>
      )}

      {analysis === null ? (
        <p className="text-slate-500">Carregando...</p>
      ) : (
        <div className="bg-white rounded shadow border border-slate-200 p-4 mb-6 flex items-center justify-between">
          <div>
            <p className="font-medium">{analysis.filename}</p>
            <p className="text-sm text-slate-500">
              Tipo: {analysis.content_type} —{" "}
              {analysis.size_bytes >= 1024 * 1024
                ? `${(analysis.size_bytes / (1024 * 1024)).toFixed(2)} MB`
                : `${(analysis.size_bytes / 1024).toFixed(1)} KB`}
            </p>
          </div>
          <StatusBadge status={analysis.status} />
        </div>
      )}

      {analysis?.status === "ERRO" && (
        <div className="rounded bg-rose-100 text-rose-900 px-4 py-3">
          A analise falhou: {analysis.error || "erro desconhecido"}
        </div>
      )}

      {analysis !== null &&
        analysis.status !== "ANALISADO" &&
        analysis.status !== "ERRO" && (
          <div className="rounded bg-amber-50 text-amber-900 px-4 py-3 text-sm">
            Diagrama em processamento. Esta tela atualiza automaticamente a cada 3 segundos.
          </div>
        )}

      {analysis?.status === "ANALISADO" && !report && (
        <div className="rounded bg-blue-50 text-blue-900 px-4 py-3 text-sm">
          Analise concluida. Aguardando relatorio...
        </div>
      )}

      {report && (
        <div className="space-y-8">
          <section>
            <h2 className="text-lg font-semibold mb-2">Resumo</h2>
            <p className="text-slate-700 leading-relaxed whitespace-pre-line">{report.summary}</p>
          </section>

          <section>
            <h2 className="text-lg font-semibold mb-3">
              Componentes identificados ({report.components.length})
            </h2>
            <div className="grid sm:grid-cols-2 gap-3">
              {report.components.map((c, i) => (
                <div
                  key={`${c.name}-${i}`}
                  className="bg-white border border-slate-200 rounded p-3 shadow-sm"
                >
                  <p className="font-medium">{c.name}</p>
                  <p className="text-xs text-slate-500 uppercase tracking-wide">{c.type}</p>
                  {c.description && (
                    <p className="text-sm text-slate-600 mt-1">{c.description}</p>
                  )}
                </div>
              ))}
            </div>
          </section>

          <section>
            <h2 className="text-lg font-semibold mb-3">
              Riscos arquiteturais ({report.risks.length})
            </h2>
            <div className="space-y-3">
              {report.risks.map((r, i) => (
                <div
                  key={`${r.title}-${i}`}
                  className="bg-white border border-slate-200 rounded p-4 shadow-sm"
                >
                  <div className="flex items-start justify-between gap-3 mb-1">
                    <p className="font-medium">{r.title}</p>
                    <SeverityBadge value={r.severity} />
                  </div>
                  <p className="text-sm text-slate-700">{r.description}</p>
                  {r.related_components.length > 0 && (
                    <p className="text-xs text-slate-500 mt-2">
                      Componentes: {r.related_components.join(", ")}
                    </p>
                  )}
                </div>
              ))}
            </div>
          </section>

          <section>
            <h2 className="text-lg font-semibold mb-3">
              Recomendacoes ({report.recommendations.length})
            </h2>
            <div className="space-y-3">
              {report.recommendations.map((r, i) => (
                <div
                  key={`${r.title}-${i}`}
                  className="bg-white border border-slate-200 rounded p-4 shadow-sm"
                >
                  <div className="flex items-start justify-between gap-3 mb-1">
                    <p className="font-medium">{r.title}</p>
                    <SeverityBadge value={r.priority} />
                  </div>
                  <p className="text-sm text-slate-700">{r.description}</p>
                </div>
              ))}
            </div>
          </section>
        </div>
      )}
    </section>
  );
}
