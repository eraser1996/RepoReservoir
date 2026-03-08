import { expect, test } from "@playwright/test";

test("dashboard smoke navigation", async ({ page }) => {
    await page.goto("/");

    await expect(
        page.getByRole("heading", { name: "Code Signal Dashboard" }),
    ).toBeVisible();
    await expect(
        page.getByRole("heading", { name: "Org Overview", exact: true }),
    ).toBeVisible();
    await expect(
        page.getByText(/Backend Online|Backend Offline/),
    ).toBeVisible();

    const docsLink = page.getByRole("link", { name: "API docs (Swagger)" });
    await expect(docsLink).toBeVisible();
    await expect(docsLink).toHaveAttribute("href", /\/docs$/);

    await expect(
        page.getByRole("link", { name: "Org Overview" }),
    ).toBeVisible();
    await expect(
        page.getByRole("link", { name: "Duplicate Explorer" }),
    ).toBeVisible();
    await expect(
        page.getByRole("link", { name: "Capability View" }),
    ).toBeVisible();
    await expect(page.getByRole("link", { name: "Admin" })).toBeVisible();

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
