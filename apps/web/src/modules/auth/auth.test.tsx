import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { LoginPage } from "./LoginPage";
import { ProtectedRoute } from "./ProtectedRoute";
import { useAuthStore } from "@/core/stores/authStore";

describe("Auth pages and route guard", () => {
  beforeEach(() => {
    useAuthStore.getState().clearSession();
    vi.restoreAllMocks();
  });

  it("redirects unauthenticated user to /login and signs in cleanly", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          access_token: "acc-123",
          refresh_token: "ref-123",
          token_type: "bearer",
          expires_in: 900,
          user: {
            id: "u1",
            email: "alice@nexus.os",
            username: "alice",
            display_name: "Alice",
            bio: null,
            timezone: "UTC",
            role: "user",
            created_at: "2026-12-18T00:00:00Z",
          },
        }),
        { status: 200 },
      ),
    );

    render(
      <MemoryRouter initialEntries={["/"]}>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route element={<ProtectedRoute />}>
            <Route path="/" element={<div>Protected Command Center</div>} />
          </Route>
        </Routes>
      </MemoryRouter>,
    );

    expect(screen.getByText(/Sign In to Workspace/i)).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Email or Username"), {
      target: { value: "alice" },
    });
    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "Password123!" },
    });
    fireEvent.click(screen.getByRole("button", { name: /Authenticate/i }));

    await waitFor(() => {
      expect(screen.getByText("Protected Command Center")).toBeInTheDocument();
    });
  });
});
