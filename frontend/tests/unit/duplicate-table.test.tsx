import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { ColumnDef } from "@tanstack/react-table";
import { DataTable } from "@/components/data-table";

type Row = {
    content_hash: string;
    occurrences: number;
};

const columns: ColumnDef<Row>[] = [
    { accessorKey: "content_hash", header: "Content Hash" },
    { accessorKey: "occurrences", header: "Occurrences" },
];

describe("Duplicate clusters table", () => {
    it("renders rows", () => {
        render(
            <DataTable
                columns={columns}
                data={[
                    { content_hash: "abc123", occurrences: 3 },
                    { content_hash: "xyz999", occurrences: 2 },
                ]}
                searchField="content_hash"
                searchPlaceholder="Search hash"
            />,
        );

        expect(screen.getByText("abc123")).toBeInTheDocument();
        expect(screen.getByText("xyz999")).toBeInTheDocument();
    });

    it("renders empty state", () => {
        render(
            <DataTable
                columns={columns}
                data={[]}
                searchField="content_hash"
                searchPlaceholder="Search hash"
            />,
        );

        expect(screen.getByText("No rows found.")).toBeInTheDocument();
    });
});
