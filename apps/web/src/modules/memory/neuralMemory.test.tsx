import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { NeuralMemoryPage } from "./NeuralMemoryPage";
import { useAuthStore } from "@/core/stores/authStore";

describe("NeuralMemoryPage", () => {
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

  it("renders notes, related notes, and Knowledge Graph view", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/memory/graph")) {
        return new Response(
          JSON.stringify({
            nodes: [
              { id: "note:n1", node_type: "note", label: "Vector Architecture", category: "ai" },
              { id: "tag:t1", node_type: "tag", label: "#pgvector", category: "tag" },
            ],
            edges: [
              { source: "note:n1", target: "tag:t1", relation: "tagged_with", weight: 1 },
            ],
          }),
          { status: 200 },
        );
      }
      if (url.includes("/related")) {
        return new Response(JSON.stringify([]), { status: 200 });
      }
      return new Response(
        JSON.stringify([
          {
            id: "n1",
            title: "Vector Architecture",
            content: "pgvector cosine search",
            category: "ai",
            is_pinned: false,
            tags: [{ id: "t1", name: "pgvector", color: "#A855F7" }],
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
          <NeuralMemoryPage />
        </MemoryRouter>
      </QueryClientProvider>,
    );

    await waitFor(() => {
      expect(screen.getByLabelText("Title")).toHaveValue("Vector Architecture");
    });

    fireEvent.click(screen.getByRole("tab", { name: "Knowledge Graph" }));
    await waitFor(() => {
      expect(
        screen.getByRole("img", { name: "Neural Memory Knowledge Graph" }),
      ).toBeInTheDocument();
    });
  });
});
