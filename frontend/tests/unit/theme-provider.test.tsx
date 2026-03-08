import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ThemeProvider } from "@/components/theme-provider";
import { ThemeToggle } from "@/components/theme-toggle";

function setMatchMedia(dark: boolean): void {
    Object.defineProperty(window, "matchMedia", {
        writable: true,
        value: vi.fn().mockImplementation(() => ({
            matches: dark,
            addEventListener: vi.fn(),
            removeEventListener: vi.fn(),
        })),
    });
}

describe("ThemeProvider + ThemeToggle", () => {
    beforeEach(() => {
        localStorage.clear();
        document.documentElement.setAttribute("data-theme", "light");
        setMatchMedia(false);
    });

    it("defaults to system preference and applies the resolved theme", () => {
        render(
            <ThemeProvider>
                <ThemeToggle />
            </ThemeProvider>,
        );

        expect(document.documentElement.getAttribute("data-theme")).toBe(
            "light",
        );
        expect(localStorage.getItem("rr_theme_preference_v1")).toBe("system");
    });

    it("persists manual theme override", () => {
        render(
            <ThemeProvider>
                <ThemeToggle />
            </ThemeProvider>,
        );

        fireEvent.click(
            screen.getByRole("radio", { name: /switch to dark theme/i }),
        );

        expect(document.documentElement.getAttribute("data-theme")).toBe(
            "dark",
        );
        expect(localStorage.getItem("rr_theme_preference_v1")).toBe("dark");
    });
});
