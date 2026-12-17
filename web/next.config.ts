import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Lets the automated tests build a second copy (with test sign-in settings) without overwriting the first.
  distDir: process.env.NEXT_DIST_DIR || ".next",
  cacheComponents: true,
  // The Research OS is copied to public/lab at build time (scripts/copy-research-os.mjs). It uses
  // relative paths, so it must be opened as /lab/index.html rather than /lab.
  // Baseline security headers for every page. The CSP leaves scripts and connections alone (Next.js
  // and the Supabase sign-in need them) and only forbids framing, plugins, <base> hijacking and
  // posting forms to other sites.
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          {
            key: "Content-Security-Policy",
            value: "frame-ancestors 'none'; object-src 'none'; base-uri 'self'; form-action 'self'",
          },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=(), payment=()" },
        ],
      },
    ];
  },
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
