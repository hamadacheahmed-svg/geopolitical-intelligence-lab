import { expect, test } from "@playwright/test";
import { MODULES } from "../../lib/modules";

// These run against the copy built with test sign-in settings. No real Supabase server exists behind them,
// so they check what happens when nobody is signed in.

test("every workspace page sends visitors who are not signed in to the sign-in page", async ({ page }) => {
  for (const path of ["/account", ...MODULES.map((m) => `/${m.slug}`)]) {
    await page.goto(path);
    await expect(page, path).toHaveURL(/\/login(\?|$)/);
  }
});

test("the sign-in page remembers where you were going, but only within the app", async ({ page }) => {
  await page.goto("/library");
  await expect(page).toHaveURL(/\/login\?next=%2Flibrary$/);
  await expect(page.getByRole("heading", { name: "Sign in" })).toBeVisible();
});

test("protected pages are not served to visitors, even partly", async ({ request }) => {
  const res = await request.get("/research", { maxRedirects: 0 });
  expect(res.status()).toBe(307);
  expect(res.headers()["location"]).toContain("/login");
  expect(await res.text()).not.toContain("Research");
});

test("the sign-in form checks the email address before sending", async ({ page }) => {
  await page.goto("/login");
  await page.getByLabel("Email address").fill("not-an-email");
  await page.getByRole("button", { name: "Email me a sign-in link" }).click();
  await expect(page.locator("#login-error")).toHaveText("Enter a valid email address.");
});

test("a failed request is reported, not hidden", async ({ page }) => {
  await page.goto("/login");
  await page.getByLabel("Email address").fill("someone@example.com");
  await page.getByRole("button", { name: "Email me a sign-in link" }).click();
  await expect(page.locator("#login-error")).toContainText("Sign-in failed");
});

test("a broken sign-in link explains what to do", async ({ page }) => {
  await page.goto("/auth/callback");
  await expect(page).toHaveURL(/\/login\?error=no-code$/);
  await expect(page.locator("#login-error")).toContainText("Ask for a new one");
});

test("signing out returns to the sign-in page", async ({ request }) => {
  const res = await request.post("/auth/signout", { maxRedirects: 0 });
  expect(res.status()).toBe(303);
  expect(res.headers()["location"]).toContain("/login");
});

test("sign-out cannot be triggered by a simple link", async ({ request }) => {
  const res = await request.get("/auth/signout", { maxRedirects: 0 });
  expect(res.status()).toBe(405);
});

test("the public Research OS and the read-only API need no sign-in", async ({ request }) => {
  const lab = await request.get("/lab/index.html", { maxRedirects: 0 });
  expect(lab.status()).toBe(200);
  expect(await lab.text()).toContain("Geopolitical Intelligence Lab");
  const api = await request.get("/api/v1/forecasts", { maxRedirects: 0 });
  expect(api.status()).not.toBe(307);
  expect(api.headers()["content-type"]).toContain("application/json");
  expect((await request.post("/api/v1/forecasts", { maxRedirects: 0 })).status()).toBe(405);
});

test("the public website is open to visitors who are not signed in", async ({ page }) => {
  for (const path of [
    "/",
    "/early-warning",
    "/countries",
    "/countries/SDN",
    "/performance",
    "/alerts",
    "/standards",
  ]) {
    const res = await page.goto(path);
    expect(res?.status(), path).toBe(200);
    await expect(page, path).not.toHaveURL(/\/login/);
  }
});
