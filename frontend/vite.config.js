// Konfiguracja Vite (narzędzie, które uruchamia i buduje frontend).
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    // Zapytania /api/... przekazujemy do backendu FastAPI (port 8000).
    proxy: { "/api": "http://127.0.0.1:8000" },
  },
});
