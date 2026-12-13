import { defineConfig, devices } from "@playwright/test";

/** Copy built without Supabase settings, as in a fresh checkout. */
const PLAIN = 3100;
/** Copy built with test sign-in settings (pointing at no real server), to check that pages are protected. */
const AUTH = 3200;

// Use a locally installed Chrome when PLAYWRIGHT_CHROME is set; CI uses Playwright's own Chromium.
const launchOptions = process.env.PLAYWRIGHT_CHROME ? { executablePath: process.env.PLAYWRIGHT_CHROME } : {};

export default defineConfig({
  testDir: "tests/e2e",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [["github"], ["html", { open: "never" }]] : "list",
  use: { trace: "retain-on-failure" },
  projects: [
    {
      name: "desktop",
      testIgnore: /auth\.spec\.ts/,
      use: { ...devices["Desktop Chrome"], baseURL: `http://localhost:${PLAIN}`, launchOptions },
    },
    {
      name: "mobile",
      testIgnore: /auth\.spec\.ts/,
      use: { ...devices["Pixel 7"], baseURL: `http://localhost:${PLAIN}`, launchOptions },
    },
    {
      name: "auth",
      testMatch: /auth\.spec\.ts/,
      use: { ...devices["Desktop Chrome"], baseURL: `http://localhost:${AUTH}`, launchOptions },
    },
  ],
  // Both run the production builds, as deployed. Build first with `npm run build && npm run build:test-auth`.
  webServer: [
    {
      command: `npx next start -p ${PLAIN}`,
      url: `http://localhost:${PLAIN}/status`,
      reuseExistingServer: !process.env.CI,
      timeout: 120_000,
    },
    {
      command: `npx next start -p ${AUTH}`,
      env: { NEXT_DIST_DIR: ".next-auth" },
      url: `http://localhost:${AUTH}/login`,
      reuseExistingServer: !process.env.CI,
      timeout: 120_000,
    },
  ],
});
