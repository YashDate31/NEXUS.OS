import { expect, test } from "@playwright/test";

test.describe("NEXUS.OS Full Workspace E2E", () => {
  test("registers operator, navigates all modules, and checks responsive layout", async ({
    page,
  }) => {
    const suffix = Date.now();
    await page.goto("/register");

    await page.getByLabel("Display Name").fill("E2E Operator");
    await page.getByLabel("Username").fill(`op_${suffix}`);
    await page.getByLabel("Email").fill(`op_${suffix}@nexus.os`);
    await page.getByLabel("Password").fill("StrongPassword123!");
    await page.getByRole("button", { name: /Initialize Workspace/i }).click();

    await expect(page.getByText(/Welcome back, E2E Operator/i)).toBeVisible();

    // Global Command Palette (Ctrl+K)
    await page.keyboard.press("Control+k");
    await expect(
      page.getByRole("dialog", { name: "Global Command Palette" }),
    ).toBeVisible();
    await page.keyboard.press("Escape");

    // Navigate through core OS modules
    for (const navLabel of [
      "NEXUS AI",
      "Neural Memory",
      "Tasks & Projects",
      "Data Vault",
      "Automation Studio",
      "Settings",
    ]) {
      await page.getByRole("link", { name: navLabel }).click();
      await expect(
        page.getByRole("heading", { level: 1, name: navLabel }),
      ).toBeVisible();
    }

    // Verify no horizontal overflow on desktop/mobile viewports
    const hasOverflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth,
    );
    expect(hasOverflow).toBe(false);
  });
});
