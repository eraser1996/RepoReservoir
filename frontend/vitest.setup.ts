import "@testing-library/jest-dom/vitest";
import { vi } from "vitest";

vi.mock("next/navigation", () => {
    const params = new URLSearchParams();
    return {
        useRouter: () => ({ replace: vi.fn() }),
        usePathname: () => "/",
        useSearchParams: () => params,
    };
});
