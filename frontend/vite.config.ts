import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

/**
 * The release this build is: the newest `app-v` tag, with the commits since it if there are any,
 * such as "v0.3.0" or "v0.3.0-14-g33ad0af". Without git, as in the image's build, the version in
 * package.json, which a release's tag must equal.
 */
function version(): string {
  try {
    const found = execFileSync("git", ["describe", "--tags", "--match", "app-v*", "--dirty"], {
      encoding: "utf8",
      stdio: ["ignore", "pipe", "ignore"],
    });
    return found.trim().replace(/^app-/, "");
  } catch {
    const { version } = JSON.parse(readFileSync(new URL("package.json", import.meta.url), "utf8"));
    return `v${version}`;
  }
}

/** When the page was built, to the minute, in UTC. */
const built = () => `${new Date().toISOString().slice(0, 16).replace("T", " ")} UTC`;

export default defineConfig({
  plugins: [react()],
  define: {
    __ACE_VERSION__: JSON.stringify(version()),
    __ACE_BUILT__: JSON.stringify(built()),
  },
  server: {
    host: "127.0.0.1",
    port: 5173,
    strictPort: true,
    proxy: { "/api": { target: "http://127.0.0.1:8000", changeOrigin: true } },
  },
});
