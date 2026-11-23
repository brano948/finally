import { defineConfig } from "@playwright/test";

/** E2E runs against a running app (Podman container or local uvicorn) with LLM_MOCK=true. */
export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  timeout: 30_000,
  use: { baseURL: process.env.BASE_URL ?? "http://localhost:8000" },
});
