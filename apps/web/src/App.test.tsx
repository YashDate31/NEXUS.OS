import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import App from "./App";

describe("App bootstrap", () => {
  it("renders the NEXUS.OS boot identity", () => {
    render(<App />);
    expect(screen.getByText(/NEXUS\.OS \/\/ SYSTEM BOOT/i)).toBeInTheDocument();
    expect(
      screen.getByText(/Think\. Connect\. Automate\. Evolve\./i),
    ).toBeInTheDocument();
  });
});
