import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { AutomationStudioPage } from "./AutomationStudioPage";
import { useAuthStore } from "@/core/stores/authStore";

describe("AutomationStudioPage", () => {
  beforeEach(() => {
    useAuthStore.setState({
      accessToken: "token",
      refreshToken: "refresh",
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
    });
    vi.restoreAllMocks();
  });

  it("renders visual workflow nodes and execution run logs", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith("/automation/node-types")) {
        return new Response(
          JSON.stringify([
            {
              node_type: "trigger.manual",
              label: "Manual Trigger",
              category: "trigger",
              description: "Manual",
              config_schema: {},
            },
          ]),
          { status: 200 },
        );
      }
      if (url.endsWith("/runs")) {
        return new Response(
          JSON.stringify([
            {
              id: "r1",
              workflow_id: "w1",
              status: "completed",
              trigger_source: "manual",
              started_at: "2026-12-18T00:00:00Z",
              finished_at: "2026-12-18T00:00:01Z",
              error_message: null,
              context: {},
              created_at: "2026-12-18T00:00:00Z",
              logs: [
                {
                  id: "l1",
                  run_id: "r1",
                  node_id: "trig_1",
                  node_type: "trigger.manual",
                  status: "completed",
                  input_data: {},
                  output_data: {},
                  error_message: null,
                  duration_ms: 2,
                  created_at: "2026-12-18T00:00:00Z",
                },
              ],
            },
          ]),
          { status: 200 },
        );
      }
      return new Response(
        JSON.stringify([
          {
            id: "w1",
            name: "Daily AI Briefing",
            description: null,
            trigger_type: "manual",
            schedule_cron: null,
            is_active: true,
            nodes: [
              { id: "trig_1", type: "trigger.manual", config: {} },
              { id: "ai_1", type: "ai.prompt", config: { prompt: "hi" } },
            ],
            edges: [{ source: "trig_1", target: "ai_1" }],
            created_at: "2026-12-18T00:00:00Z",
            updated_at: "2026-12-18T00:00:00Z",
          },
        ]),
        { status: 200 },
      );
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <AutomationStudioPage />
        </MemoryRouter>
      </QueryClientProvider>,
    );

    await waitFor(() => {
      expect(screen.getByDisplayValue("Daily AI Briefing")).toBeInTheDocument();
      expect(screen.getByText("ID: trig_1")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("tab", { name: "Execution History" }));
    await waitFor(() => {
      expect(screen.getByText("trig_1 (trigger.manual)")).toBeInTheDocument();
    });
  });
});
