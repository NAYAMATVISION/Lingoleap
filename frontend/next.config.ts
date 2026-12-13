import type { NextConfig } from "next";

// Same-origin API: the browser calls /api/*, Next forwards it to FastAPI, so the session cookie is first-party.
const config: NextConfig = {
  async rewrites() {
    const api = process.env.API_URL ?? "http://localhost:8000";
    return [{ source: "/api/:path*", destination: `${api}/api/:path*` }];
  },
  // The service worker must always be re-checked, or a bad version could stick on devices.
  async headers() {
    return [{ source: "/sw.js", headers: [
      { key: "Cache-Control", value: "no-cache, no-store, must-revalidate" },
      { key: "Content-Type", value: "application/javascript; charset=utf-8" },
    ] }];
  },
};
export default config;
