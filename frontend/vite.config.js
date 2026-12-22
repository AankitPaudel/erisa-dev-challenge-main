import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// The browser calls /api/..., and Vite passes it on to FastAPI.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api": { target: "http://127.0.0.1:8001", rewrite: (path) => path.replace(/^\/api/, "") },
    },
  },
});