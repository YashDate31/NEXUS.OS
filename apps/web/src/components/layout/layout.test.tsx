import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { AppShell } from "./AppShell";

describe("AppShell and CommandPalette", () => {
  it("renders sidebar navigation and opens Command Palette on Ctrl+K", () => {
    const qc = new QueryClient();
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter initialEntries={["/"]}>
          <Routes>
            <Route element={<AppShell />}>
              <Route path="/" element={<div>Dashboard Workspace</div>} />
              <Route path="/memory" element={<div>Memory Workspace</div>} />
            </Route>
          </Routes>
        </MemoryRouter>
      </QueryClientProvider>,
    );

    expect(screen.getByText("Dashboard Workspace")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Neural Memory/i })).toBeInTheDocument();

    fireEvent.keyDown(window, { key: "k", ctrlKey: true });
    expect(
      screen.getByRole("dialog", { name: "Global Command Palette" }),
    ).toBeInTheDocument();

    const input = screen.getByPlaceholderText(/Type a command/i);
    fireEvent.change(input, { target: { value: "Neural Memory" } });
    fireEvent.keyDown(input, { key: "Enter" });

    expect(screen.getByText("Memory Workspace")).toBeInTheDocument();
  });

  it("opens inline Quick Task modal from Command Palette", () => {
    const qc = new QueryClient();
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter initialEntries={["/"]}>
          <Routes>
            <Route element={<AppShell />}>
              <Route path="/" element={<div>Dashboard Workspace</div>} />
            </Route>
          </Routes>
        </MemoryRouter>
      </QueryClientProvider>,
    );

    fireEvent.keyDown(window, { key: "k", ctrlKey: true });
    const input = screen.getByPlaceholderText(/Type a command/i);
    fireEvent.change(input, { target: { value: "Quick Create Task" } });
    fireEvent.keyDown(input, { key: "Enter" });

    expect(
      screen.getByRole("dialog", { name: "Quick Create Task" }),
    ).toBeInTheDocument();
  });
});
