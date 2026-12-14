import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Lets the automated tests build a second copy (with test sign-in settings) without overwriting the first.
  distDir: process.env.NEXT_DIST_DIR || ".next",
  cacheComponents: true,
  // The Research OS is copied to public/lab at build time (scripts/copy-research-os.mjs). It uses
  // relative paths, so it must be opened as /lab/index.html rather than /lab.
  async redirects() {
    return [{ source: "/lab", destination: "/lab/index.html", permanent: false }];
  },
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
