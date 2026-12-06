import { existsSync, readFileSync } from "node:fs";
import { fileURLToPath, URL } from "node:url";

import tailwindcss from "@tailwindcss/vite";
import vue from "@vitejs/plugin-vue";
import { defineConfig } from "vite";

const CONFIG_PATH = fileURLToPath(
  new URL("../config/config.toml", import.meta.url),
);

function readWebappUrl(): URL | undefined {
  try {
    if (!existsSync(CONFIG_PATH)) {
      return undefined;
    }
    const content = readFileSync(CONFIG_PATH, "utf-8");
    const section = content.match(
      /^\s*\[webapp-settings\]\s*$([\s\S]*?)(?=^\s*\[|(?![\s\S]))/m,
    );
    if (!section) {
      return undefined;
    }
    const value = section[1].match(/^\s*url\s*=\s*"([^"]*)"/m);
    if (!value) {
      return undefined;
    }
    return new URL(value[1]);
  } catch {
    return undefined;
  }
}

const tunnel = process.env.TUNNEL === "1";
const webappUrl = readWebappUrl();

export default defineConfig({
  base: "/app/",
  plugins: [vue(), tailwindcss()],
  resolve: {
    alias: {
      "@": fileURLToPath(new URL("./src", import.meta.url)),
    },
  },
  server: {
    allowedHosts: [
      "localhost",
      "127.0.0.1",
      ...(webappUrl ? [webappUrl.hostname] : []),
    ],
    headers: { "Cache-Control": "no-store" },
    proxy: {
      "/api": "http://127.0.0.1:8080",
    },
    ...(tunnel
      ? {
          hmr: { protocol: "wss", clientPort: 443 },
          host: true,
        }
      : {}),
  },
  build: {
    outDir: "dist",
  },
});
