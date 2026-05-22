import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";

import { api } from "../api/client";

const ALLOWED = ["image/png", "image/jpeg", "image/jpg", "application/pdf"];
const MAX_MB = 10;

export default function UploadPage() {
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const inputRef = useRef<HTMLInputElement | null>(null);
  const navigate = useNavigate();

  function pickFile(f: File | null) {
    setError(null);
    if (!f) return;
    if (!ALLOWED.includes(f.type)) {
      setError("Tipo nao suportado. Envie PNG, JPG ou PDF.");
      return;
    }
    if (f.size > MAX_MB * 1024 * 1024) {
      setError(`Arquivo excede ${MAX_MB} MB.`);
      return;
    }
    setFile(f);
  }

  async function submit() {
    if (!file) return;
    setSubmitting(true);
    setError(null);
    try {
      const created = await api.upload(file);
      navigate(`/analyses/${created.id}`);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Falha ao enviar arquivo.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section>
      <h1 className="text-2xl font-semibold mb-2">Enviar diagrama de arquitetura</h1>
      <p className="text-slate-600 mb-6">
        Envie um arquivo PNG, JPG ou PDF (max. {MAX_MB} MB). A analise sera feita por uma IA
        e devolveremos um relatorio tecnico com componentes, riscos e recomendacoes.
      </p>

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragOver(false);
          pickFile(e.dataTransfer.files?.[0] || null);
        }}
        className={`border-2 border-dashed rounded-lg p-10 text-center transition-colors ${
          dragOver ? "border-brand bg-brand/5" : "border-slate-300 bg-white"
        }`}
        data-testid="dropzone"
      >
        <p className="text-slate-700 mb-3">
          Arraste e solte o arquivo aqui, ou
          <button
            type="button"
            onClick={() => inputRef.current?.click()}
            className="text-brand font-medium underline ml-1"
          >
            selecione do computador
          </button>
        </p>
        {file && (
          <p className="text-sm text-slate-600">
            Selecionado: <span className="font-medium">{file.name}</span> (
            {file.size >= 1024 * 1024
              ? `${(file.size / (1024 * 1024)).toFixed(2)} MB`
              : `${(file.size / 1024).toFixed(1)} KB`})
          </p>
        )}
        <input
          ref={inputRef}
          type="file"
          accept=".png,.jpg,.jpeg,.pdf,image/png,image/jpeg,application/pdf"
          className="hidden"
          onChange={(e) => pickFile(e.target.files?.[0] || null)}
          data-testid="file-input"
        />
      </div>

      {error && (
        <div className="mt-4 rounded bg-rose-100 text-rose-900 px-4 py-3 text-sm">{error}</div>
      )}

      <div className="mt-6 flex justify-end gap-3">
        <button
          type="button"
          disabled={!file}
          onClick={() => setFile(null)}
          className="px-4 py-2 rounded border border-slate-300 text-slate-700 disabled:opacity-50"
        >
          Limpar
        </button>
        <button
          type="button"
          disabled={!file || submitting}
          onClick={submit}
          className="px-4 py-2 rounded bg-brand text-white disabled:opacity-50"
        >
          {submitting ? "Enviando..." : "Analisar diagrama"}
        </button>
      </div>
    </section>
  );
}
