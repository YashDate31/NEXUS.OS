import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { EmptyState } from "./EmptyState";
import { ErrorPanel } from "./ErrorPanel";
import { LoadingSkeleton } from "./LoadingSkeleton";

describe("Feedback components", () => {
  it("renders LoadingSkeleton with status role", () => {
    render(<LoadingSkeleton lines={4} />);
    expect(screen.getByRole("status", { name: "Loading content" })).toBeInTheDocument();
  });

  it("renders EmptyState with actionable CTA", () => {
    const onAction = vi.fn();
    render(
      <EmptyState
        title="No notes indexed"
        description="Create your first note in Neural Memory."
        actionLabel="Create Note"
        onAction={onAction}
      />,
    );
    screen.getByRole("button", { name: "Create Note" }).click();
    expect(onAction).toHaveBeenCalledTimes(1);
  });

  it("renders ErrorPanel with alert role and retry handler", () => {
    const onRetry = vi.fn();
    render(
      <ErrorPanel
        message="Backend unreachable"
        requestId="req-42"
        onRetry={onRetry}
      />,
    );
    expect(screen.getByRole("alert")).toHaveTextContent("Backend unreachable");
    expect(screen.getByText(/req-42/)).toBeInTheDocument();
    screen.getByRole("button", { name: "Retry" }).click();
    expect(onRetry).toHaveBeenCalledTimes(1);
  });
});
