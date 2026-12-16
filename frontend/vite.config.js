import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// En développement, /api/* est redirigé vers le backend FastAPI (sans le préfixe /api).
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: process.env.VITE_BACKEND_URL || "http://localhost:8000",
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
    },
  },
});
