import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    // Local development: send /api calls to FastAPI on port 8001
    // (port 8001 locally; on EC2 the backend runs on 8000 behind Nginx).
    // In production Nginx does the same job (location /api/ -> 127.0.0.1:8000).
    proxy: {
      "/api": "http://localhost:8001",
    },
  },
});
