import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { DashboardShell } from "@/components/dashboard-shell";
import { ThemeProvider } from "@/components/theme-provider";

function setMatchMedia(): void {
    Object.defineProperty(window, "matchMedia", {
        writable: true,
        value: vi.fn().mockImplementation(() => ({
            matches: false,
            addEventListener: vi.fn(),
            removeEventListener: vi.fn(),
        })),
    });
}

describe("DashboardShell", () => {
    beforeEach(() => {
        localStorage.clear();
        setMatchMedia();
    });

    it("renders all primary nav routes", () => {
        render(
            <ThemeProvider>
                <DashboardShell backendOnline health={null} healthError={null}>
                    <div>content</div>
                </DashboardShell>
            </ThemeProvider>,
        );

        expect(
            screen.getAllByRole("link", { name: /org overview/i })[0],
        ).toBeInTheDocument();
        expect(
            screen.getAllByRole("link", { name: /duplicate explorer/i })[0],
        ).toBeInTheDocument();
        expect(
            screen.getAllByRole("link", { name: /capability view/i })[0],
        ).toBeInTheDocument();
        expect(
            screen.getAllByRole("link", { name: /admin/i })[0],
        ).toBeInTheDocument();
    });

    it("supports desktop collapse state and persists it", () => {
        render(
            <ThemeProvider>
                <DashboardShell backendOnline health={null} healthError={null}>
                    <div>content</div>
                </DashboardShell>
            </ThemeProvider>,
        );

        fireEvent.click(
            screen.getByRole("button", { name: "Collapse sidebar" }),
        );

        expect(
            screen.getByRole("button", { name: "Expand sidebar" }),
        ).toBeInTheDocument();
        expect(screen.getByRole("link", { name: "API" })).toBeInTheDocument();
        expect(localStorage.getItem("rr_sidebar_collapsed_v1")).toBe("true");
    });

    it("opens and closes the mobile drawer", () => {
        render(
            <ThemeProvider>
                <DashboardShell
                    backendOnline={false}
                    health={null}
                    healthError={null}>
                    <div>content</div>
                </DashboardShell>
            </ThemeProvider>,
        );

        const drawer = screen.getByLabelText("Mobile navigation drawer");
        expect(drawer.className).toContain("-translate-x-full");

        fireEvent.click(
            screen.getByRole("button", { name: "Open navigation menu" }),
        );
        expect(drawer.className).toContain("translate-x-0");

        fireEvent.click(
            screen.getByRole("button", { name: "Close navigation menu" }),
        );
        expect(drawer.className).toContain("-translate-x-full");
    });
});
