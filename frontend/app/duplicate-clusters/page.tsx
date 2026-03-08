"use client";

import type { ColumnDef } from "@tanstack/react-table";
import { DashboardFrame } from "@/components/dashboard-frame";
import { DataTable } from "@/components/data-table";
import { SectionHeader } from "@/components/section-header";
import { StatePanel } from "@/components/state-panel";
import { TableShell } from "@/components/table-shell";
import { getDuplicateClusters } from "@/lib/api/dashboard";
import { getBackendApiUrl } from "@/lib/env";
import { useAsyncResource } from "@/hooks/use-async-resource";
import type { DuplicateCluster } from "@/types/dashboard";

type LocationRow = {
    content_hash: string;
    repo: string;
    path: string;
    chunk_type: string;
    name: string;
    start_line: string;
    end_line: string;
};

const MAX_LOCATION_ROWS = 2000;

function buildLocationRows(
    clusters: DuplicateCluster[],
    maxRows: number,
): { rows: LocationRow[]; truncated: boolean } {
    const rows: LocationRow[] = [];

    for (const cluster of clusters) {
        for (const location of cluster.locations) {
            if (rows.length >= maxRows) {
                return { rows, truncated: true };
            }

            rows.push({
                content_hash: cluster.content_hash,
                repo: location.repo,
                path: location.path,
                chunk_type: location.chunk_type,
                name: location.name ?? "",
                start_line: location.start_line?.toString() ?? "",
                end_line: location.end_line?.toString() ?? "",
            });
        }
    }

    return { rows, truncated: false };
}

const clusterColumns: ColumnDef<DuplicateCluster>[] = [
    { accessorKey: "content_hash", header: "Content Hash" },
    { accessorKey: "occurrences", header: "Occurrences" },
    { accessorKey: "repo_count", header: "Repo Count" },
    { accessorKey: "min_content_length", header: "Min Len" },
    { accessorKey: "max_content_length", header: "Max Len" },
];

const locationColumns: ColumnDef<LocationRow>[] = [
    { accessorKey: "content_hash", header: "Content Hash" },
    { accessorKey: "repo", header: "Repo" },
    { accessorKey: "path", header: "Path" },
    { accessorKey: "chunk_type", header: "Chunk Type" },
    { accessorKey: "name", header: "Name" },
    { accessorKey: "start_line", header: "Start" },
    { accessorKey: "end_line", header: "End" },
];

export default function DuplicateClustersPage(): React.JSX.Element {
    const clusters = useAsyncResource(() => getDuplicateClusters(50));

    const { rows: locationRows, truncated: locationRowsTruncated } =
        clusters.data
            ? buildLocationRows(clusters.data.clusters, MAX_LOCATION_ROWS)
            : { rows: [], truncated: false };

    return (
        <DashboardFrame>
            <SectionHeader
                title="Duplicate Explorer"
                subtitle="Most repeated chunk signatures with traceable source locations."
                action={
                    <button
                        onClick={() => void clusters.refresh()}
                        className="rounded-md bg-[var(--color-accent)] px-3 py-2 text-sm font-semibold text-[var(--color-ink-inverse)]">
                        Refresh
                    </button>
                }
            />

            {clusters.status === "loading" ? (
                <StatePanel
                    title="Loading"
                    message="Fetching duplicate cluster and location data..."
                />
            ) : null}

            {clusters.status === "error" ? (
                <StatePanel
                    title="Failed to load duplicate clusters"
                    message={clusters.error ?? "Please retry."}
                    tone="error"
                    actionLabel="Retry"
                    onAction={() => void clusters.refresh()}
                    details={[
                        `Backend API: ${getBackendApiUrl()}`,
                        `Retry attempts: ${clusters.attempts}`,
                    ]}
                />
            ) : null}

            {clusters.status === "success" && clusters.data ? (
                <div className="space-y-4">
                    <TableShell title="Clusters">
                        <DataTable
                            columns={clusterColumns}
                            data={clusters.data.clusters}
                            searchField="content_hash"
                            searchPlaceholder="Search by hash..."
                            urlStateKey="dc"
                        />
                    </TableShell>
                    <TableShell title="Locations">
                        {locationRowsTruncated ? (
                            <p className="mb-3 rounded-md border border-amber-300 bg-amber-50 px-3 py-2 text-xs text-amber-900">
                                Showing the first {MAX_LOCATION_ROWS} location rows
                                to keep the browser responsive.
                            </p>
                        ) : null}
                        <DataTable
                            columns={locationColumns}
                            data={locationRows}
                            searchField="path"
                            searchPlaceholder="Search by file path..."
                            urlStateKey="dl"
                        />
                    </TableShell>
                </div>
            ) : null}
        </DashboardFrame>
    );
}
