import path from "node:path";
import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  cacheComponents: true,
  partialPrefetching: true,
  // allow phones on the same Wi-Fi to load the dev server (Soundbox / pay page)
  allowedDevOrigins: ["192.168.0.103", "192.168.*.*", "10.*.*.*", "*.local"],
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
