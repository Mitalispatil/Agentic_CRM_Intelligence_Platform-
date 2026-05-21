import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": "http://127.0.0.1:8000",
      "/dashboard": "http://127.0.0.1:8000",
      "/threads": "http://127.0.0.1:8000",
      "/emails": "http://127.0.0.1:8000",
      "/analytics": "http://127.0.0.1:8000",
      "/contacts": "http://127.0.0.1:8000",
      "/respond": "http://127.0.0.1:8000",
      "/drafts": "http://127.0.0.1:8000",
      "/rag": "http://127.0.0.1:8000",
      "/intelligence": "http://127.0.0.1:8000",
      "/agent": "http://127.0.0.1:8000",
      "/audit": "http://127.0.0.1:8000",
    },
  },
});
