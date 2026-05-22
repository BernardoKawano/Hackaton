import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { api, type Analysis } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";

const POLL_MS = 3000;

export default function AnalysesPage() {
  const [items, setItems] = useState<Analysis[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    let intervalId: ReturnType<typeof setInterval> | null = null;

    async function load() {
      try {
        const page = await api.listAnalyses(50, 0);
        if (!active) return;
        setItems(page.items);
        setError(null);
        const allDone =
          page.items.length > 0 &&
          page.items.every((a) => a.status === "ANALISADO" || a.status === "ERRO");
        if (allDone && intervalId !== null) {
          clearInterval(intervalId);
          intervalId = null;
        }
      } catch (e: unknown) {
        if (active) setError(e instanceof Error ? e.message : "Falha ao carregar.");
      }
    }

    load();
    intervalId = setInterval(load, POLL_MS);
    return () => {
      active = false;
      if (intervalId !== null) clearInterval(intervalId);
    };
  }, []);

  return (
    <section>
      <h1 className="text-2xl font-semibold mb-4">Minhas analises</h1>

      {error && (
        <div className="mb-4 rounded bg-rose-100 text-rose-900 px-4 py-3 text-sm">{error}</div>
      )}

      {items === null ? (
        <p className="text-slate-500">Carregando...</p>
      ) : items.length === 0 ? (
        <p className="text-slate-500">Nenhuma analise ainda. Envie um diagrama na pagina inicial.</p>
      ) : (
        <div className="bg-white rounded shadow border border-slate-200 overflow-hidden">
          <table className="min-w-full text-sm">
            <thead className="bg-slate-100 text-slate-600">
              <tr>
                <th className="text-left px-4 py-2">Arquivo</th>
                <th className="text-left px-4 py-2">Status</th>
                <th className="text-left px-4 py-2">Enviado em</th>
                <th className="text-right px-4 py-2">Acoes</th>
              </tr>
            </thead>
            <tbody>
              {items.map((a) => (
                <tr key={a.id} className="border-t border-slate-100">
                  <td className="px-4 py-2">{a.filename}</td>
                  <td className="px-4 py-2">
                    <StatusBadge status={a.status} />
                  </td>
                  <td className="px-4 py-2 text-slate-600">
                    {new Date(a.created_at).toLocaleString()}
                  </td>
                  <td className="px-4 py-2 text-right">
                    <Link
                      to={`/analyses/${a.id}`}
                      className="text-brand font-medium hover:underline"
                    >
                      Ver detalhe
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
