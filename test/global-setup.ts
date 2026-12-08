/** Wait until both E2E services answer health before any test starts. */
const DEADLINE_MS = 90000;

async function healthy(url: string): Promise<boolean> {
  try {
    const res = await fetch(`${url}/api/health`);
    return res.ok && (await res.json()).status === "ok";
  } catch {
    return false;
  }
}

async function waitFor(url: string): Promise<void> {
  const end = Date.now() + DEADLINE_MS;
  while (Date.now() < end) {
    if (await healthy(url)) return;
    await new Promise((r) => setTimeout(r, 1000));
  }
  throw new Error(`E2E service never answered health: ${url}`);
}

export default async function globalSetup(): Promise<void> {
  const base = process.env.BASE_URL ?? "http://127.0.0.1:8001";
  const nokey = process.env.NOKEY_URL ?? "http://127.0.0.1:8002";
  await Promise.all([waitFor(base), waitFor(nokey)]);
}
