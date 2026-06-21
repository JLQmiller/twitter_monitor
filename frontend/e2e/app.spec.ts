import { expect, test } from "@playwright/test";

test("opens dashboard and monitored handles without system login", async ({ page }) => {
  await page.goto("/dashboard");
  await expect(page.getByRole("heading", { name: "Dashboard" })).toBeVisible();
  await page.goto("/accounts");
  await expect(page.getByRole("heading", { name: "Monitored Handles" })).toBeVisible();
  await page.reload();
  await expect(page.getByRole("heading", { name: "Monitored Handles" })).toBeVisible();
});

test("creates, pauses, resumes, and deletes a monitored handle", async ({ page }) => {
  await page.goto("/accounts");
  await page.getByLabel("Handle").fill("alice");
  await page.getByRole("button", { name: "Add" }).click();
  await expect(page.getByText("@alice")).toBeVisible();

  await page.getByTitle("Pause").click();
  await expect(page.getByText("paused")).toBeVisible();

  await page.getByTitle("Resume").click();
  await expect(page.getByText("enabled")).toBeVisible();

  page.once("dialog", (dialog) => dialog.accept());
  await page.getByTitle("Delete").click();
  await expect(page.getByText("@alice")).toHaveCount(0);
});

test("saves risk acknowledgement and enables the system", async ({ page }) => {
  await page.goto("/settings");
  await page.getByLabel("Risk acknowledged").check();
  await page.getByLabel("Global enabled").check();
  await page.getByRole("button", { name: /Save settings/ }).click();
  await expect(page.getByText("Settings saved.")).toBeVisible();

  await page.getByRole("link", { name: /Dashboard/ }).click();
  await expect(page.getByText("Enabled").first()).toBeVisible();
});
