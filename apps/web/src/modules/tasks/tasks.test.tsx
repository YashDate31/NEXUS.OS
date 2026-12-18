import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { TasksPage } from "./TasksPage";
import { useAuthStore } from "@/core/stores/authStore";

describe("TasksPage", () => {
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

  it("renders projects and switches between Kanban, List, and Calendar views", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/projects")) {
        return new Response(
          JSON.stringify([
            {
              id: "p1",
              name: "Core OS",
              description: null,
              color: "#A855F7",
              status: "active",
              total_tasks: 2,
              completed_tasks: 1,
              progress_pct: 50,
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
            id: "t1",
            project_id: "p1",
            title: "Verify Kanban Drag/Status",
            description: null,
            status: "todo",
            priority: "high",
            due_date: "2026-12-25T00:00:00Z",
            position: 0,
            completed_at: null,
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
          <TasksPage />
        </MemoryRouter>
      </QueryClientProvider>,
    );

    await waitFor(() => {
      expect(screen.getByText("Core OS")).toBeInTheDocument();
      expect(screen.getByText("Verify Kanban Drag/Status")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("tab", { name: "List" }));
    expect(screen.getByRole("columnheader", { name: "Priority" })).toBeInTheDocument();

    fireEvent.click(screen.getByRole("tab", { name: "Calendar" }));
    expect(screen.getByText(/Upcoming Deadlines Timeline/i)).toBeInTheDocument();
  });
});
