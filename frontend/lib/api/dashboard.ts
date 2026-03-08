import {
    mapCapabilitySummaryResponse,
    mapDuplicateClustersResponse,
    mapHealthResponse,
    mapOrgOverviewResponse,
} from "@/lib/mappers";
import { getBackendApiUrl } from "@/lib/env";
import { fetchJson } from "@/lib/http";
import type {
    CapabilitySummaryResponse,
    DuplicateClustersResponse,
    HealthResponse,
    OrgOverviewResponse,
} from "@/types/dashboard";

function endpoint(path: string): string {
    return `${getBackendApiUrl()}${path}`;
}

export async function getHealth(): Promise<HealthResponse> {
    const payload = await fetchJson<unknown>(
        endpoint("/health"),
        undefined,
        2500,
    );
    return mapHealthResponse(payload);
}

export async function getOrgOverview(): Promise<OrgOverviewResponse> {
    const payload = await fetchJson<unknown>(
        endpoint("/dashboard/org-overview"),
    );
    return mapOrgOverviewResponse(payload);
}

export async function getDuplicateClusters(
    limit = 50,
): Promise<DuplicateClustersResponse> {
    const safeLimit = Math.max(1, Math.min(limit, 500));
    const payload = await fetchJson<unknown>(
        endpoint(`/dashboard/duplicate-clusters?limit=${safeLimit}`),
    );
    return mapDuplicateClustersResponse(payload);
}

export async function getCapabilitySummary(
    limit = 100,
): Promise<CapabilitySummaryResponse> {
    const safeLimit = Math.max(1, Math.min(limit, 1000));
    const payload = await fetchJson<unknown>(
        endpoint(`/dashboard/capability-summary?limit=${safeLimit}`),
    );
    return mapCapabilitySummaryResponse(payload);
}
