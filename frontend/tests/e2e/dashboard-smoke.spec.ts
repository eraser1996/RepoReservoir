import { expect, test } from "@playwright/test";

test("dashboard smoke navigation", async ({ page, isMobile }) => {
    await page.goto("/");

    const desktopSidebar = page.getByTestId("desktop-sidebar");
    const mobileDrawer = page.getByTestId("mobile-nav-drawer");
    const navContainer = isMobile ? mobileDrawer : desktopSidebar;

    if (isMobile) {
        await page.getByTestId("mobile-menu-open").click();
    }

    await expect(
        page.getByRole("heading", { name: "Code Signal Dashboard" }),
    ).toBeVisible();
    await expect(
        page.getByRole("heading", { name: "Org Overview", exact: true }),
    ).toBeVisible();
    await expect(
        navContainer.getByText(/Backend Online|Backend Offline/),
    ).toBeVisible();

    const docsLink = navContainer.getByRole("link", {
        name: "API docs (Swagger)",
    });
    await expect(docsLink).toBeVisible();
    await expect(docsLink).toHaveAttribute("href", /\/docs$/);

    await expect(
        navContainer.getByRole("link", { name: /org overview/i }),
    ).toBeVisible();
    await expect(
        navContainer.getByRole("link", { name: /duplicate explorer/i }),
    ).toBeVisible();
    await expect(
        navContainer.getByRole("link", { name: /capability view/i }),
    ).toBeVisible();
    await expect(
        navContainer.getByRole("link", { name: /admin/i }),
    ).toBeVisible();

    await page.goto("/duplicate-clusters");
    await expect(
        page.getByRole("heading", { name: "Duplicate Explorer" }),
    ).toBeVisible();

    await page.goto("/capability-view");
    await expect(
        page.getByRole("heading", { name: "Capability View" }),
    ).toBeVisible();

    await page.goto("/admin");
    await expect(
        page.getByRole("heading", { name: "Admin Ingest Panel" }),
    ).toBeVisible();
});

test("theme toggle persists across reload", async ({ page, isMobile }) => {
    await page.goto("/");

    let darkButton = page
        .getByTestId("desktop-sidebar")
        .getByTestId("theme-option-dark");

    if (isMobile) {
        await page.getByTestId("mobile-menu-open").click();
        darkButton = page
            .getByTestId("mobile-nav-drawer")
            .getByTestId("theme-option-dark");
    }

    await darkButton.click();

    await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
    await page.reload();
    await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
});

test("desktop sidebar collapse toggles docs link label", async ({
    page,
    isMobile,
}) => {
    test.skip(isMobile, "Desktop/tablet only interaction");

    await page.goto("/");

    await page.getByTestId("desktop-sidebar-toggle").click();
    await expect(
        page.getByRole("button", { name: "Expand sidebar" }),
    ).toBeVisible();
    await expect(page.getByRole("link", { name: "API" })).toBeVisible();
});

test("mobile drawer opens and closes", async ({ page, isMobile }) => {
    test.skip(!isMobile, "Mobile-only interaction");

    await page.goto("/");

    await page.getByTestId("mobile-menu-open").click();
    await expect(
        page
            .getByTestId("mobile-nav-drawer")
            .getByRole("link", { name: /duplicate explorer/i }),
    ).toBeVisible();

    await page.getByTestId("mobile-menu-close").click();
    await expect(page.getByTestId("mobile-nav-drawer")).toHaveClass(
        /-translate-x-full/,
    );
});
