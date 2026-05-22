import type { Severity } from "../api/client";

const colors: Record<Severity, string> = {
  BAIXA: "bg-slate-200 text-slate-800",
  MEDIA: "bg-yellow-200 text-yellow-900",
  ALTA: "bg-orange-200 text-orange-900",
  CRITICA: "bg-red-200 text-red-900",
};

export function SeverityBadge({ value }: { value: Severity }) {
  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-bold uppercase tracking-wide ${colors[value]}`}
    >
      {value}
    </span>
  );
}
