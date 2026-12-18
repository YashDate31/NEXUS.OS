import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import App from "./App";

describe("App shell bootstrap", () => {
  it("renders the NEXUS.OS shell and Command Center route", () => {
    render(<App />);
    expect(screen.getByText("NEXUS.OS")).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { level: 1, name: "Command Center" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { level: 2, name: "Command Center" }),
    ).toBeInTheDocument();
  });
});
