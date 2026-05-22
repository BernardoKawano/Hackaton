import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { SeverityBadge } from "../components/SeverityBadge";

describe("SeverityBadge", () => {
  it("mostra o texto da severidade em maiusculas", () => {
    render(<SeverityBadge value="CRITICA" />);
    expect(screen.getByText("CRITICA")).toBeInTheDocument();
  });
});
