/** @type {import('next').NextConfig} */
const nextConfig = {
  // Allow API calls to the FastAPI backend from the browser
  // No rewrites needed — client makes direct requests to localhost:8000
  reactStrictMode: true,

  // Suppress the "Invalid prop" hydration warning from react-hot-toast
  compiler: {
    styledComponents: false,
  },
};

module.exports = nextConfig;
