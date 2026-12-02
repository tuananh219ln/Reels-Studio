import fs from "node:fs";
import path from "node:path";
import { defineConfig, devices } from "@playwright/test";

// E2E runs its own API (8100, database reels_e2e) and its own web build (3100, .next-e2e),
// so it never touches the dev servers (8000/3000) or the dev database, and can run beside them.
const API_DIR = path.resolve(__dirname, "../api");
export const E2E_DATABASE_URL =
  process.env.E2E_DATABASE_URL || "postgresql+psycopg://reels:reels@127.0.0.1:5432/reels_e2e";
export const API_PYTHON = path.join(
  API_DIR,
  ".venv",
  process.platform === "win32" ? "Scripts/python.exe" : "bin/python",
);

// Fake Claude and Pixabay (api/scripts/fake_services.py), reached only through the base-URL variables.
const FAKES_URL = "http://127.0.0.1:8199";
const BACKEND_ENV = {
  REVIEW_GATE: "on", // production runs with the gate off (docs/decisions/2026-11-27-review-gate-off.md); tests cover it
  DATABASE_URL: E2E_DATABASE_URL,
  MCP_PUBLIC_URL: "http://localhost:3100/api/mcp",
  STORAGE_DIR: path.resolve(__dirname, ".e2e-data/storage"),
  // Own temp folder: the Pixabay search cache never mixes fake results into the developer's real cache.
  TMP: path.resolve(__dirname, ".e2e-data/tmp"),
  TEMP: path.resolve(__dirname, ".e2e-data/tmp"),
  TMPDIR: path.resolve(__dirname, ".e2e-data/tmp"),
  ANTHROPIC_API_KEY: "fake-claude-key",
  ANTHROPIC_BASE_URL: FAKES_URL,
  PIXABAY_API_KEY: "fake-pixabay-key",
  PIXABAY_API_URL: `${FAKES_URL}/api/`,
  PEXELS_API_KEY: "fake-pexels-key",
  PEXELS_API_URL: `${FAKES_URL}/pexels`,
  // Anonymous Openverse (no client id/secret), as production runs by default.
  OPENVERSE_API_URL: `${FAKES_URL}/openverse`,
  WIKIMEDIA_API_URL: `${FAKES_URL}/wikimedia/w/api.php`,
  UNSPLASH_ACCESS_KEY: "fake-unsplash-key",
  UNSPLASH_API_URL: `${FAKES_URL}/unsplash`,
  ELEVENLABS_API_KEY: "fake-elevenlabs-key",
  ELEVENLABS_API_URL: FAKES_URL,
  IMAGE_GEN_API_KEY: "fake-image-gen-key",
  IMAGE_GEN_API_URL: `${FAKES_URL}/gemini`,
  // Cloudflare Workers AI, ready for tests; IMAGE_GEN_PROVIDER stays unset, so with both set up Cloudflare is the default.
  IMAGE_GEN_CF_API_URL: `${FAKES_URL}/cloudflare/client/v4`,
  IMAGE_GEN_CF_ACCOUNT_ID: "test-account",
  IMAGE_GEN_CF_API_KEY: "fake-cloudflare-token",
  FACEBOOK_API_URL: `${FAKES_URL}/facebook`,
  // Where an Instagram Reel's file goes (Instagram's own upload host in production).
  INSTAGRAM_UPLOAD_URL: `${FAKES_URL}/instagram-upload`,
  SHOPEE_AFFILIATE_API_URL: `${FAKES_URL}/shopee/graphql`,
  SHOPEE_SHORT_LINK_URL: `${FAKES_URL}/shopee-short`,
  // No Google service account: a developer's own key in .env never reaches Google from a test.
  GOOGLE_SERVICE_ACCOUNT_JSON: "",
  GOOGLE_SHEETS_API_URL: `${FAKES_URL}/google-sheets`,
  // The fake TikTok's own app; TikTok's authorize page on www.tiktok.com is answered by the test itself.
  TIKTOK_API_URL: `${FAKES_URL}/tiktok`,
  TIKTOK_CLIENT_KEY: "fake-tiktok-client-key",
  TIKTOK_CLIENT_SECRET: "fake-tiktok-client-secret",
  // The team's bot (api telegram.py): private messages to members; e2e/telegram.spec.ts plays Telegram's webhook.
  TELEGRAM_BOT_TOKEN: "123456:fake-telegram-token",
  TELEGRAM_API_URL: `${FAKES_URL}/telegram`,
  PYTHONUNBUFFERED: "1",
  PYTHONIOENCODING: "utf-8",
};
fs.mkdirSync(BACKEND_ENV.TMP, { recursive: true });

export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  fullyParallel: false,
  timeout: 60_000,
  reporter: [["list"]],
  use: { baseURL: "http://localhost:3100", locale: "vi-VN", trace: "retain-on-failure" },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: [
    {
      // Short scenes (1 s each) keep the E2E render quick.
      command: `"${API_PYTHON}" scripts/fake_services.py 8199 1`,
      cwd: API_DIR,
      url: `${FAKES_URL}/health`,
      reuseExistingServer: false,
      timeout: 30_000,
    },
    {
      command: `"${API_PYTHON}" -m uvicorn reels_api.main:create_app --factory --host 127.0.0.1 --port 8100`,
      cwd: API_DIR,
      url: "http://127.0.0.1:8100/api/me",
      env: { ...BACKEND_ENV, ALLOWED_ORIGINS: "http://localhost:3100" },
      reuseExistingServer: false,
      timeout: 60_000,
    },
    {
      // The real worker with FFmpeg; reels_e2e is migrated by the first test's reset, so it may still be waiting.
      command: `"${API_PYTHON}" -m reels_api worker`,
      cwd: API_DIR,
      env: BACKEND_ENV,
      wait: { stdout: /Worker lock acquired|Table jobs does not exist yet/ },
      // The worker's log (job started/done, each round's work) goes into the run's output: a job that waits too long
      // on CI shows what the worker was doing meanwhile.
      stdout: "pipe",
      reuseExistingServer: false,
      timeout: 60_000,
    },
    {
      command: "npx next build && npx next start -p 3100",
      cwd: __dirname,
      url: "http://localhost:3100/login",
      env: { NEXT_DIST_DIR: ".next-e2e", API_URL: "http://127.0.0.1:8100" },
      reuseExistingServer: false,
      timeout: 300_000,
    },
  ],
});
