import { defineConfig } from "@playwright/test";

// Runs against a throwaway database (backend/e2e.db) with DEV_TOOLS=1. The frontend is built by the second web server.
export default defineConfig({
  testDir: "./e2e",
  timeout: 120_000,
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  use: { baseURL: "http://localhost:3000", trace: "retain-on-failure" },
  webServer: [
    {
      command: "rm -f e2e.db* && alembic upgrade head && python -m app.seed.run && uvicorn app.main:app --port 8000",
      cwd: "../backend",
      env: { DATABASE_URL: "sqlite:///./e2e.db", DEV_TOOLS: "1", DEMO_ACCOUNT: "1" },
      url: "http://localhost:8000/health",
      reuseExistingServer: !process.env.CI,
    },
    { command: "npm run build && npm run start", url: "http://localhost:3000/learn", timeout: 240_000, reuseExistingServer: !process.env.CI },
  ],
});
