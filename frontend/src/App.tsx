import { Link, Route, Routes, useLocation } from "react-router-dom";

import UploadPage from "./pages/UploadPage";
import AnalysesPage from "./pages/AnalysesPage";
import ReportPage from "./pages/ReportPage";

function NavLink({ to, children }: { to: string; children: React.ReactNode }) {
  const { pathname } = useLocation();
  const active = to === "/" ? pathname === "/" : pathname.startsWith(to);
  return (
    <Link
      to={to}
      className={`hover:underline transition-opacity ${active ? "font-semibold opacity-100" : "opacity-75"}`}
    >
      {children}
    </Link>
  );
}

export default function App() {
  return (
    <div className="min-h-full flex flex-col">
      <header className="bg-brand text-white shadow">
        <div className="max-w-5xl mx-auto px-4 py-4 flex items-center justify-between">
          <Link to="/" className="text-xl font-semibold">
            FIAP Secure Systems
          </Link>
          <nav className="flex gap-4 text-sm">
            <NavLink to="/">Enviar diagrama</NavLink>
            <NavLink to="/analyses">Minhas analises</NavLink>
          </nav>
        </div>
      </header>
      <main className="flex-1 max-w-5xl w-full mx-auto px-4 py-8">
        <Routes>
          <Route path="/" element={<UploadPage />} />
          <Route path="/analyses" element={<AnalysesPage />} />
          <Route path="/analyses/:id" element={<ReportPage />} />
        </Routes>
      </main>
      <footer className="border-t bg-white text-slate-500 text-sm">
        <div className="max-w-5xl mx-auto px-4 py-3">
          MVP Hackathon SOAT + IADT - Analise automatica de diagramas com IA.
        </div>
      </footer>
    </div>
  );
}
