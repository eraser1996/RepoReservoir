"use client";

import type { ColumnDef } from "@tanstack/react-table";
import { DashboardFrame } from "@/components/dashboard-frame";
import { DataTable } from "@/components/data-table";
import { SectionHeader } from "@/components/section-header";
import { StatePanel } from "@/components/state-panel";
import { TableShell } from "@/components/table-shell";
import { IconRefresh } from "@/components/icons";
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
                        className="inline-flex items-center gap-2 rounded-xl border border-[var(--color-accent)]/40 bg-[var(--color-accent)] px-4 py-2 text-sm font-semibold text-white shadow-[0_0_16px_var(--color-accent-glow)] backdrop-blur-sm transition-all duration-[var(--motion-fast)] hover:brightness-110 hover:shadow-[0_0_24px_var(--color-accent-glow)] active:scale-[0.97]">
                        <IconRefresh size={14} />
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
                <div className="grid grid-cols-1 gap-4 2xl:grid-cols-[minmax(0,2fr)_minmax(300px,1fr)]">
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
                                <p className="mb-3 rounded-md border border-[var(--color-line)] bg-[var(--color-state-info-bg)] px-3 py-2 text-xs text-[var(--color-state-info-ink)]">
                                    Showing the first {MAX_LOCATION_ROWS}{" "}
                                    location rows to keep the browser
                                    responsive.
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
                    <aside className="rounded-[var(--radius-card)] border border-[var(--color-line)] bg-[var(--color-panel)] p-5 shadow-[var(--shadow-card)]">
                        <h3 className="text-[11px] font-semibold uppercase tracking-[0.18em] text-[var(--color-ink-muted)]">
                            Drill Context
                        </h3>
                        <p className="mt-2 text-xs leading-relaxed text-[var(--color-ink-muted)]">
                            Use URL-synced search and sorting to share cluster
                            investigations with operators. Filter by hash in the
                            top table, then narrow paths in the location table
                            below.
                        </p>
                        <dl className="mt-5 space-y-0 divide-y divide-[var(--color-line)] text-sm">
                            <div className="flex items-center justify-between py-2.5">
                                <dt className="text-[var(--color-ink-muted)]">
                                    Total clusters
                                </dt>
                                <dd className="font-semibold tabular-nums">
                                    {clusters.data.clusters.length}
                                </dd>
                            </div>
                            <div className="flex items-center justify-between py-2.5">
                                <dt className="text-[var(--color-ink-muted)]">
                                    Visible locations
                                </dt>
                                <dd className="font-semibold tabular-nums">
                                    {locationRows.length}
                                </dd>
                            </div>
                            <div className="flex items-center justify-between py-2.5">
                                <dt className="text-[var(--color-ink-muted)]">
                                    Cap reached
                                </dt>
                                <dd
                                    className={`font-semibold ${locationRowsTruncated ? "text-[var(--color-status-danger-ink)]" : "text-[var(--color-status-success-ink)]"}`}>
                                    {locationRowsTruncated ? "yes" : "no"}
                                </dd>
                            </div>
                        </dl>
                    </aside>
                </div>
            ) : null}
        </DashboardFrame>
    );
}
