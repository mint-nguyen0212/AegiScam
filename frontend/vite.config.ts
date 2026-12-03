/// <reference types="vitest/config" />
import { readFileSync } from "node:fs";
import { fileURLToPath, URL } from "node:url";

import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig, type Plugin } from "vite";

const workerPath = fileURLToPath(new URL("./dev-public/mockServiceWorker.js", import.meta.url));

/**
 * Phục vụ file service worker của MSW chỉ trong dev server.
 * File nằm ở `dev-public/`, không phải `public/`, nên không bao giờ vào bản build production.
 */
function mswWorkerInDevOnly(): Plugin {
  return {
    name: "aegis-msw-worker-dev-only",
    apply: "serve",
    configureServer(server) {
      server.middlewares.use("/mockServiceWorker.js", (_req, res) => {
        res.setHeader("Content-Type", "application/javascript");
        res.end(readFileSync(workerPath));
      });
    },
  };
}

export default defineConfig({
  plugins: [react(), tailwindcss(), mswWorkerInDevOnly()],
  resolve: {
    alias: {
      "@": fileURLToPath(new URL("./src", import.meta.url)),
      "@assets": fileURLToPath(new URL("./assets", import.meta.url)),
      "@examples": fileURLToPath(new URL("../docs/contracts/examples", import.meta.url)),
    },
  },
  server: {
    port: 5173,
    // Cho phép đọc ví dụ contract ở `../docs/contracts/examples` (MSW trong dev).
    fs: { allow: [".."] },
  },
  test: {
    globals: true,
    environment: "jsdom",
    setupFiles: ["./src/test/setup.ts"],
    css: false,
    // Node fetch cần URL tuyệt đối. MSW trong test bắt mọi origin.
    env: { VITE_API_BASE_URL: "http://api.test" },
    include: ["src/**/*.test.{ts,tsx}", "scripts/**/*.test.mjs"],
  },
});
