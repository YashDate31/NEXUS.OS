import { describe, expect, it } from "vitest";

import { filterCommands, getRegisteredCommands } from "./commands";
import { getModuleByPath, OS_MODULES } from "./modules";

describe("OS Module & Command Registries", () => {
  it("registers all 7 primary workspace views", () => {
    expect(OS_MODULES.length).toBe(7);
    expect(getModuleByPath("/memory").id).toBe("neural-memory");
    expect(getModuleByPath("/unknown").id).toBe("command-center");
  });

  it("filters command palette entries by keyword", () => {
    const all = getRegisteredCommands();
    const filtered = filterCommands(all, "vault");
    expect(filtered.some((cmd) => cmd.id === "nav:data-vault")).toBe(true);
  });
});
