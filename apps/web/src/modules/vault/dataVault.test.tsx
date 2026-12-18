import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { DataVaultPage } from "./DataVaultPage";
import { useAuthStore } from "@/core/stores/authStore";

describe("DataVaultPage", () => {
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

  it("renders uploaded documents, preview text, and AI Q&A citations", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith("/vault/documents")) {
        return new Response(
          JSON.stringify([
            {
              id: "d1",
              filename: "abc.md",
              original_filename: "nexus-spec.md",
              mime_type: "text/markdown",
              size_bytes: 120,
              folder: "specs",
              status: "indexed",
              extracted_metadata: { word_count: 18 },
              error_message: null,
              created_at: "2026-12-18T00:00:00Z",
              updated_at: "2026-12-18T00:00:00Z",
            },
          ]),
          { status: 200 },
        );
      }
      if (url.endsWith("/vault/documents/d1/ask")) {
        return new Response(
          JSON.stringify({
            answer: "NEXUS uses pgvector HNSW.",
            citations: [
              {
                document_id: "d1",
                title: "nexus-spec.md (chunk 1)",
                excerpt: "pgvector HNSW",
                score: 0.91,
              },
            ],
          }),
          { status: 200 },
        );
      }
      return new Response(
        JSON.stringify({
          document: {
            id: "d1",
            filename: "abc.md",
            original_filename: "nexus-spec.md",
            mime_type: "text/markdown",
            size_bytes: 120,
            folder: "specs",
            status: "indexed",
            extracted_metadata: {},
            error_message: null,
            created_at: "2026-12-18T00:00:00Z",
            updated_at: "2026-12-18T00:00:00Z",
          },
          chunks: [{ id: "c1", chunk_index: 0, content: "pgvector HNSW", token_count: 2 }],
          preview_text: "pgvector HNSW",
        }),
        { status: 200 },
      );
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <DataVaultPage />
        </MemoryRouter>
      </QueryClientProvider>,
    );

    await waitFor(() => {
      expect(
        screen.getByRole("heading", { name: "nexus-spec.md" }),
      ).toBeInTheDocument();
      expect(screen.getByText("pgvector HNSW")).toBeInTheDocument();
    });

    fireEvent.change(
      screen.getByPlaceholderText(/Ask a question about this document/i),
      { target: { value: "What index is used?" } },
    );
    fireEvent.click(screen.getByRole("button", { name: "Ask AI" }));

    await waitFor(() => {
      expect(screen.getByText("NEXUS uses pgvector HNSW.")).toBeInTheDocument();
      expect(screen.getByText("nexus-spec.md (chunk 1)")).toBeInTheDocument();
    });
  });
});
