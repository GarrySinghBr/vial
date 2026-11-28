import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // The built UI ships inside the Python package, so one install runs Vial.
  build: {
    outDir: "../backend/src/vial_server/static",
    emptyOutDir: true,
  },
  // In development the API runs separately (python -m vial_server, port 8750).
  server: {
    port: 5173,
    proxy: { "/api": "http://127.0.0.1:8750" },
  },
});
