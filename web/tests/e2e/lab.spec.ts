import { expect, test, type Page } from "@playwright/test";

// The Research OS (version 1 plus the version 2 Early Warning Centre), served at /lab.

const errorsOf = (page: Page) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
  return errors;
};

test("/lab opens the Research OS", async ({ page }) => {
  await page.goto("/lab");
  await expect(page).toHaveURL(/\/lab\/index\.html$/);
  await expect(page.getByRole("navigation").getByText("Early Warning Centre")).toBeAttached();
});

test("every version 1 section still opens without an error", async ({ page }) => {
  const errors = errorsOf(page);
  await page.goto("/lab/index.html");
  const ids = await page
    .locator("aside a.nav")
    .evaluateAll((as) => as.map((a) => (a as HTMLElement).dataset.r));
  expect(ids.length).toBeGreaterThan(12);
  for (const id of ids) {
    await page.goto(`/lab/index.html#${id}`);
    await expect(page.locator("#main h1").first(), id).toBeVisible();
    await expect(page.getByText("Something went wrong showing this page"), id).toHaveCount(0);
  }
  expect(errors.filter((e) => !/fonts\.(googleapis|gstatic)/.test(e))).toEqual([]);
});

test("version 1 still saves a record in the browser", async ({ page }) => {
  await page.goto("/lab/index.html#research");
  await expect(page.locator("#storebadge")).toContainText("Saved in this browser only");
});

test("the Early Warning Centre shows published forecasts and every tab", async ({ page }) => {
  const errors = errorsOf(page);
  await page.goto("/lab/index.html#early");
  await expect(page.getByRole("heading", { name: "Early Warning Centre" })).toBeVisible();
  const published = await page.request.get("/lab/data/early-warning/meta.json");
  if (published.ok()) {
    await expect(page.getByText("countries forecast")).toBeVisible();
    await expect(page.locator("table.data tbody tr").first()).toBeVisible();
  } else {
    await expect(page.getByText("No forecasts have been published yet")).toBeVisible();
  }
  for (const tab of [
    "Country profiles",
    "Alert centre",
    "Forecast evaluation",
    "Data sources",
    "Method and limits",
  ]) {
    await page.getByRole("tab", { name: tab }).click();
    await expect(page.getByRole("tab", { name: tab })).toHaveAttribute("aria-selected", "true");
  }
  expect(errors.filter((e) => !/fonts\.(googleapis|gstatic)/.test(e))).toEqual([]);
});

test("the Early Warning Centre fits the screen width", async ({ page }) => {
  await page.goto("/lab/index.html#early");
  await expect(page.getByRole("heading", { name: "Early Warning Centre" })).toBeVisible();
  await page.waitForTimeout(500);
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  );
  expect(overflow).toBeLessThanOrEqual(1);
});

test("the public API reports a missing database honestly", async ({ request }) => {
  const res = await request.get("/api/v1/forecasts?horizon=90");
  expect(res.status()).toBe(503);
  expect((await res.json()).error).toContain("not configured");
  expect((await request.get("/api/v1/forecasts?horizon=7")).status()).toBe(400);
  expect((await request.get("/api/v1/forecasts?iso3=sudan")).status()).toBe(400);
});
