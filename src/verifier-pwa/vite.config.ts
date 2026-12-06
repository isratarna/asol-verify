import { defineConfig } from "vite";

// Served by the API under /verify/ (src/api/app.py), next to /api/checkpoint.
export default defineConfig({ base: "/verify/", server: { port: 5174, proxy: { "/api": "http://127.0.0.1:8000" } } });
