import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { SettingsPage } from "./SettingsPage";
import { useAuthStore } from "@/core/stores/authStore";

describe("SettingsPage", () => {
  beforeEach(() => {
    useAuthStore.setState({
      accessToken: "token",
      refreshToken: "refresh",
      user: {
        id: "u1",
        email: "alice@nexus.os",
        username: "alice",
        display_name: "Alice Vance",
        bio: "Architect",
        timezone: "UTC",
        role: "user",
        created_at: "2026-12-18T00:00:00Z",
      },
    });
    vi.restoreAllMocks();
  });

  it("renders settings tabs and loads masked AI keys", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith("/users/me/settings")) {
        return new Response(
          JSON.stringify({
            default_provider: "mock",
            default_model: "nexus-mock-v1",
            system_prompt: null,
            configured_api_keys: { openai: "sk-t••••••7766" },
            theme_prefs: { accent_intensity: "balanced", glassmorphism: true },
            privacy_prefs: { ai_include_notes: true, ai_include_vault: true },
          }),
          { status: 200 },
        );
      }
      return new Response(JSON.stringify([]), { status: 200 });
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <SettingsPage />
      </QueryClientProvider>,
    );

    expect(screen.getByLabelText("Display Name")).toHaveValue("Alice Vance");
    fireEvent.click(screen.getByRole("tab", { name: "AI Providers" }));

    await waitFor(() => {
      expect(screen.getByText(/sk-t••••••7766/)).toBeInTheDocument();
    });
  });
});
