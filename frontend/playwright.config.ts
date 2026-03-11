import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
    testDir: "./tests/e2e",
    use: {
        baseURL: "http://localhost:8501",
        headless: true,
    },
    projects: [
        {
            name: "desktop-chromium",
            use: {
                ...devices["Desktop Chrome"],
                viewport: { width: 1440, height: 960 },
            },
        },
        {
            name: "tablet-chromium",
            use: {
                ...devices["Desktop Chrome"],
                viewport: { width: 1024, height: 768 },
            },
        },
        {
            name: "mobile-chromium",
            use: {
                ...devices["Desktop Chrome"],
                viewport: { width: 390, height: 844 },
                isMobile: true,
                hasTouch: true,
            },
        },
    ],
    webServer: {
        command: "npm run dev",
        url: "http://localhost:8501",
        reuseExistingServer: false,
        timeout: 120000,
    },
});
