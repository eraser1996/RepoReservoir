import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { ColumnDef } from "@tanstack/react-table";
import { DataTable } from "@/components/data-table";

type Row = {
    capability: string;
    chunk_type: string;
    usage_count: number;
    repo_count: number;
};

const columns: ColumnDef<Row>[] = [
    { accessorKey: "capability", header: "Capability" },
    { accessorKey: "chunk_type", header: "Chunk Type" },
    { accessorKey: "usage_count", header: "Usage" },
    { accessorKey: "repo_count", header: "Repos" },
];

describe("Capability summary table", () => {
    it("renders capability rows", () => {
        render(
            <DataTable
                columns={columns}
                data={[
                    {
                        capability: "build_index",
                        chunk_type: "function",
                        usage_count: 6,
                        repo_count: 2,
                    },
                ]}
                searchField="capability"
                searchPlaceholder="Search capability"
            />,
        );

        expect(screen.getByText("build_index")).toBeInTheDocument();
        expect(screen.getByText("function")).toBeInTheDocument();
    });
});
