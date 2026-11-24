import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // The API proxy already encodes large JSON responses for the browser.
  compress: false,
  allowedDevOrigins: ["127.0.0.1"],
  experimental: { mcpServer: false },
  cacheComponents: true,
  partialPrefetching: true,
};

export default nextConfig;
