"use client";

import type { ColumnDef } from "@tanstack/react-table";
import { DashboardFrame } from "@/components/dashboard-frame";
import { DataTable } from "@/components/data-table";
import { SectionHeader } from "@/components/section-header";
import { StatePanel } from "@/components/state-panel";
import { TableShell } from "@/components/table-shell";
import { IconRefresh } from "@/components/icons";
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
                        className="inline-flex items-center gap-2 rounded-xl border border-[var(--color-accent)]/40 bg-[var(--color-accent)] px-4 py-2 text-sm font-semibold text-white shadow-[0_0_16px_var(--color-accent-glow)] backdrop-blur-sm transition-all duration-[var(--motion-fast)] hover:brightness-110 hover:shadow-[0_0_24px_var(--color-accent-glow)] active:scale-[0.97]">
                        <IconRefresh size={14} />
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
                <div className="grid grid-cols-1 gap-4 2xl:grid-cols-[minmax(0,2fr)_minmax(300px,1fr)]">
                    <TableShell title="Capabilities">
                        <DataTable
                            columns={capabilityColumns}
                            data={capabilities.data.capabilities}
                            searchField="capability"
                            searchPlaceholder="Search capability name..."
                            urlStateKey="cv"
                        />
                    </TableShell>
                    <aside className="rounded-[var(--radius-card)] border border-[var(--color-line)] bg-[var(--color-panel)] p-5 shadow-[var(--shadow-card)]">
                        <h3 className="text-[11px] font-semibold uppercase tracking-[0.18em] text-[var(--color-ink-muted)]">
                            Drill Context
                        </h3>
                        <p className="mt-2 text-xs leading-relaxed text-[var(--color-ink-muted)]">
                            Capability filters are URL-synced to support
                            shareable deep links during architecture and
                            ownership reviews.
                        </p>
                        <dl className="mt-5 space-y-0 divide-y divide-[var(--color-line)] text-sm">
                            <div className="flex items-center justify-between py-2.5">
                                <dt className="text-[var(--color-ink-muted)]">
                                    Rows
                                </dt>
                                <dd className="font-semibold tabular-nums">
                                    {capabilities.data.capabilities.length}
                                </dd>
                            </div>
                            <div className="flex items-center justify-between py-2.5">
                                <dt className="text-[var(--color-ink-muted)]">
                                    Top source
                                </dt>
                                <dd className="max-w-[140px] truncate text-right font-semibold">
                                    {capabilities.data.capabilities[0]
                                        ?.repos[0] ?? "n/a"}
                                </dd>
                            </div>
                        </dl>
                    </aside>
                </div>
            ) : null}
        </DashboardFrame>
    );
}
