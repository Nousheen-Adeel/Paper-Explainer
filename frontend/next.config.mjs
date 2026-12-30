/** @type {import('next').NextConfig} */
// Where the FastAPI backend lives. The browser only ever talks to THIS site (/api/v1/...), and Next forwards
// those calls to the backend. Same site = the login cookie is a normal first-party cookie (works in Safari/iPhone
// too) and there is no CORS to configure.
const BACKEND = (process.env.BACKEND_URL || "http://localhost:8000").replace(/\/$/, "");

const nextConfig = {
  reactStrictMode: true,
  async rewrites() {
    return [{ source: "/api/v1/:path*", destination: `${BACKEND}/api/v1/:path*` }];
  },
  // Security headers for every page (the API sets its own for JSON responses)
  async headers() {
    return [{
      source: "/(.*)",
      headers: [
        { key: "X-Content-Type-Options", value: "nosniff" },
        { key: "X-Frame-Options", value: "DENY" },
        { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
        { key: "Permissions-Policy", value: "camera=(self), microphone=(), geolocation=()" },
      ],
    }];
  },
};
export default nextConfig;
