import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Lets the automated tests build a second copy (with test sign-in settings) without overwriting the first.
  distDir: process.env.NEXT_DIST_DIR || ".next",
  cacheComponents: true,
  partialPrefetching: true,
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
