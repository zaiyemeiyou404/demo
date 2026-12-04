import tailwindcss from "@tailwindcss/vite"
import react from "@vitejs/plugin-react"
import { fileURLToPath, URL } from "node:url"
import { defineConfig } from "vite"

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      "@": fileURLToPath(new URL("./src", import.meta.url)),
    },
  },
  server: {
    host: "0.0.0.0",
    port: 4178,
    strictPort: true,
    // Public tunnels (localhost.run, Cloudflare) send a non-local Host header.
    allowedHosts: true,
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8741",
        changeOrigin: true,
        timeout: 0,
      },
    },
  },
  preview: {
    host: "0.0.0.0",
    port: 4178,
    strictPort: true,
  },
})
