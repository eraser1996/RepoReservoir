"use client";

import type { ColumnDef } from "@tanstack/react-table";
import { DashboardFrame } from "@/components/dashboard-frame";
import { DataTable } from "@/components/data-table";
import { SectionHeader } from "@/components/section-header";
import { StatePanel } from "@/components/state-panel";
import { TableShell } from "@/components/table-shell";
import { getCapabilitySummary } from "@/lib/api/dashboard";
import { getBackendApiUrl } from "@/lib/env";
import { useAsyncResource } from "@/hooks/use-async-resource";
import type { CapabilitySummaryItem } from "@/types/dashboard";

const capabilityColumns: ColumnDef<CapabilitySummaryItem>[] = [
    { accessorKey: "capability", header: "Capability" },
    { accessorKey: "chunk_type", header: "Chunk Type" },
    { accessorKey: "usage_count", header: "Usage Count" },
    { accessorKey: "repo_count", header: "Repo Count" },
    {
        accessorKey: "repos",
        header: "Repos",
        cell: ({ row }) => row.original.repos.join(", "),
    },
];

export default function CapabilityViewPage(): React.JSX.Element {
    const capabilities = useAsyncResource(() => getCapabilitySummary(100));

    return (
        <DashboardFrame>
            <SectionHeader
                title="Capability View"
                subtitle="Function and chunk capability usage across repositories."
                action={
                    <button
                        onClick={() => void capabilities.refresh()}
                        className="rounded-md bg-[var(--color-accent)] px-3 py-2 text-sm font-semibold text-[var(--color-ink-inverse)]">
                        Refresh
                    </button>
                }
            />

            {capabilities.status === "loading" ? (
                <StatePanel
                    title="Loading"
                    message="Fetching capability summary data..."
                />
            ) : null}

            {capabilities.status === "error" ? (
                <StatePanel
                    title="Failed to load capability summary"
                    message={capabilities.error ?? "Please retry."}
                    tone="error"
                    actionLabel="Retry"
                    onAction={() => void capabilities.refresh()}
                    details={[
                        `Backend API: ${getBackendApiUrl()}`,
                        `Retry attempts: ${capabilities.attempts}`,
                    ]}
                />
            ) : null}

            {capabilities.status === "success" && capabilities.data ? (
                <TableShell title="Capabilities">
                    <DataTable
                        columns={capabilityColumns}
                        data={capabilities.data.capabilities}
                        searchField="capability"
                        searchPlaceholder="Search capability name..."
                        urlStateKey="cv"
                    />
                </TableShell>
            ) : null}
        </DashboardFrame>
    );
}
