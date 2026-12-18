import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it } from "vitest";

import { AppShell } from "./AppShell";

describe("AppShell and CommandPalette", () => {
  it("renders sidebar navigation and opens Command Palette on Ctrl+K", () => {
    render(
      <MemoryRouter initialEntries={["/"]}>
        <Routes>
          <Route element={<AppShell />}>
            <Route path="/" element={<div>Dashboard Workspace</div>} />
            <Route path="/memory" element={<div>Memory Workspace</div>} />
          </Route>
        </Routes>
      </MemoryRouter>,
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
});
