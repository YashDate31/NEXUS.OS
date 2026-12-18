import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { CommandCenterPage } from "./CommandCenterPage";
import { useAuthStore } from "@/core/stores/authStore";

describe("CommandCenterPage", () => {
  beforeEach(() => {
    useAuthStore.setState({
      accessToken: "token",
      refreshToken: "refresh",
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
    vi.restoreAllMocks();
  });

  it("renders dashboard telemetry and readiness badges", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith("/dashboard")) {
        return new Response(
          JSON.stringify({
            stats: {
              tasks_total: 4,
              tasks_pending: 2,
              tasks_completed_7d: 2,
              active_projects: 1,
              notes_count: 5,
              documents_count: 3,
              conversations_count: 2,
              active_workflows: 1,
            },
            pending_tasks: [
              {
                id: "t1",
                title: "Ship Command Center",
                status: "todo",
                priority: "high",
                due_date: null,
                project_id: null,
              },
            ],
            recent_conversations: [],
            recent_documents: [],
            recent_activities: [
              {
                id: "a1",
                action: "auth.login",
                resource_type: "user",
                resource_id: "u1",
                summary: "User signed in",
                metadata_json: {},
                ip_address: "127.0.0.1",
                created_at: "2026-12-18T00:00:00Z",
              },
            ],
            system_status: {
              api_status: "ok",
              ai_provider: "mock",
              ai_model: "nexus-mock-v1",
            },
          }),
          { status: 200 },
        );
      }
      return new Response(
        JSON.stringify({
          status: "ready",
          postgres: "connected",
          redis: "connected",
          ai_default_provider: "mock",
          timestamp: "2026-12-18T00:00:00Z",
        }),
        { status: 200 },
      );
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <CommandCenterPage />
        </MemoryRouter>
      </QueryClientProvider>,
    );

    await waitFor(() => {
      expect(screen.getByText(/Welcome back, Alice Vance/i)).toBeInTheDocument();
      expect(screen.getByText("Ship Command Center")).toBeInTheDocument();
      expect(screen.getByText("POSTGRES: CONNECTED")).toBeInTheDocument();
    });
  });
});
