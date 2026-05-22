import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { StatusBadge } from "../components/StatusBadge";

describe("StatusBadge", () => {
  it("renderiza rotulo amigavel para cada status", () => {
    const { rerender } = render(<StatusBadge status="RECEBIDO" />);
    expect(screen.getByText("Recebido")).toBeInTheDocument();

    rerender(<StatusBadge status="EM_PROCESSAMENTO" />);
    expect(screen.getByText("Em processamento")).toBeInTheDocument();

    rerender(<StatusBadge status="ANALISADO" />);
    expect(screen.getByText("Analisado")).toBeInTheDocument();

    rerender(<StatusBadge status="ERRO" />);
    expect(screen.getByText("Erro")).toBeInTheDocument();
  });
});
