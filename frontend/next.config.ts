import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  /* Static export: `next build` writes plain HTML/CSS/JS to ./out, which the FastAPI backend serves. */
  output: "export",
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
