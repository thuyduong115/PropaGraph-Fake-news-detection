import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// Dev: /api chuyển tới backend :8000. Production: nginx làm việc này (apps/frontend/nginx.conf).
// Không cài @types/node chỉ để đọc một biến môi trường.
const env = (globalThis as { process?: { env: Record<string, string | undefined> } }).process?.env;
const apiPort = env?.API_PORT ?? "8000";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    // API_PORT: chạy backend dev ở cổng khác khi 8000 đang bận (vd. stack Docker đang chạy)
    proxy: { "/api": `http://127.0.0.1:${apiPort}` },
  },
});
