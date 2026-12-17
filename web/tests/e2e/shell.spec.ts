import { expect, test } from "@playwright/test";
import { MODULES } from "../../lib/modules";

test("workspace home shows the dashboard and the sidebar", async ({ page }, info) => {
  await page.goto("/dashboard");
  await expect(page).toHaveTitle("Geopolitical Intelligence Lab");
  await expect(page.getByRole("heading", { level: 1, name: "Dashboard" })).toBeVisible();
  if (info.project.name === "mobile") await page.getByRole("button", { name: "Open menu" }).click();
  const nav = page.getByRole("navigation", { name: "Modules" });
  await expect(nav.getByRole("link")).toHaveCount(MODULES.length);
});

for (const m of MODULES) {
  test(`${m.label} page loads with its status label`, async ({ page }) => {
    await page.goto(`/${m.slug}`);
    const header = page.locator("header").filter({ has: page.getByRole("heading", { level: 1 }) });
    await expect(header.getByRole("heading", { level: 1 })).toHaveText(m.label);
    await expect(header.locator(`[data-status="${m.status}"]`)).toBeVisible();
  });
}

test("sidebar navigation marks the current page", async ({ page }, info) => {
  await page.goto("/dashboard");
  if (info.project.name === "mobile") await page.getByRole("button", { name: "Open menu" }).click();
  await page.getByRole("link", { name: "Library" }).click();
  await expect(page).toHaveURL(/\/library$/);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Library");
  if (info.project.name === "mobile") {
    // The menu closes after choosing a page.
    await expect(page.locator("#sidebar")).toHaveAttribute("data-open", "false");
    await page.getByRole("button", { name: "Open menu" }).click();
  }
  await expect(page.getByRole("link", { name: "Library" })).toHaveAttribute("aria-current", "page");
  await expect(page.getByRole("link", { name: "Dashboard" })).not.toHaveAttribute("aria-current", "page");
});

test("feature status page lists every module", async ({ page }) => {
  await page.goto("/status");
  await expect(page.getByRole("row")).toHaveCount(MODULES.length + 1);
  await expect(page.getByRole("rowheader", { name: "AI assistant" })).toBeVisible();
});

test("unknown addresses show a not-found page", async ({ page }) => {
  const res = await page.goto("/no-such-page");
  expect(res?.status()).toBe(404);
  await expect(page.getByRole("heading", { name: "Page not found" })).toBeVisible();
});

test("no horizontal scrolling", async ({ page }) => {
  for (const path of ["/dashboard", "/status", "/assistant"]) {
    await page.goto(path);
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(overflow, path).toBeLessThanOrEqual(0);
  }
});

test("mobile menu opens and closes", async ({ page }, info) => {
  test.skip(info.project.name !== "mobile", "mobile only");
  await page.goto("/dashboard");
  const sidebar = page.locator("#sidebar");
  await expect(sidebar).toHaveAttribute("data-open", "false");
  await page.getByRole("button", { name: "Open menu" }).click();
  await expect(sidebar).toHaveAttribute("data-open", "true");
  await expect(page.getByRole("link", { name: "World map" })).toBeInViewport();
});

test("without a database the app says so instead of pretending", async ({ page }) => {
  await page.goto("/account");
  await expect(page.getByText("This copy of the app is not connected to a database.")).toBeVisible();
  await page.goto("/login");
  await expect(page.getByRole("status")).toContainText("not connected to a database");
});
