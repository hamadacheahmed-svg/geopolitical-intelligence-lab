import { expect, test } from "@playwright/test";

// The public website (app/(public)). Figures come from the committed snapshot, so tests check structure and
// labelling rather than particular numbers.

const PAGES = [
  ["/", "Global situation overview"],
  ["/early-warning", "Early warning"],
  ["/countries", "Country intelligence"],
  ["/countries/SDN", "Sudan"],
  ["/publications", "Publications"],
  ["/alerts", "Alert archive"],
  ["/performance", "Track record and model evaluation"],
  ["/methodology", "Forecasting methodology"],
  ["/standards", "Editorial and evidence standards"],
  ["/about", "About the Geopolitical Intelligence Lab"],
  ["/coverage", "Coverage and roadmap"],
  ["/sources", "Data sources and freshness"],
  ["/transparency", "Funding and interests register"],
  ["/contact", "Contact"],
] as const;

for (const [path, heading] of PAGES) {
  test(`${path} loads without horizontal scrolling`, async ({ page }) => {
    const res = await page.goto(path);
    expect(res?.status()).toBe(200);
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(heading);
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(overflow).toBeLessThanOrEqual(0);
  });
}

test("forecasts are always labelled as provisional model output", async ({ page }) => {
  for (const path of ["/", "/early-warning", "/countries", "/countries/AFG"]) {
    await page.goto(path);
    await expect(page.getByRole("note", { name: "Model status" }).first(), path).toContainText(
      "Provisional model",
    );
    await expect(page.locator('[data-evidence="model"]').first(), path).toBeVisible();
  }
});

test("observed events are labelled as preliminary reporting", async ({ page }) => {
  await page.goto("/countries/SDN");
  await expect(page.locator('[data-evidence="reported"]').first()).toBeVisible();
  await expect(page.getByText("may be revised")).toBeVisible();
});

test("the map links countries to their profiles and switches horizon", async ({ page }) => {
  await page.goto("/");
  const map = page.getByRole("group", { name: /World map of 90-day/ });
  await expect(map).toBeVisible();
  await page.getByRole("button", { name: "180 days" }).click();
  await expect(page.getByRole("group", { name: /World map of 180-day/ })).toBeVisible();
  await page.locator('a[href="/countries/AFG"]').first().click();
  await expect(page).toHaveURL(/\/countries\/AFG$/);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Afghanistan");
});

test("country list can be searched", async ({ page }) => {
  await page.goto("/countries");
  await page.getByLabel("Search").fill("Mali");
  await expect(page.getByRole("link", { name: "Mali", exact: true })).toBeVisible();
  await expect(page.getByRole("link", { name: "Afghanistan" })).toHaveCount(0);
});

test("unknown countries are not found", async ({ page }) => {
  const res = await page.goto("/countries/XYZ");
  expect(res?.status()).toBe(404);
});

test("RSS feed is valid XML with items", async ({ request }) => {
  const res = await request.get("/feed.xml");
  expect(res.status()).toBe(200);
  expect(res.headers()["content-type"]).toContain("application/rss+xml");
  const body = await res.text();
  expect(body.startsWith("<?xml")).toBe(true);
  expect(body).toContain("<item>");
});

test("robots.txt keeps the private workspace out of search engines", async ({ request }) => {
  const body = await (await request.get("/robots.txt")).text();
  expect(body).toContain("Disallow: /dashboard");
  expect(body).toContain("Sitemap:");
});

test("the register shows the founder's declaration and the contact page invents nothing", async ({
  page,
}) => {
  await page.goto("/transparency");
  await expect(page.getByText("No external funding for GIL currently declared.")).toBeVisible();
  await expect(page.getByText(/the University does not fund, sponsor or endorse it/)).toBeVisible();
  await page.goto("/contact");
  await expect(page.getByRole("note")).toContainText("have not been published yet");
  await expect(page.locator('a[href^="mailto:"]')).toHaveCount(0);
  await expect(page.getByText(/telephone/i)).toContainText("no postal address or telephone number");
});

test("security.txt is only published once a contact address exists", async ({ request }) => {
  expect((await request.get("/.well-known/security.txt")).status()).toBe(404);
});

test("every page is sent with baseline security headers", async ({ request }) => {
  for (const path of ["/", "/countries/SDN", "/login", "/feed.xml"]) {
    const h = (await request.get(path)).headers();
    expect(h["x-content-type-options"], path).toBe("nosniff");
    expect(h["x-frame-options"], path).toBe("DENY");
    expect(h["content-security-policy"], path).toContain("frame-ancestors 'none'");
    expect(h["referrer-policy"], path).toBe("strict-origin-when-cross-origin");
  }
});
