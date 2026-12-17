import { readFileSync } from "node:fs";
import { join } from "node:path";
import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

// Launch checks: every generated page, the alert archive, and accessibility (WCAG 2.1 A/AA, via axe).
const gen = (f: string) => JSON.parse(readFileSync(join(__dirname, "..", "..", "generated", f), "utf8"));
const DATA = gen("gil-data.json");
const KNOWN = gen("known-paths.json");

test("every country page is served with its own heading", async ({ request }, info) => {
  test.skip(info.project.name !== "desktop", "HTTP-only check; once is enough");
  test.setTimeout(180_000);
  const names: Record<string, string> = Object.fromEntries(
    DATA.countries.map((c: { iso3: string; name: string }) => [c.iso3, c.name]),
  );
  expect(KNOWN.countries.length).toBe(217);
  const bad: string[] = [];
  for (const iso of KNOWN.countries) {
    const res = await request.get(`/countries/${iso}`);
    const html = await res.text();
    const h1 = /<h1[^>]*>([\s\S]*?)<\/h1>/.exec(html)?.[1] ?? "";
    const plain = h1
      .replace(/<[^>]+>/g, "")
      .replace(/&#x27;|&#39;/g, "'")
      .replace(/&amp;/g, "&");
    if (res.status() !== 200 || !plain.includes(names[iso])) bad.push(`${iso} ${res.status()} "${plain}"`);
  }
  expect(bad).toEqual([]);
});

test("every visible publication is served", async ({ request }, info) => {
  test.skip(info.project.name !== "desktop", "HTTP-only check; once is enough");
  for (const slug of KNOWN.publications) {
    const res = await request.get(`/publications/${slug}`);
    expect(res.status(), slug).toBe(200);
  }
});

test("the alert archive lists every issued alert with its issue date", async ({ page }) => {
  await page.goto("/alerts");
  const ids: string[] = DATA.alerts.map((a: { alert_id: string }) => a.alert_id);
  expect(ids.length).toBeGreaterThan(0);
  for (const id of ids) await expect(page.locator(`[id="${id}"]`)).toHaveCount(1);
  await expect(page.getByText("Issued").first()).toBeVisible();
});

const A11Y_PAGES = [
  "/",
  "/early-warning",
  "/countries",
  "/countries/SDN",
  "/alerts",
  "/performance",
  "/publications",
  `/publications/${KNOWN.publications[0]}`,
  "/methodology",
  "/standards",
  "/transparency",
  "/contact",
];

for (const path of A11Y_PAGES) {
  test(`${path} has no serious accessibility problems`, async ({ page }) => {
    await page.goto(path);
    const r = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
    const serious = r.violations
      .filter((v) => v.impact === "serious" || v.impact === "critical")
      .map((v) => `${v.id} (${v.nodes.length}): ${v.nodes[0]?.target.join(" ")}`);
    expect(serious).toEqual([]);
  });
}

test("Jamaica is shown as under review, never as an alert, and the candidate 46% is not published", async ({
  page,
}) => {
  await page.goto("/countries/JAM");
  await expect(page.getByRole("note", { name: "Under editorial review" })).toContainText(
    "preliminary record",
  );
  await expect(page.locator("body")).not.toContainText("46%");
  await page.goto("/alerts");
  await expect(page.locator('[id*="|JAM|"]')).toHaveCount(0);
  await page.goto("/early-warning");
  await expect(page.locator('a[href="/countries/JAM"]')).toHaveCount(0);
});
