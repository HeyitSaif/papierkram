import type { NextConfig } from "next";

// Everything is local: the browser talks only to this Next server (127.0.0.1:3000);
// /api/brain/* is proxied to the brain API on 127.0.0.1:8765 by app/api/brain/[...path]/route.ts.
const nextConfig: NextConfig = {
  reactStrictMode: true,
  devIndicators: false,
  compress: false, // keep SSE (/api/brain/events) and audio range requests unbuffered
  poweredByHeader: false,
  images: { unoptimized: true },
};

export default nextConfig;
