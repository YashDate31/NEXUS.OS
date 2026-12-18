import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { GlassCard } from "./GlassCard";
import { NeonButton } from "./NeonButton";
import { StatusBadge } from "./StatusBadge";

describe("Core UI primitives", () => {
  it("renders GlassCard with children and accent border", () => {
    render(
      <GlassCard accent data-testid="card">
        Telemetry Ready
      </GlassCard>,
    );
    const card = screen.getByTestId("card");
    expect(card).toHaveTextContent("Telemetry Ready");
    expect(card.className).toContain("nexus-glass");
  });

  it("handles click and loading state on NeonButton", () => {
    const onClick = vi.fn();
    const { rerender } = render(<NeonButton onClick={onClick}>Execute</NeonButton>);
    const btn = screen.getByRole("button", { name: "Execute" });
    btn.click();
    expect(onClick).toHaveBeenCalledTimes(1);

    rerender(<NeonButton isLoading>Execute</NeonButton>);
    expect(screen.getByRole("button", { name: "Execute" })).toBeDisabled();
  });

  it("renders StatusBadge with semantic tone", () => {
    render(
      <StatusBadge tone="purple" pulse>
        ONLINE
      </StatusBadge>,
    );
    expect(screen.getByText("ONLINE")).toBeInTheDocument();
  });
});
