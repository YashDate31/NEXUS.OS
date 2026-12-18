import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { Input } from "./Input";
import { Modal } from "./Modal";
import { Select } from "./Select";
import { Tabs } from "./Tabs";
import { Textarea } from "./Textarea";

describe("Form and overlay controls", () => {
  it("renders Input, Textarea, and Select with labels", () => {
    render(
      <div>
        <Input label="Project Name" placeholder="NEXUS" error="Required" />
        <Textarea label="Notes" placeholder="Write here" />
        <Select
          label="Priority"
          options={[
            { label: "High", value: "high" },
            { label: "Low", value: "low" },
          ]}
        />
      </div>,
    );
    expect(screen.getByLabelText("Project Name")).toBeInTheDocument();
    expect(screen.getByText("Required")).toBeInTheDocument();
    expect(screen.getByLabelText("Notes")).toBeInTheDocument();
    expect(screen.getByLabelText("Priority")).toHaveValue("high");
  });

  it("switches Tabs and dismisses Modal on Escape", () => {
    const onTab = vi.fn();
    const onClose = vi.fn();
    render(
      <div>
        <Tabs
          items={[
            { id: "board", label: "Board" },
            { id: "list", label: "List" },
          ]}
          value="board"
          onChange={onTab}
        />
        <Modal open title="Create Item" onClose={onClose}>
          <p>Dialog body</p>
        </Modal>
      </div>,
    );
    screen.getByRole("tab", { name: "List" }).click();
    expect(onTab).toHaveBeenCalledWith("list");

    fireEvent.keyDown(window, { key: "Escape" });
    expect(onClose).toHaveBeenCalledTimes(1);
  });
});
