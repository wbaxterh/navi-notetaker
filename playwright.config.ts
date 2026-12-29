import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "tests",
  webServer: { command: "npm run dev", url: "http://127.0.0.1:1420", reuseExistingServer: false },
  use: { baseURL: "http://127.0.0.1:1420", viewport: { width: 900, height: 630 } },
  projects: [
    { name: "chromium", use: { browserName: "chromium" } },
    { name: "webkit", use: { browserName: "webkit" } },
  ],
});
