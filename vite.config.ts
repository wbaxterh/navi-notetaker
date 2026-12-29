import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwind from "@tailwindcss/vite";
import { viteSingleFile } from "vite-plugin-singlefile";

export default defineConfig(({ mode }) => ({
  base: "./",
  plugins: [react(), tailwind(), ...(mode === "webview" ? [viteSingleFile()] : [])],
  build: { target: "es2022", outDir: mode === "webview" ? "build/webview" : "dist" },
  server: { watch: { ignored: ["**/src-tauri/**", "**/.venv/**", "**/.tools/**"] } },
}));
