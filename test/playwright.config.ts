import { defineConfig } from "@playwright/test";

/** E2E runs against the mock container (8001) and the no-token container (8002). */
export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  timeout: 30000,
  expect: { timeout: 10000 },
  globalSetup: "./global-setup.ts",
  projects: [
    {
      name: "mock",
      testIgnore: /nokey\.spec\.ts/,
      use: { baseURL: process.env.BASE_URL ?? "http://127.0.0.1:8001" },
    },
    {
      name: "nokey",
      testMatch: /nokey\.spec\.ts/,
      use: { baseURL: process.env.NOKEY_URL ?? "http://127.0.0.1:8002" },
    },
  ],
});
