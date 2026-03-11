export type HealthResponse = {
    status: string;
    database_configured: boolean;
    database_reachable: boolean;
    webhook_secret_configured: boolean;
    github_app_configured: boolean;
};

export type OrgOverviewResponse = {
    repos_indexed: number;
    chunks_analyzed: number;
    duplication_percent: number;
    files_analyzed: number;
    functions_detected: number;
};

export type DuplicateLocation = {
    repo: string;
    path: string;
    chunk_type: string;
    name: string | null;
    start_line: number | null;
    end_line: number | null;
};

export type DuplicateCluster = {
    content_hash: string;
    occurrences: number;
    repo_count: number;
    min_content_length: number;
    max_content_length: number;
    locations: DuplicateLocation[];
};

export type DuplicateClustersResponse = {
    clusters: DuplicateCluster[];
};

export type CapabilitySummaryItem = {
    capability: string;
    chunk_type: string;
    usage_count: number;
    repo_count: number;
    repos: string[];
};

export type CapabilitySummaryResponse = {
    capabilities: CapabilitySummaryItem[];
};
