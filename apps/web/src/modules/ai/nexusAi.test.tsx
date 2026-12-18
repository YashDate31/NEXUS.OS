import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { NexusAiPage } from "./NexusAiPage";
import { useAuthStore } from "@/core/stores/authStore";

describe("NexusAiPage", () => {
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

  it("renders conversations, messages, code blocks, and pending tool confirmation", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith("/ai/providers")) {
        return new Response(JSON.stringify(["mock", "openai"]), { status: 200 });
      }
      if (url.endsWith("/ai/conversations")) {
        return new Response(
          JSON.stringify([
            {
              id: "c1",
              title: "Architecture Chat",
              provider: "mock",
              model: "nexus-mock-v1",
              system_prompt: null,
              is_pinned: false,
              is_archived: false,
              created_at: "2026-12-18T00:00:00Z",
              updated_at: "2026-12-18T00:00:00Z",
            },
          ]),
          { status: 200 },
        );
      }
      return new Response(
        JSON.stringify([
          {
            id: "m1",
            conversation_id: "c1",
            role: "assistant",
            content: "Here is code:\n```python\nprint('ok')\n```",
            tool_calls: [
              {
                id: "call_1",
                name: "create_task",
                arguments: { title: "Test Task" },
                requires_confirmation: true,
                status: "pending_confirmation",
                result: {},
              },
            ],
            citations: [
              {
                source_type: "note",
                source_id: "n1",
                title: "Design Note",
                excerpt: "Excerpt",
                score: 0.9,
              },
            ],
            token_usage: {},
            created_at: "2026-12-18T00:00:00Z",
          },
        ]),
        { status: 200 },
      );
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <NexusAiPage />
        </MemoryRouter>
      </QueryClientProvider>,
    );

    await waitFor(() => {
      expect(
        screen.getByRole("heading", { name: "Architecture Chat" }),
      ).toBeInTheDocument();
      expect(screen.getByText("print('ok')")).toBeInTheDocument();
      expect(screen.getByText(/Approve & Execute/i)).toBeInTheDocument();
      expect(screen.getByText(/note: Design Note/i)).toBeInTheDocument();
    });
  });
});
