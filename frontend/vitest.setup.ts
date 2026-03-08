import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { vi } from "vitest";
import { afterEach } from "vitest";

afterEach(() => {
    cleanup();
});

vi.mock("next/navigation", () => {
    const params = new URLSearchParams();
    return {
        useRouter: () => ({ replace: vi.fn() }),
        usePathname: () => "/",
        useSearchParams: () => params,
    };
});
