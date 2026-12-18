import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it } from "vitest";

import App from "./App";
import { useAuthStore } from "@/core/stores/authStore";

describe("App shell bootstrap", () => {
  beforeEach(() => {
    useAuthStore.getState().clearSession();
  });

  it("redirects unauthenticated root visit to Login page", () => {
    render(<App />);
    expect(
      screen.getByRole("heading", { name: /Sign In to Workspace/i }),
    ).toBeInTheDocument();
  });

  it("renders authenticated NEXUS.OS shell and Command Center", () => {
    useAuthStore.setState({
      accessToken: "valid-token",
      refreshToken: "valid-refresh",
      user: {
        id: "u1",
        email: "alice@nexus.os",
        username: "alice",
        display_name: "Alice Vance",
        bio: null,
        timezone: "UTC",
        role: "user",
        created_at: "2026-12-18T00:00:00Z",
      },
    });
    window.history.pushState({}, "", "/");
    render(<App />);
    expect(screen.getByText("NEXUS.OS")).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { level: 1, name: "Command Center" }),
    ).toBeInTheDocument();
    expect(screen.getByText("@alice")).toBeInTheDocument();
  });
});
