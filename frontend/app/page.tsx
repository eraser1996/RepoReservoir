"use client";

import { DashboardFrame } from "@/components/dashboard-frame";
import { MetricCard } from "@/components/metric-card";
import { SectionHeader } from "@/components/section-header";
import { StatePanel } from "@/components/state-panel";
import { IconRefresh } from "@/components/icons";
import { getOrgOverview } from "@/lib/api/dashboard";
import { getBackendApiUrl } from "@/lib/env";
import { formatPercent } from "@/lib/utils";
import { useAsyncResource } from "@/hooks/use-async-resource";

export default function OrgOverviewPage(): React.JSX.Element {
    const overview = useAsyncResource(getOrgOverview);

    return (
        <DashboardFrame>
            <SectionHeader
                title="Org Overview"
                subtitle="Executive snapshot of repository indexing and duplicate density."
                action={
                    <button
                        onClick={() => void overview.refresh()}
                        className="inline-flex items-center gap-2 rounded-xl border border-[var(--color-accent)]/40 bg-[var(--color-accent)] px-4 py-2 text-sm font-semibold text-white shadow-[0_0_16px_var(--color-accent-glow)] backdrop-blur-sm transition-all duration-[var(--motion-fast)] hover:brightness-110 hover:shadow-[0_0_24px_var(--color-accent-glow)] active:scale-[0.97]">
                        <IconRefresh size={14} />
                        Refresh
                    </button>
                }
            />

            {overview.status === "loading" ? (
                <StatePanel
                    title="Loading"
                    message="Fetching organization metrics..."
                />
            ) : null}

            {overview.status === "error" ? (
                <StatePanel
                    title="Failed to load org overview"
                    message={overview.error ?? "Please retry."}
                    tone="error"
                    actionLabel="Retry"
                    onAction={() => void overview.refresh()}
                    details={[
                        `Backend API: ${getBackendApiUrl()}`,
                        `Retry attempts: ${overview.attempts}`,
                    ]}
                />
            ) : null}

            {overview.status === "success" && overview.data ? (
                <section className="grid grid-cols-2 gap-3 sm:grid-cols-3 xl:grid-cols-5">
                    <MetricCard
                        label="Repos Indexed"
                        value={overview.data.repos_indexed}
                    />
                    <MetricCard
                        label="Chunks Analyzed"
                        value={overview.data.chunks_analyzed}
                    />
                    <MetricCard
                        label="Duplication"
                        value={formatPercent(overview.data.duplication_percent)}
                        tone="highlight"
                    />
                    <MetricCard
                        label="Files Analyzed"
                        value={overview.data.files_analyzed}
                    />
                    <MetricCard
                        label="Functions Detected"
                        value={overview.data.functions_detected}
                    />
                </section>
            ) : null}
        </DashboardFrame>
    );
}
