import http from "node:http";
import type { Socket } from "node:net";
import { test, expect } from "./helpers";

/** Forwarding proxy whose connections can be severed and refused on demand. */
function startProxy(target: URL) {
  const sockets = new Set<Socket>();
  let blocked = false;
  const server = http.createServer((req, res) => {
    if (blocked) return req.socket.destroy();
    const up = http.request(
      { host: target.hostname, port: target.port, path: req.url, method: req.method, headers: req.headers },
      (r) => {
        res.writeHead(r.statusCode ?? 502, r.headers);
        r.pipe(res);
      },
    );
    up.on("error", () => res.destroy());
    res.on("close", () => up.destroy());
    req.pipe(up);
  });
  server.on("connection", (s) => {
    if (blocked) return s.destroy();
    sockets.add(s);
    s.on("close", () => sockets.delete(s));
  });
  return {
    server,
    drop() {
      blocked = true;
      sockets.forEach((s) => s.destroy());
    },
    restore() {
      blocked = false;
    },
  };
}

test("SSE reconnects after the connection is severed", async ({ page, baseURL }) => {
  const proxy = startProxy(new URL(baseURL!));
  await new Promise<void>((r) => proxy.server.listen(0, "127.0.0.1", r));
  const port = (proxy.server.address() as { port: number }).port;

  try {
    await page.goto(`http://127.0.0.1:${port}/`);
    const dot = page.getByTestId("connection-dot");
    await expect(dot).toHaveAttribute("data-status", "connected");

    proxy.drop();
    await expect(dot).not.toHaveAttribute("data-status", "connected", { timeout: 15_000 });

    proxy.restore();
    await expect(dot).toHaveAttribute("data-status", "connected", { timeout: 30_000 });
  } finally {
    proxy.drop();
    proxy.server.close();
  }
});
