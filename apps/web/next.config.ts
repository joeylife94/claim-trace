import type { NextConfig } from "next";

const DEFAULT_DEV_ORIGINS = [
  "localhost",
  "127.0.0.1",
  "*.ts.net",
  "*.tail6bd8d2.ts.net",
];

const extraDevOrigins = (process.env.NEXT_ALLOWED_DEV_ORIGINS ?? "")
  .split(",")
  .map((item) => item.trim())
  .filter(Boolean);

const nextConfig: NextConfig = {
  reactStrictMode: true,
  // Emits a minimal standalone server bundle for production images (`node server.js`).
  output: "standalone",
  // Prevents Next.js 16 dev server from returning HTTP 403 on /_next/static/chunks/*
  // when accessed through Tailscale Serve, LAN IPs, or reverse proxies during development.
  allowedDevOrigins: Array.from(new Set([...DEFAULT_DEV_ORIGINS, ...extraDevOrigins])),
  // Cloudflare Tunnel forwards plain-http visits as they are and reports the visitor's
  // scheme in `cf-visitor`. Send those to https; every other route (Tailscale Serve,
  // loopback, health checks) carries no such header and is unaffected.
  redirects: async () => [
    {
      source: "/:path*",
      has: [
        { type: "header", key: "cf-visitor", value: '.*"scheme":"http".*' },
        { type: "host", value: "(?<host>.+)" },
      ],
      destination: "https://:host/:path*",
      permanent: true,
    },
  ],
  experimental: {
    // Uploads travel through a server action, whose default body limit is 1 MB.
    // Keep this at or above the API's UPLOAD_MAX_BYTES so the backend, not Next,
    // is what rejects an oversized file - with a proper error code.
    serverActions: { bodySizeLimit: "24mb" },
  },
};

export default nextConfig;
