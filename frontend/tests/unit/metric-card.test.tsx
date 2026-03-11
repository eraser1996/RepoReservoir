import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { MetricCard } from "@/components/metric-card";

describe("MetricCard", () => {
    it("renders label and value", () => {
        render(<MetricCard label="Repos Indexed" value={8} />);

        expect(screen.getByText("Repos Indexed")).toBeInTheDocument();
        expect(screen.getByText("8")).toBeInTheDocument();
    });
});
