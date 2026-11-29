import path from "node:path";
import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  cacheComponents: true,
  partialPrefetching: true,
  // allow phones on the same Wi-Fi to load the dev server (Soundbox / pay page)
  allowedDevOrigins: ["192.168.0.103", "192.168.*.*", "10.*.*.*", "*.local", "*.trycloudflare.com"],
  // Public tunnel on :3000 only: proxy the backend through the web server so one URL serves pages + API + WebSocket.
  async rewrites() {
    const api = process.env.BACKEND_URL || "http://127.0.0.1:8000";
    return [
      ...["/api/:path*", "/static/:path*", "/ws", "/mcp/:path*", "/mcp"].map((source) => ({ source, destination: `${api}${source}` })),
      // Merchant app web build (mobile → `expo export`, copied to public/app): files are served first, every
      // other /app/... route falls back to its index.html (single-page app).
      { source: "/app", destination: "/app/index.html" },
      { source: "/app/:path*", destination: "/app/index.html" },
    ];
  },
  turbopack: {
    // Pin the root to web/: a stray package-lock.json higher up made Next watch the whole projects folder
    // (incl. the database files), so every DB write triggered a rebuild + page reload loop.
    root: path.join(__dirname),
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
