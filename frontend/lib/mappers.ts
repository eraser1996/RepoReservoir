import type {
    CapabilitySummaryItem,
    CapabilitySummaryResponse,
    DuplicateCluster,
    DuplicateClustersResponse,
    DuplicateLocation,
    HealthResponse,
    OrgOverviewResponse,
} from "@/types/dashboard";
import { safeFloat, safeInt, safeString } from "@/lib/utils";

function asObject(input: unknown): Record<string, unknown> {
    return input && typeof input === "object"
        ? (input as Record<string, unknown>)
        : {};
}

export function mapHealthResponse(input: unknown): HealthResponse {
    const source = asObject(input);
    return {
        status: safeString(source.status, "degraded"),
        database_configured: Boolean(source.database_configured),
        database_reachable: Boolean(source.database_reachable),
        webhook_secret_configured: Boolean(source.webhook_secret_configured),
        github_app_configured: Boolean(source.github_app_configured),
    };
}

export function mapOrgOverviewResponse(input: unknown): OrgOverviewResponse {
    const source = asObject(input);
    return {
        repos_indexed: safeInt(source.repos_indexed),
        chunks_analyzed: safeInt(source.chunks_analyzed),
        duplication_percent: safeFloat(source.duplication_percent),
        files_analyzed: safeInt(source.files_analyzed),
        functions_detected: safeInt(source.functions_detected),
    };
}

function mapDuplicateLocation(input: unknown): DuplicateLocation {
    const source = asObject(input);
    return {
        repo: safeString(source.repo),
        path: safeString(source.path),
        chunk_type: safeString(source.chunk_type),
        name: source.name === null ? null : safeString(source.name),
        start_line:
            typeof source.start_line === "number"
                ? Math.trunc(source.start_line)
                : null,
        end_line:
            typeof source.end_line === "number"
                ? Math.trunc(source.end_line)
                : null,
    };
}

function mapDuplicateCluster(input: unknown): DuplicateCluster {
    const source = asObject(input);
    const locations = Array.isArray(source.locations)
        ? source.locations.map(mapDuplicateLocation)
        : [];

    return {
        content_hash: safeString(source.content_hash),
        occurrences: safeInt(source.occurrences),
        repo_count: safeInt(source.repo_count),
        min_content_length: safeInt(source.min_content_length),
        max_content_length: safeInt(source.max_content_length),
        locations,
    };
}

export function mapDuplicateClustersResponse(
    input: unknown,
): DuplicateClustersResponse {
    const source = asObject(input);
    const clusters = Array.isArray(source.clusters)
        ? source.clusters.map(mapDuplicateCluster)
        : [];
    return { clusters };
}

function mapCapabilitySummaryItem(input: unknown): CapabilitySummaryItem {
    const source = asObject(input);
    return {
        capability: safeString(source.capability),
        chunk_type: safeString(source.chunk_type),
        usage_count: safeInt(source.usage_count),
        repo_count: safeInt(source.repo_count),
        repos: Array.isArray(source.repos)
            ? source.repos.map((repo) => safeString(repo)).filter(Boolean)
            : [],
    };
}

export function mapCapabilitySummaryResponse(
    input: unknown,
): CapabilitySummaryResponse {
    const source = asObject(input);
    const capabilities = Array.isArray(source.capabilities)
        ? source.capabilities.map(mapCapabilitySummaryItem)
        : [];
    return { capabilities };
}
