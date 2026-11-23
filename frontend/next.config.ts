import type { NextConfig } from "next";

const dev = process.env.NODE_ENV === "development";

/** Static export for production; in dev, proxy /api to the FastAPI backend. */
const nextConfig: NextConfig = {
  compress: false,
  ...(dev
    ? {
        experimental: { proxyTimeout: 180000 },
        rewrites: async () => [{ source: "/api/:path*", destination: `${process.env.BACKEND_URL ?? "http://localhost:8000"}/api/:path*` }],
      }
    : { output: "export" }),
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
