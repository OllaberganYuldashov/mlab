import { defineConfig, devices } from "@playwright/test";

const chromiumChannel = process.env.PW_CHROMIUM_CHANNEL;
const chromiumProject = {
  name: "chromium",
  use: { ...devices["Desktop Chrome"], ...(chromiumChannel ? { channel: chromiumChannel } : {}) },
};
const matrixProjects = [
  chromiumProject,
  { name: "edge", use: { ...devices["Desktop Edge"], channel: "msedge" } },
  { name: "firefox", use: { ...devices["Desktop Firefox"] } },
];

export default defineConfig({
  testDir: "./e2e",
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [["github"], ["list"]] : "list",
  use: {
    baseURL: "http://localhost:4173",
    trace: "off",
  },
  projects: process.env.PW_MATRIX === "1" ? matrixProjects : [chromiumProject],
  webServer: {
    command: "npm run build && npm run preview",
    url: "http://localhost:4173",
    reuseExistingServer: !process.env.CI,
    timeout: 120_000,
  },
});
