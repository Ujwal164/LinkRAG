import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// During development, /api calls go to the FastAPI server, so the frontend
// never hard-codes the backend address.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api": "http://127.0.0.1:8000",
    },
  },
});
